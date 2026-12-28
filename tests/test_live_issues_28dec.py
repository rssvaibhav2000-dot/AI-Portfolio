import json
import os
import tempfile
import threading
import unittest
import urllib.request

from brains import BrainStore, PROVIDERS
import server as server_mod
from ui import INDEX_HTML


class GroqLiveIssueTests(unittest.TestCase):
    def test_groq_default_is_live_free_model(self):
        self.assertEqual(PROVIDERS["groq"]["default_model"],
                         "openai/gpt-oss-20b")

    def test_stored_retired_model_migrates(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "brains.json")
            with open(path, "w") as fh:
                json.dump({"brains": {"groq": {
                    "key": " gsk_old_key_123456\n",
                    "model": "llama-3.3-70b-versatile"}},
                    "active": "groq"}, fh)
            store = BrainStore(path)
            brain = store.data["brains"]["groq"]
            self.assertEqual(brain["model"], "openai/gpt-oss-20b")
            self.assertEqual(brain["key"], "gsk_old_key_123456")

    def test_connect_validates_and_rolls_back_refused_key(self):
        store = BrainStore()
        def refused(url, payload, headers):
            raise ValueError("the brain refused that key or model: "
                             "model access denied")
        with self.assertRaisesRegex(ValueError, "model access"):
            store.connect("groq", "gsk_bad_key_123456",
                          validate=True, transport=refused)
        self.assertNotIn("groq", store.data["brains"])
        self.assertIsNone(store.data["active"])

    def test_connect_validates_good_key_and_cleans_paste(self):
        store = BrainStore()
        seen = {}
        def ok(url, payload, headers):
            seen.update(payload=payload, headers=headers)
            return {"choices": [{"message": {"content": "Hello"}}],
                    "usage": {"prompt_tokens": 1,
                              "completion_tokens": 1}}
        store.connect("groq", ' "gsk_good_key_123456" ',
                      model="llama-3.3-70b-versatile",
                      validate=True, transport=ok)
        self.assertEqual(seen["payload"]["model"],
                         "openai/gpt-oss-20b")
        self.assertEqual(seen["headers"]["Authorization"],
                         "Bearer gsk_good_key_123456")

    def test_groq_key_prefix_clear_error(self):
        with self.assertRaisesRegex(ValueError, "start with gsk_"):
            BrainStore().connect("groq", "sk-wrong-provider-key")


class SpeakAndRememberUiTests(unittest.TestCase):
    def test_speak_back_default_on_and_unlocked_in_tap(self):
        for marker in ('id="aSpeak" checked',
                       'id="liveSpeak" checked',
                       "function unlockSpeech()",
                       'document.addEventListener("pointerdown"',
                       "function queueSpeech(",
                       "setTimeout(start, 80)",
                       "aanvi-speak"):
            self.assertIn(marker, INDEX_HTML)

    def test_username_cookie_fallback(self):
        self.assertIn("aanvi_username=", INDEX_HTML)
        self.assertIn("Max-Age=7776000", INDEX_HTML)


class UsernameCookieServerTests(unittest.TestCase):
    def test_register_sets_session_and_username_cookies(self):
        srv = server_mod.make_server(port=0, require_auth=True)
        thread = threading.Thread(target=srv.serve_forever,
                                  daemon=True)
        thread.start()
        try:
            base = "http://127.0.0.1:%d" % srv.server_address[1]
            req = urllib.request.Request(
                base + "/api/auth",
                data=json.dumps({
                    "action": "register", "username": "vaibhav",
                    "password": "correct horse"}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST")
            with urllib.request.urlopen(req, timeout=5) as response:
                cookies = response.headers.get_all("Set-Cookie")
            self.assertTrue(any(c.startswith("aanvi_session=")
                                and "HttpOnly" in c for c in cookies))
            self.assertTrue(any(c.startswith("aanvi_username=vaibhav")
                                and "Max-Age=7776000" in c
                                for c in cookies))
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
