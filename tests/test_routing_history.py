"""Aanvi routes every module; one history per module, both doors."""

import os
import tempfile
import unittest

import server
from aanvi.agent import Aanvi
from integrations import export_bundle, import_bundle
from ui import INDEX_HTML


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def ask(self, text):
        result = self.agent.command(text)
        self.assertNotIn("error", result, f"{text}: {result}")
        return result

    def test_every_module_reachable_by_asking(self):
        cases = [
            ("today", "today"),
            ("remember train platform nine", "glance"),
            ("recall train platform", "glance"),
            ("open youtube.com", "browser"),
            ("translate Bahnhof Ausgang", "worldlens"),
            ("add word Zug = train", "worldlens"),
            ("teach me Spanish", "learn"),
            ("learn progress", "learn"),
            ("assignment History essay tomorrow", "study"),
            ("flashcard Capital of Nepal? = Kathmandu", "study"),
            ("quiz me", "study"),
            ("cite Smith | 2020 | Memory | Journal", "study"),
            ("compare prices: Shop A 100 + 5 shipping, "
             "Shop B 90 + 20 shipping", "buywise"),
            ("check amounts 10, 10, 5000", "fintrace"),
            ("where did my money go", "fintrace"),
            ("show overlay", "overlay"),
            ("my profile", "profile"),
            ("my skills", "grow"),
            ("which apps are connected", "apps"),
            ("daily brief", "today"),
            ("what can you do?", "aanvi"),
        ]
        for text, module in cases:
            with self.subTest(text=text):
                self.assertEqual(self.ask(text)["module"], module)
                self.assertTrue(
                    self.agent.history_for(module),
                    f"no {module} history after {text!r}")

    def test_near_by_voice_with_consent_rails(self):
        blocked = self.ask("share with Partner: sunset Saturday")
        self.assertEqual(blocked["module"], "near")
        self.assertIn("not said yes", blocked["reply"])
        self.assertEqual(self.agent.near.timeline(), [])
        self.ask("allow sharing with Partner")
        shared = self.ask("share with Partner: sunset Saturday")
        self.assertIn("Shared with Partner", shared["reply"])
        self.ask("plan date: cook together tomorrow")
        self.ask("add movie Amelie")
        self.assertIn("Amelie", self.ask("pick a movie")["reply"])
        self.ask("create game Know me")
        summaries = [h["summary"]
                     for h in self.agent.history_for("near")]
        self.assertTrue(any("Shared with Partner" in s
                            for s in summaries))
        self.assertTrue(any("Date planned" in s for s in summaries))
        self.assertTrue(all(h["via"] == "aanvi"
                            for h in self.agent.history_for("near")))

    def test_buywise_and_fintrace_actually_compute(self):
        ranked = self.ask(
            "compare prices: A 100 + 5 shipping, B 90 + 20 shipping")
        self.assertEqual(ranked["ranked"][0]["name"], "A")
        self.assertEqual(ranked["ranked"][0]["total"], 105.0)
        money = self.ask("check amounts 10, 10, 5000")
        flags = [f for a in money["money"]["anomalies"]
                 for f in a["flags"]]
        self.assertIn("duplicate", flags)
        self.assertIn("round_amount", flags)

    def test_lesson_answers_inline_not_open_tab(self):
        result = self.ask("teach me Spanish")
        self.assertTrue(result["lesson"]["phrases"])
        self.assertNotIn("Open LEARN", result["reply"])

    def test_history_question_reads_module_slice(self):
        self.ask("teach me Spanish")
        result = self.ask("history in learn")
        self.assertEqual(result["module"], "learn")
        self.assertTrue(result["history_items"])
        # Asking about history does not itself pollute history.
        count = len(self.agent.history_for("learn"))
        self.ask("history in learn")
        self.assertEqual(len(self.agent.history_for("learn")), count)


class HistoryTests(unittest.TestCase):
    def test_direct_use_and_aanvi_share_one_history(self):
        agent = Aanvi()
        server.handle_api(agent, "/api/buywise", {"offers": [
            {"name": "A", "price": 10, "shipping": 1},
            {"name": "B", "price": 9, "shipping": 5}]})
        server.handle_api(agent, "/api/aanvi", {
            "text": "compare prices: A 10 + 1, B 9 + 5"})
        history = agent.history_for("buywise")
        self.assertEqual([h["via"] for h in history],
                         ["aanvi", "direct"])  # newest first

    def test_direct_module_screens_record(self):
        agent = Aanvi()
        server.handle_api(agent, "/api/glance", {
            "action": "capture", "text": "passport Friday"})
        server.handle_api(agent, "/api/near", {
            "action": "consent", "person": "Partner", "ok": True})
        server.handle_api(agent, "/api/near", {
            "action": "share", "person": "Partner",
            "kind": "note", "text": "sunset"})
        server.handle_api(agent, "/api/fintrace", {
            "csv": "date,description,amount\n"
                   "2026-12-01,rent,500\n2026-12-01,rent,500\n"})
        server.handle_api(agent, "/api/learn", {"action": "lesson"})
        server.handle_api(agent, "/api/study", {"action": "quiz"})
        server.handle_api(agent, "/api/overlay", {
            "title": "Today", "lines": ["dentist"]})
        for module in ("glance", "near", "fintrace", "learn",
                       "study", "overlay"):
            entries = agent.history_for(module)
            self.assertTrue(entries, module)
            self.assertEqual(entries[0]["via"], "direct", module)
        # FINTRACE direct check feeds the Aanvi follow-up.
        result = agent.command("where did my money go")
        self.assertEqual(result["module"], "fintrace")

    def test_reads_do_not_pollute_history(self):
        agent = Aanvi()
        server.handle_api(agent, "/api/state", {})
        server.handle_api(agent, "/api/history", {})
        server.handle_api(agent, "/api/capabilities", {})
        self.assertEqual(agent.history, [])

    def test_history_api_and_clear(self):
        agent = Aanvi()
        agent.command("teach me Spanish")
        found = server.handle_api(agent, "/api/history",
                                  {"module": "learn"})
        self.assertTrue(found["history"])
        self.assertIn("learn", found["by_module"])
        server.handle_api(agent, "/api/history",
                          {"action": "clear", "module": "learn"})
        self.assertEqual(agent.history_for("learn"), [])
        with self.assertRaises(ValueError):
            server.handle_api(agent, "/api/history",
                              {"module": "nope"})

    def test_history_persists_and_syncs(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "aanvi.db")
            agent = Aanvi(db)
            agent.command("teach me Spanish")
            agent.close()
            again = Aanvi(db)
            self.assertTrue(again.history_for("learn"))
            bundle = export_bundle(again)
            other = Aanvi()
            import_bundle(other, bundle)
            import_bundle(other, bundle)  # idempotent
            self.assertEqual(len(other.history_for("learn")), 1)
            again.close()

    def test_state_carries_history_for_ui(self):
        agent = Aanvi()
        result = server.handle_api(agent, "/api/aanvi",
                                   {"text": "teach me Spanish"})
        self.assertTrue(result["state"]["history"]["learn"])

    def test_ui_shows_history_on_every_panel(self):
        self.assertIn("history-card", INDEX_HTML)
        self.assertIn('id="history-${m.id}"', INDEX_HTML)
        self.assertIn("via Aanvi", INDEX_HTML)
        self.assertIn("data-history-clear", INDEX_HTML)
        self.assertIn("history in near", INDEX_HTML)


if __name__ == "__main__":
    unittest.main()
