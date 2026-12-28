import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout

from aanvi import cli as aanvi_cli
from fintrace import cli as fintrace_cli
from glance import cli as glance_cli
from server import make_server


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


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(port=0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_index_and_404(self):
        status, body = http("GET", self.base + "/")
        self.assertEqual(status, 200)
        self.assertIn("AANVI", body)
        self.assertEqual(http("GET", self.base + "/nope")[0], 404)
        self.assertEqual(
            http("POST", self.base + "/nope", '{"text": "hi"}')[0], 404)

    def test_command_roundtrip(self):
        status, body = http(
            "POST", self.base + "/command",
            json.dumps({"text": "remember server train platform"}))
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["stored"])
        status, body = http(
            "POST", self.base + "/command",
            json.dumps({"text": "recall server train"}))
        self.assertTrue(json.loads(body)["results"])

    def test_bad_requests_are_400_not_crashes(self):
        for body in ("not json", '{"text": 123}', "{}", "[1,2]"):
            status, payload = http("POST", self.base + "/command", body)
            self.assertEqual(status, 400, body)
            self.assertIn("error", json.loads(payload))
        # Server still alive after the bad requests.
        self.assertEqual(http("GET", self.base + "/")[0], 200)

    def test_oversized_body_rejected(self):
        status, _ = http("POST", self.base + "/command",
                         json.dumps({"text": "x" * 70000}))
        self.assertEqual(status, 413)


class TestClis(unittest.TestCase):
    def run_cli(self, main, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_aanvi_cli_persists_via_env_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("AANVI_DB")
            os.environ["AANVI_DB"] = os.path.join(tmp, "aanvi.db")
            try:
                code, out, _ = self.run_cli(
                    aanvi_cli.main, ["remember", "cli", "train", "platform"])
                self.assertEqual(code, 0)
                self.assertTrue(json.loads(out)["stored"])
                code, out, _ = self.run_cli(
                    aanvi_cli.main, ["recall", "cli", "train"])
                self.assertTrue(json.loads(out)["results"])
            finally:
                if old is None:
                    os.environ.pop("AANVI_DB", None)
                else:
                    os.environ["AANVI_DB"] = old

    def test_aanvi_cli_usage(self):
        code, _, err = self.run_cli(aanvi_cli.main, [])
        self.assertEqual(code, 2)
        self.assertIn("usage", err)

    def test_glance_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("GLANCE_DB")
            os.environ["GLANCE_DB"] = os.path.join(tmp, "glance.db")
            try:
                code, out, _ = self.run_cli(
                    glance_cli.main, ["capture", "glance cli memory"])
                self.assertEqual(code, 0)
                self.assertTrue(json.loads(out)["stored"])
                code, out, _ = self.run_cli(
                    glance_cli.main, ["recall", "glance", "memory"])
                self.assertTrue(json.loads(out))
            finally:
                if old is None:
                    os.environ.pop("GLANCE_DB", None)
                else:
                    os.environ["GLANCE_DB"] = old
        code, out, _ = self.run_cli(
            glance_cli.main,
            ["summarize", "Cats sleep all day. Dogs bark. Birds fly."])
        self.assertEqual(code, 0)
        self.assertIn("Cats", out)
        code, _, err = self.run_cli(glance_cli.main, ["bogus", "x"])
        self.assertEqual(code, 2)
        self.assertIn("usage", err)

    def test_fintrace_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ledger.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("date,description,amount,entity\n"
                             "2026-12-26,Invoice to Acme,10000,Acme\n"
                             "2026-12-28,Salary,3000,Employer\n")
            code, out, _ = self.run_cli(fintrace_cli.main, [path, "13000"])
            self.assertEqual(code, 0)
            self.assertIn("FINTRACE evidence report", out)
            self.assertIn("reconciled: True", out)

    def test_fintrace_cli_errors_are_clean(self):
        code, _, err = self.run_cli(fintrace_cli.main, [])
        self.assertEqual(code, 2)
        self.assertIn("usage", err)
        code, _, err = self.run_cli(
            fintrace_cli.main, ["/nonexistent/ledger.csv"])
        self.assertEqual(code, 1)
        self.assertIn("error", err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
