"""End-to-end smoke tests across AANVI + GLANCE + FINTRACE.

Detailed per-module coverage lives in test_glance.py, test_fintrace.py,
test_aanvi.py and test_server_cli.py.
"""

import unittest

from aanvi.agent import Aanvi
from aanvi.features import Near, buywise, overlay_card, worldlens
from fintrace.engine import FinTrace
from glance.store import MemoryStore


class TestPortfolioSmoke(unittest.TestCase):
    def test_glance_recall_provenance(self):
        store = MemoryStore()
        store.capture("Vaibhav lives in Berlin and writes novels",
                      "chat", "profile")
        results = store.recall("where Berlin novels")
        self.assertTrue(results)
        self.assertEqual(results[0]["provenance"], "chat")
        store.close()

    def test_glance_dedupe_permission(self):
        store = MemoryStore()
        store.capture("same text here")
        self.assertTrue(store.capture("same text here")["duplicate"])
        store.set_permission("secret", False)
        self.assertFalse(store.capture("x y z", "secret")["stored"])
        store.close()

    def test_glance_summarize_contradiction(self):
        store = MemoryStore()
        self.assertIn(
            "Cats sleep",
            store.summarize(
                "Cats sleep all day. Dogs bark. Birds fly. Fish swim.", 1))
        store.capture("the meeting is confirmed on friday morning")
        store.capture("the meeting is not confirmed on friday morning")
        self.assertTrue(store.contradictions())
        store.close()

    def test_fintrace(self):
        csv_text = (
            "date,description,amount,entity\n"
            "2026-12-26,Invoice to Acme,10000,Acme\n"
            "2026-12-26,Invoice to Acme,10000,Acme\n"
            "2026-12-28,Salary,3000,Employer\n"
        )
        trace = FinTrace.from_csv(csv_text)
        self.assertTrue(any("duplicate" in a["flags"]
                            for a in trace.anomalies()))
        self.assertTrue(trace.reconcile(23000)["reconciled"])
        self.assertIn("CSV line", trace.report_md())
        self.assertIn("1", trace.benford())

    def test_aanvi(self):
        agent = Aanvi()
        agent.command("remember Berlin train platform nine")
        self.assertTrue(agent.command("recall train platform")["results"])
        self.assertEqual(agent.detect_language("rechnung und bahnhof"),
                         "german")
        self.assertIn("pressure", agent.negotiate_flags("discount today only"))
        self.assertEqual(agent.request_action("pay", 50)["status"],
                         "approval_required")
        agent.close()

    def test_features(self):
        near = Near()
        self.assertFalse(near.share("a", "note", "hi")["shared"])
        near.set_consent("a", True)
        self.assertTrue(near.share("a", "note", "hi")["shared"])
        self.assertEqual(
            buywise([{"name": "x", "price": 10, "shipping": 5},
                     {"name": "y", "price": 12}])[0]["name"], "y")
        self.assertEqual(worldlens("bahnhof ausgang")["bahnhof"], "station")
        self.assertIn("TRAIN", overlay_card("train", ["U8"]))


if __name__ == "__main__":
    unittest.main()
