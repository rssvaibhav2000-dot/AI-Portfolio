"""Usability layer: persistence, due dates, decisions, today, search."""

import datetime
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.request

from aanvi.agent import Aanvi, parse_due
from aanvi.features import buywise, worldlens
from fintrace.engine import FinTrace
from integrations import export_bundle, import_bundle
from server import handle_api, make_server


class TestDueDates(unittest.TestCase):
    def test_parse_due_words_and_dates(self):
        today = datetime.date(2026, 12, 28)  # a Monday
        self.assertEqual(parse_due("call mum tomorrow", today),
                         ("call mum", "2026-12-29"))
        self.assertEqual(parse_due("pay rent today", today),
                         ("pay rent", "2026-12-28"))
        self.assertEqual(parse_due("dentist on friday", today),
                         ("dentist", "2027-01-01"))
        self.assertEqual(parse_due("visa 2027-02-03", today),
                         ("visa", "2027-02-03"))
        self.assertEqual(parse_due("visa 03.02.2027", today),
                         ("visa", "2027-02-03"))
        self.assertEqual(parse_due("someday maybe", today),
                         ("someday maybe", None))


class TestTasksListsApprovals(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_task_lifecycle_and_reminder(self):
        result = self.agent.command("remind me to water plants tomorrow")
        self.assertEqual(result["task"]["text"], "water plants")
        self.assertEqual(result["task"]["due"],
                         (datetime.date.today()
                          + datetime.timedelta(days=1)).isoformat())
        task_id = result["task"]["id"]
        self.assertEqual(
            self.agent.command(f"done {task_id}")["task"]["done"], True)
        self.assertEqual(self.agent.open_tasks(), [])
        self.agent.command("add task urgent call bank today")
        task = self.agent.open_tasks()[0]
        self.assertEqual((task["text"], task["priority"]),
                         ("call bank", "high"))
        self.agent.command(f"delete task {task['id']}")
        self.assertEqual(self.agent.open_tasks(), [])
        self.assertIn("error", self.agent.command("done 9999"))

    def test_list_checkoff_and_remove(self):
        self.agent.command("add Oat Milk to Groceries")
        self.agent.command("add Oat Milk to Groceries")  # no duplicate
        lists = self.agent.set_list_item_done("Groceries", "oat milk")
        self.assertEqual(lists, {"Groceries": [
            {"text": "Oat Milk", "done": True}]})
        self.assertEqual(
            self.agent.remove_list_item("Groceries", "Oat Milk"), {})
        with self.assertRaises(ValueError):
            self.agent.remove_list_item("Groceries", "Oat Milk")

    def test_approval_can_be_decided_once(self):
        entry = self.agent.command("request pay rent 500")
        decided = self.agent.command(f"approve {entry['id']}")["entry"]
        self.assertEqual(decided["status"], "approved")
        self.assertIn("error",
                      self.agent.command(f"reject {entry['id']}"))
        other = self.agent.command("request pay fee 50")
        self.assertEqual(
            self.agent.decide_ledger(other["id"], False)["status"],
            "rejected")
        self.assertEqual(self.agent.today()["approvals_waiting"], [])

    def test_today_and_search(self):
        self.agent.command("remember Berlin train platform nine")
        self.agent.command("add task book dentist today")
        self.agent.command("request pay rent 500")
        today = self.agent.today()
        self.assertEqual([t["text"] for t in today["due_today"]],
                         ["book dentist"])
        self.assertEqual(len(today["approvals_waiting"]), 1)
        found = self.agent.search("dentist")
        self.assertEqual([t["text"] for t in found["tasks"]],
                         ["book dentist"])
        self.assertTrue(self.agent.search("train platform")["memories"])


class TestPersistence(unittest.TestCase):
    def test_everything_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "me.db")
            agent = Aanvi(db)
            agent.command("add task book dentist tomorrow")
            agent.command("add Oat Milk to Groceries")
            agent.command("request pay rent 500")
            agent.glossary["heimweh"] = "homesickness"
            agent.near.set_consent("Partner", True)
            agent.near.share("Partner", "plan", "Sunset Saturday")
            agent.save()
            agent.close()

            again = Aanvi(db)
            self.assertEqual([t["text"] for t in again.tasks],
                             ["book dentist"])
            self.assertEqual(again.lists["Groceries"][0]["text"],
                             "Oat Milk")
            self.assertEqual(again.ledger[0]["status"],
                             "approval_required")
            self.assertEqual(again.glossary["heimweh"], "homesickness")
            self.assertEqual(again.near.timeline()[0]["text"],
                             "Sunset Saturday")
            self.assertEqual(
                again.command("translate heimweh")["glossary"],
                {"heimweh": "homesickness"})
            again.close()


class TestMemoryBrowsePinDelete(unittest.TestCase):
    def test_pin_delete_and_browse(self):
        agent = Aanvi()
        first = agent.command("remember passport expires in June")
        agent.command("remember train platform nine")
        agent.memory.set_pinned(first["id"], True)
        listed = agent.memory.list_memories()
        self.assertEqual(listed[0]["text"], "passport expires in June")
        self.assertTrue(listed[0]["pinned"])
        self.assertEqual(agent.today()["pinned_memories"][0]["id"],
                         first["id"])
        agent.memory.delete(first["id"])
        self.assertEqual(len(agent.memory.list_memories()), 1)
        with self.assertRaises(ValueError):
            agent.memory.delete(9999)
        agent.close()


