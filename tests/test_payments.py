"""Due payments: Gmail/told -> dashboard -> approve = handoff only."""

import base64
import json
import os
import tempfile
import unittest

from aanvi import payments as pay
from aanvi.agent import Aanvi
from connectors import ConnectorManager, ConnectorStore
from integrations import export_bundle, import_bundle
from server import handle_api, seed_demo
from ui import INDEX_HTML


class ParserTests(unittest.TestCase):
    def test_told_bill(self):
        f = pay.parse_payment_text(
            "I owe City Power €84.20 due tomorrow ref INV-9")
        self.assertEqual(f["payee"], "City Power")
        self.assertEqual(f["amount"], 84.20)
        self.assertEqual(f["currency"], "EUR")
        self.assertEqual(f["reference"], "INV-9")
        self.assertIsNotNone(f["due"])

    def test_european_amount_and_date(self):
        f = pay.parse_payment_text(
            "Rechnung von Stadtwerke: Betrag 1.234,56 €, "
            "Fälligkeit 05.01.2027, Rechnungsnummer R-77")
        self.assertEqual(f["amount"], 1234.56)
        self.assertEqual(f["due"], "2027-01-05")

    def test_no_amount_no_payment(self):
        self.assertIsNone(pay.parse_payment_text("lunch tomorrow?"))

    def test_full_iban_never_kept(self):
        iban = "DE89 3704 0044 0532 0130 00"
        f = pay.parse_payment_text(
            f"Invoice from City Power €84.20 due 2027-01-05 "
            f"IBAN {iban}")
        self.assertEqual(f["iban_last4"], "3000")
        self.assertNotIn("3704", json.dumps(f))
        self.assertNotIn("3704", pay.redact_secrets(iban))


class AgentPaymentTests(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def test_approve_is_handoff_not_payment(self):
        r = self.agent.command(
            "I owe City Power €84.20 due tomorrow ref INV-9")
        pid = r["payment"]["id"]
        out = self.agent.command(f"approve payment {pid}")
        self.assertFalse(out["paid"])
        self.assertIn("Bank handoff", out["handoff"])
        self.assertIn("Nothing has been paid", out["reply"])
        self.assertEqual(
            self.agent.payments[0]["status"], "approved_handoff")
        done = self.agent.command(f"mark payment {pid} paid")
        self.assertIn("Marked paid", done["reply"])
        self.assertEqual(self.agent.due_payments(), [])

    def test_dedupe_and_dashboard(self):
        text = "I owe City Power €84.20 due tomorrow ref INV-9"
        self.agent.command(text)
        again = self.agent.command(text)
        self.assertTrue(again["payment"].get("duplicate"))
        self.assertEqual(len(self.agent.payments), 1)
        summary = self.agent.payments_summary()
        self.assertEqual(summary["totals"], {"EUR": 84.20})
        self.assertIn("payment(s) due",
                      " ".join(self.agent.daily_brief()["lines"]))
        self.assertEqual(
            len(self.agent.search("City Power")["payments"]), 1)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "a.db")
            first = Aanvi(db=db)
            first.command("I owe City Power €84.20 due tomorrow")
            first.close()
            second = Aanvi(db=db)
            self.assertEqual(len(second.payments), 1)
            self.assertEqual(second.payments[0]["payee"],
                             "City Power")
            second.close()

    def test_sync_roundtrip(self):
        self.agent.command("I owe City Power €84.20 due tomorrow")
        other = Aanvi()
        import_bundle(other, export_bundle(self.agent))
        import_bundle(other, export_bundle(self.agent))
        self.assertEqual(len(other.payments), 1)


def _gmail_http_factory():
    body = ("Dear customer, your invoice from City Power is ready. "
            "Amount due: €84.20. Due date: 2027-01-05. "
            "Invoice INV-1042. IBAN DE89 3704 0044 0532 0130 00")
    encoded = base64.urlsafe_b64encode(body.encode()).decode()

    def http(method, url, headers=None, body=None, form=None):
        if "messages?" in url:
            return 200, {"messages": [{"id": "m1"}, {"id": "m2"}]}
        if "/messages/m1" in url:
            return 200, {"payload": {
                "mimeType": "multipart/alternative",
                "headers": [
                    {"name": "Subject",
                     "value": "Your City Power invoice"},
                    {"name": "From",
                     "value": "City Power <billing@citypower.example>"}],
                "parts": [{"mimeType": "text/plain",
                           "body": {"data": encoded}}]}}
        if "/messages/m2" in url:
            return 200, {"snippet": "Your weekly newsletter",
                         "payload": {"headers": [
                             {"name": "Subject",
                              "value": "Newsletter"}]}}
        return 404, {}
    return http


class GmailScanTests(unittest.TestCase):
    def test_scan_imports_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ConnectorStore(os.path.join(tmp, "c.json"))
            store.set_connection("gmail", {
                "kind": "oauth", "access_token": "x",
                "expires_at": 9999999999, "account": "me@example.com"})
            manager = ConnectorManager(store, http=_gmail_http_factory())
            found = manager.gmail_bills()
            self.assertEqual(found["scanned"], 2)
            self.assertEqual(len(found["candidates"]), 1)
            cand = found["candidates"][0]
            self.assertEqual(cand["amount"], 84.20)
            self.assertEqual(cand["due"], "2027-01-05")
            self.assertEqual(cand["iban_last4"], "3000")
            self.assertNotIn("3704", json.dumps(cand))
            agent = Aanvi()
            first = agent.import_payment_candidates(
                found["candidates"], source="gmail")
            second = agent.import_payment_candidates(
                found["candidates"], source="gmail")
            self.assertEqual(len(first["added"]), 1)
            self.assertEqual(len(second["added"]), 0)
            self.assertEqual(agent.payments[0]["source"], "gmail")

    def test_scan_without_gmail_is_plain(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = ConnectorManager(
                ConnectorStore(os.path.join(tmp, "c.json")))
            with self.assertRaises(ValueError) as ctx:
                manager.gmail_bills()
            self.assertIn("Connect Gmail in APPS", str(ctx.exception))


class ApiUiTests(unittest.TestCase):
    def test_api_flow(self):
        agent = Aanvi()
        r = handle_api(agent, "/api/payments", {
            "action": "import_text",
            "text": "Invoice from City Power €84.20 due 2027-01-05"})
        pid = r["payment"]["id"]
        r = handle_api(agent, "/api/payments",
                       {"action": "approve", "id": pid})
        self.assertFalse(r["paid"])
        self.assertIn("your own bank", r["handoff"])
        r = handle_api(agent, "/api/payments",
                       {"action": "mark_paid", "id": pid})
        self.assertEqual(r["payments"]["payments"], [])
        history = agent.history_for("fintrace")
        self.assertTrue(any("approve" in h["action"]
                            for h in history))

    def test_demo_and_ui_markers(self):
        agent = Aanvi()
        state = seed_demo(agent)
        self.assertGreaterEqual(
            len(state["payments"]["payments"]), 2)
        for marker in ("Due payments", "Scan Gmail for bills",
                       "Approve → bank handoff", "Mark paid",
                       "never links your bank", "/api/payments",
                       "payHandoff"):
            self.assertIn(marker, INDEX_HTML, marker)


if __name__ == "__main__":
    unittest.main()
