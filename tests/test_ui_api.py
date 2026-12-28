"""Browser UI page and the JSON API behind its seven module toggles."""

import json
import threading
import unittest
import urllib.error
import urllib.request

from server import make_server

MODULES = ["AANVI", "GLANCE", "NEAR", "FINTRACE",
           "WORLDLENS", "BUYWISE", "OVERLAY"]


def http(method, url, body=None):
    request = urllib.request.Request(
        url,
        data=body.encode() if isinstance(body, str) else body,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()


class TestUiApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(port=0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, path, payload):
        status, body = http("POST", self.base + path, json.dumps(payload))
        return status, json.loads(body)

    def test_index_has_all_seven_toggles(self):
        status, body = http("GET", self.base + "/?demo=1")
        self.assertEqual(status, 200)
        for name in MODULES:
            self.assertIn(name, body)
        self.assertIn("Try with sample data", body)
        self.assertNotIn("POST /command {text}</p>", body)  # old bare page
        # Plain user language: no backend/code jargon in the page.
        for plain in ("Ask Aanvi", "Waiting for your OK", "Check my entries",
                      "Download my data", "stays on this device"):
            self.assertIn(plain, body)
        for jargon in ("TF-IDF", "provenance", "Benford", "approval_required",
                       "Export JSON", "local LLM", "forensic"):
            self.assertNotIn(jargon, body)

    def test_demo_seeds_state(self):
        status, data = self.post("/api/demo", {})
        self.assertEqual(status, 200)
        self.assertIn("book dentist",
                      [t["text"] for t in data["state"]["tasks"]])
        self.assertEqual(data["state"]["ledger"][0]["status"],
                         "approval_required")

    def test_aanvi_and_glance_roundtrip(self):
        status, data = self.post("/api/aanvi",
                                 {"text": "remember ui train platform"})
        self.assertEqual(status, 200)
        self.assertTrue(data["result"]["stored"])
        status, data = self.post(
            "/api/glance", {"action": "recall", "query": "ui train"})
        self.assertTrue(data["results"])
        status, data = self.post(
            "/api/glance",
            {"action": "summarize",
             "text": "Cats sleep all day. Dogs bark. Birds fly."})
        self.assertIn("Cats", data["summary"])

    def test_near_consent_gate(self):
        status, data = self.post(
            "/api/near", {"action": "share", "person": "Stranger",
                          "kind": "note", "text": "hello"})
        self.assertEqual(status, 200)
        self.assertFalse(data["shared"])
        self.post("/api/near", {"action": "consent",
                                "person": "Stranger", "ok": True})
        status, data = self.post(
            "/api/near", {"action": "share", "person": "Stranger",
                          "kind": "note", "text": "hello"})
        self.assertTrue(data["shared"])

    def test_fintrace_worldlens_buywise_overlay(self):
        csv = ("date,description,amount,entity\n"
               "2026-12-26,Invoice to Acme,10000,Acme\n"
               "2026-12-26,Invoice to Acme,10000,Acme\n")
        status, data = self.post("/api/fintrace",
                                 {"csv": csv, "threshold": 10000,
                                  "expected": 20000})
        self.assertEqual(status, 200)
        self.assertTrue(data["reconcile"]["reconciled"])
        self.assertTrue(any("duplicate" in a["flags"]
                            for a in data["anomalies"]))

        status, data = self.post("/api/worldlens",
                                 {"text": "Bahnhof Ausgang"})
        self.assertEqual(data["glossary"]["bahnhof"], "station")

        status, data = self.post("/api/buywise", {"offers": [
            {"name": "A", "price": 40, "shipping": 13},
            {"name": "B", "price": 48, "shipping": 0}]})
        self.assertEqual(data["ranked"][0]["name"], "B")

        status, data = self.post("/api/overlay",
                                 {"title": "Next train",
                                  "lines": ["S9 platform 9"]})
        self.assertIn("NEXT TRAIN", data["card"])

    def test_bad_api_requests_are_400_or_404(self):
        self.assertEqual(self.post("/api/aanvi", {})[0], 400)
        self.assertEqual(
            self.post("/api/glance", {"action": "bogus"})[0], 400)
        self.assertEqual(self.post("/api/buywise", {"offers": []})[0], 400)
        self.assertEqual(self.post("/api/nope", {})[0], 404)
        self.assertEqual(
            self.post("/api/fintrace", {"csv": "nope"})[0], 400)


if __name__ == "__main__":
    unittest.main()