class TestFeaturesUsable(unittest.TestCase):
    def test_buywise_unit_price_and_savings(self):
        ranked = buywise([
            {"name": "single", "price": 10, "shipping": 5},
            {"name": "pair", "price": 20, "shipping": 0, "quantity": 2},
        ])
        self.assertEqual(ranked[0]["name"], "pair")
        self.assertEqual(ranked[0]["unit_price"], 10.0)
        self.assertEqual(ranked[0]["saves_vs_worst"], 5.0)
        with self.assertRaises(ValueError):
            buywise([{"name": "x", "price": 1, "quantity": 0}])

    def test_worldlens_user_words_win(self):
        self.assertEqual(worldlens("danke heimweh",
                                   {"heimweh": "homesickness",
                                    "danke": "thanks a lot"}),
                         {"danke": "thanks a lot",
                          "heimweh": "homesickness"})

    def test_fintrace_categories_and_report(self):
        trace = FinTrace.from_csv(
            "date,description,amount,entity\n"
            "2026-12-26,Salary,3000,Employer\n"
            "2026-12-29,Rent to landlord,-1200,Landlord\n"
            "2026-12-30,Software subscription,-49,SaaS Co\n")
        categories = trace.categories()
        self.assertEqual(categories["housing"]["total"], -1200)
        self.assertEqual(categories["income"]["total"], 3000)
        self.assertIn("## Categories", trace.report_md())


class TestSyncRichAndLegacy(unittest.TestCase):
    def test_rich_bundle_and_legacy_strings(self):
        source = Aanvi()
        source.command("add task book dentist tomorrow")
        source.command("add Oat Milk to Groceries")
        source.glossary["heimweh"] = "homesickness"
        bundle = export_bundle(source)
        target = Aanvi()
        import_bundle(target, bundle)
        self.assertTrue(target.tasks[0]["due"])
        self.assertEqual(target.glossary["heimweh"], "homesickness")
        import_bundle(target, bundle)  # idempotent
        self.assertEqual(len(target.tasks), 1)

        legacy = {"bundle": "aanvi-sync", "version": 1, "memories": [],
                  "tasks": ["old task"], "lists": {"Old": ["thing"]},
                  "ledger": [], "near": {}}
        import_bundle(target, legacy)
        self.assertIn("old task", [t["text"] for t in target.tasks])
        self.assertEqual(target.lists["Old"],
                         [{"text": "thing", "done": False}])
        source.close()
        target.close()


class TestUsableApi(unittest.TestCase):
    def test_today_tasks_ledger_search_routes(self):
        agent = Aanvi()
        handle_api(agent, "/api/tasks",
                   {"action": "add", "text": "book dentist today"})
        today = handle_api(agent, "/api/today", {})["today"]
        self.assertEqual(len(today["due_today"]), 1)
        task_id = today["due_today"][0]["id"]
        state = handle_api(agent, "/api/tasks",
                           {"action": "done", "id": task_id})["state"]
        self.assertTrue(state["tasks"][0]["done"])
        entry = agent.command("request pay rent 500")
        result = handle_api(agent, "/api/ledger",
                            {"action": "approve", "id": entry["id"]})
        self.assertEqual(result["entry"]["status"], "approved")
        agent.command("remember train platform nine")
        found = handle_api(agent, "/api/search", {"query": "platform"})
        self.assertTrue(found["memories"])
        memories = handle_api(agent, "/api/glance",
                              {"action": "list"})["memories"]
        handle_api(agent, "/api/glance",
                   {"action": "pin", "id": memories[0]["id"],
                    "pinned": True})
        self.assertTrue(handle_api(
            agent, "/api/glance", {"action": "list"})["memories"][0]
            ["pinned"])
        agent.close()

    def test_ui_has_today_and_plain_actions(self):
        server = make_server(port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            with urllib.request.urlopen(base + "/", timeout=5) as response:
                body = response.read().decode()
        finally:
            server.shutdown()
            server.server_close()
        for marker in ("TODAY", "Waiting for your OK", "Approve",
                       "Save report", "Your memories", "Add your own word"):
            self.assertIn(marker, body)

    def test_accessibility_and_full_feature_reach(self):
        server = make_server(port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            with urllib.request.urlopen(base + "/", timeout=5) as response:
                body = response.read().decode()
        finally:
            server.shutdown()
            server.server_close()
        for marker in ("Skip to content", 'role="tablist"', "aria-selected",
                       "aria-live", "Larger text", "High contrast",
                       "prefers-reduced-motion", "ArrowRight",
                       "Add another shop", "Save changes",
                       "bring memories in", "Use my day",
                       "Everything you can ask", 'type="date"'):
            self.assertIn(marker, body)

    @unittest.skipUnless(shutil.which("node"), "node not available")
    def test_page_javascript_parses(self):
        from ui import INDEX_HTML
        scripts = re.findall(r"<script>(.*?)</script>", INDEX_HTML, re.S)
        self.assertTrue(scripts)
        for script in scripts:
            with tempfile.NamedTemporaryFile(
                    "w", suffix=".js", delete=False) as handle:
                handle.write(script)
                path = handle.name
            try:
                result = subprocess.run(["node", "--check", path],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            finally:
                os.unlink(path)

    def test_glance_import_route(self):
        agent = Aanvi()
        agent.command("remember train platform nine")
        exported = handle_api(agent, "/api/glance",
                              {"action": "export"})["json"]
        other = Aanvi()
        result = handle_api(other, "/api/glance",
                            {"action": "import", "json": exported})
        self.assertEqual(result["imported"], 1)
        again = handle_api(other, "/api/glance",
                           {"action": "import", "json": exported})
        self.assertEqual(again["imported"], 0)  # duplicates skipped
        agent.close()
        other.close()


if __name__ == "__main__":
    unittest.main()
