import unittest

from aanvi.agent import Aanvi
from aanvi.features import Near, buywise, overlay_card, worldlens


class TestAgentCommands(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_remember_and_recall(self):
        self.agent.command("remember Berlin train platform nine")
        results = self.agent.command("recall train platform")["results"]
        self.assertTrue(results)
        self.assertIn("platform nine", results[0]["text"])

    def test_tasks_and_lists_preserve_case(self):
        tasks = self.agent.command("add task Call the Bank")["tasks"]
        self.assertEqual([t["text"] for t in tasks], ["Call the Bank"])
        self.assertFalse(tasks[0]["done"])
        self.assertEqual(
            [t["text"] for t in self.agent.command("tasks")["tasks"]],
            ["Call the Bank"])
        lists = self.agent.command("add Oat Milk To Groceries")["lists"]
        self.assertEqual(lists, {"Groceries": [
            {"text": "Oat Milk", "done": False}]})
        self.assertEqual(self.agent.command("lists")["lists"], lists)

    def test_returned_state_is_a_copy(self):
        self.agent.command("add task one")
        self.agent.command("tasks")["tasks"].append("injected")
        self.assertEqual(
            [t["text"] for t in self.agent.command("tasks")["tasks"]],
            ["one"])

    def test_request_command_and_ledger(self):
        entry = self.agent.command("request pay rent 500")
        self.assertEqual(entry["action"], "pay rent")
        self.assertEqual(entry["amount"], 500.0)
        self.assertEqual(entry["status"], "approval_required")
        free = self.agent.command("request send email")
        self.assertEqual(free["status"], "approved")
        self.assertEqual(len(self.agent.command("ledger")["ledger"]), 2)

    def test_negotiation_and_translate(self):
        result = self.agent.command("negotiate this discount, today only")
        self.assertIn("pressure", result["flags"])
        glossary = self.agent.command("translate bahnhof, ausgang.")["glossary"]
        self.assertEqual(glossary["bahnhof"], "station")
        self.assertEqual(glossary["ausgang"], "exit")

    def test_unknown_and_empty_commands(self):
        self.assertEqual(self.agent.command("")["language"], "english")
        self.assertIn("reply", self.agent.command("hello there"))
        with self.assertRaises(TypeError):
            self.agent.command(None)
        with self.assertRaises(TypeError):
            self.agent.command(123)


class TestAgentHelpers(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_language_detection(self):
        self.assertEqual(self.agent.detect_language("rechnung und bahnhof"),
                         "german")
        self.assertEqual(self.agent.detect_language("meeru ela unnaru"),
                         "telugu")
        self.assertEqual(self.agent.detect_language("mera kaisa hai"),
                         "hindi")
        self.assertEqual(self.agent.detect_language("tapai kasto"),
                         "nepali")
        self.assertEqual(self.agent.detect_language("hello friend"),
                         "english")

    def test_negotiate_flags(self):
        flags = self.agent.negotiate_flags(
            "Last chance, trust me, actually the new price is higher")
        self.assertEqual(set(flags),
                         {"pressure", "vague_terms", "number_change"})
        self.assertEqual(self.agent.negotiate_flags("sounds fair"), [])

    def test_approval_ledger_rules(self):
        self.assertEqual(
            self.agent.request_action("pay", 50)["status"],
            "approval_required")
        self.assertEqual(
            self.agent.request_action("pay", 50, approved=True)["status"],
            "approved")
        self.assertEqual(
            self.agent.request_action("note", 0)["status"], "approved")
        for bad_amount in (-1, float("nan"), float("inf"), "50", True):
            with self.assertRaises(ValueError):
                self.agent.request_action("pay", bad_amount)
        with self.assertRaises(ValueError):
            self.agent.request_action("  ", 10)


class TestFeatures(unittest.TestCase):
    def test_near_consent_gate_and_revoke(self):
        near = Near()
        self.assertFalse(near.share("a", "note", "hi")["shared"])
        near.set_consent("a", True)
        self.assertTrue(near.share("a", "note", "hi")["shared"])
        near.set_consent("a", False)
        self.assertFalse(near.share("a", "note", "again")["shared"])
        self.assertEqual(len(near.timeline()), 1)
        near.timeline()[0]["text"] = "tampered"
        self.assertEqual(near.timeline()[0]["text"], "hi")

    def test_worldlens_punctuation_and_unknown(self):
        self.assertEqual(worldlens("Bahnhof, ausgang!"),
                         {"bahnhof": "station", "ausgang": "exit"})
        self.assertEqual(worldlens("nothing known here"), {})
        with self.assertRaises(TypeError):
            worldlens(None)

    def test_buywise_ranking_ties_and_no_mutation(self):
        offers = [{"name": "x", "price": 10, "shipping": 5, "rating": 5},
                  {"name": "y", "price": 12, "rating": 3},
                  {"name": "z", "price": 12, "rating": 4}]
        ranked = buywise(offers)
        self.assertEqual([o["name"] for o in ranked], ["z", "y", "x"])
        self.assertEqual(ranked[0]["total"], 12)
        self.assertNotIn("total", offers[0])

    def test_buywise_validation(self):
        for bad in ([{"name": "x"}], [{"price": -1}],
                    [{"price": 1, "shipping": "free"}],
                    [{"price": 1, "rating": "great"}], ["nope"]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                buywise(bad)
        self.assertEqual(buywise([]), [])

    def test_overlay_card(self):
        card = overlay_card("train", ["U8 to Pankow"])
        self.assertIn("TRAIN", card)
        for line in card.splitlines():
            self.assertEqual(len(line), 42)
        long_card = overlay_card("t", ["x" * 100], width=20)
        for line in long_card.splitlines():
            self.assertEqual(len(line), 20)
        with self.assertRaises(ValueError):
            overlay_card("t", ["x"], width=4)


if __name__ == "__main__":
    unittest.main()
