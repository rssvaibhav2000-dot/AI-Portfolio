"""Local LLM (optional), local profiles, and sync bundle roundtrip."""

import io
import json
import threading
import unittest
import urllib.request
from unittest import mock

from aanvi.agent import Aanvi
from integrations import (LocalLLM, ProfileStore, export_bundle,
                          import_bundle)
from server import make_server


class TestLocalLLM(unittest.TestCase):
    def test_cloud_url_rejected(self):
        with self.assertRaises(ValueError):
            LocalLLM(url="https://api.example.com")
        with self.assertRaises(ValueError):
            LocalLLM(kind="bogus")

    def test_status_when_not_running_is_honest(self):
        llm = LocalLLM(url="http://127.0.0.1:9")  # nothing listens there
        status = llm.status()
        self.assertFalse(status["available"])
        self.assertIn("ollama pull", status["hint"])
        with self.assertRaises(RuntimeError):
            llm.chat("hello")

    def test_ollama_chat_parsed(self):
        payload = json.dumps(
            {"message": {"content": "Platform nine."}}).encode()

        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        llm = LocalLLM()
        with mock.patch("integrations.urllib.request.urlopen",
                        return_value=FakeResponse(payload)) as opened:
            result = llm.chat("which platform?", "- train platform nine")
        self.assertEqual(result["reply"], "Platform nine.")
        self.assertEqual(result["source"], "local-llm")
        request = opened.call_args[0][0]
        self.assertTrue(request.full_url.endswith("/api/chat"))
        body = json.loads(request.data)
        self.assertIn("platform nine", body["messages"][1]["content"])


class TestProfiles(unittest.TestCase):
    def test_register_login_logout(self):
        store = ProfileStore()
        result = store.register("vaibhav", "correct horse", "Vaibhav", "te")
        self.assertEqual(result["profile"]["language"], "te")
        self.assertEqual(
            store.profile_for_token(result["token"])["username"], "vaibhav")
        with self.assertRaises(ValueError):
            store.register("vaibhav", "another password")
        with self.assertRaises(ValueError):
            store.login("vaibhav", "wrong password")
        with self.assertRaises(ValueError):
            store.register("bad name!", "long enough")
        with self.assertRaises(ValueError):
            store.register("okname", "short")
        store.logout(result["token"])
        self.assertIsNone(store.profile_for_token(result["token"]))
        again = store.login("vaibhav", "correct horse")
        updated = store.update_profile("vaibhav", language="hi")
        self.assertEqual(updated["language"], "hi")
        self.assertTrue(again["token"])

    def test_password_never_stored_plain(self):
        store = ProfileStore()
        store.register("vaibhav", "correct horse")
        row = store.db.execute("SELECT * FROM profiles").fetchone()
        self.assertNotIn("correct horse", tuple(row))


class TestSync(unittest.TestCase):
    def test_bundle_roundtrip_merges_without_duplicates(self):
        source = Aanvi()
        source.command("remember Berlin train platform nine")
        source.command("add task book dentist")
        source.command("add Oat Milk to Groceries")
        source.command("request pay rent 500")
        source.near.set_consent("Partner", True)
        source.near.share("Partner", "plan", "Sunset Saturday")
        bundle = export_bundle(source, {"username": "vaibhav"})

        target = Aanvi()
        first = import_bundle(target, bundle)
        self.assertEqual(first["imported"],
                         {"memories": 1, "tasks": 1, "list_items": 1,
                          "near": 1})
        second = import_bundle(target, bundle)  # idempotent merge
        self.assertEqual(sum(second["imported"].values()), 0)
        self.assertEqual(target.memory.recall("train platform")[0]["text"],
                         "Berlin train platform nine")
        self.assertEqual(target.ledger[0]["status"], "approval_required")

    def test_bad_bundle_rejected(self):
        with self.assertRaises(ValueError):
            import_bundle(Aanvi(), {"bundle": "nope"})
        with self.assertRaises(ValueError):
            import_bundle(Aanvi(), {"bundle": "aanvi-sync", "version": 99})


class TestServerAuthAndSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(port=0, llm=LocalLLM(url="http://127.0.0.1:9"))
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, path, payload, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        request = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode(),
            headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read()), \
                    response.headers.get("Set-Cookie")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read()), None

    def test_profile_data_is_separate_and_syncs(self):
        self.post("/api/aanvi", {"text": "remember guest secret alpha"})
        status, data, cookie = self.post("/api/auth", {
            "action": "register", "username": "vaibhav",
            "password": "correct horse", "display_name": "Vaibhav"})
        self.assertEqual(status, 200)
        self.assertIn("HttpOnly", cookie)
        token = data["token"]

        _, data, _ = self.post(
            "/api/aanvi", {"text": "recall guest secret"}, token)
        self.assertEqual(data["result"]["results"], [])  # own memory
        self.post("/api/aanvi",
                  {"text": "remember profile train platform"}, token)

        _, data, _ = self.post("/api/sync", {"action": "export"}, token)
        self.assertEqual(len(data["bundle"]["memories"]), 1)
        _, data, _ = self.post("/api/auth", {"action": "me"}, token)
        self.assertEqual(data["profile"]["username"], "vaibhav")
        self.assertFalse(data["llm"]["available"])

        # LLM ask falls back to memory, honestly labelled.
        _, data, _ = self.post("/api/llm", {
            "action": "ask", "text": "which train platform?"}, token)
        self.assertFalse(data["available"])
        self.assertIn("profile train platform", data["reply"])

        status, _, _ = self.post("/api/auth", {
            "action": "login", "username": "vaibhav",
            "password": "wrong password"})
        self.assertEqual(status, 400)

    def test_index_has_profile_voice_and_llm(self):
        with urllib.request.urlopen(self.base + "/", timeout=5) as response:
            body = response.read().decode()
        for marker in ("PROFILE", "Ask local LLM", "SpeechRecognition",
                       "speechSynthesis", "Export sync file",
                       "Create profile"):
            self.assertIn(marker, body)


if __name__ == "__main__":
    unittest.main()
