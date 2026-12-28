"""iPhone Safari / installed PWA Talk microphone regression tests.

SpeechRecognition alone does not show an iOS permission prompt.
Talk must call getUserMedia in the tap, then record and transcribe
when recognition is missing or unreliable on iOS.
"""
import json
import threading
import unittest
import urllib.error
import urllib.request

import server as server_mod
from brains import BrainStore
from ui import INDEX_HTML


class IPhoneMicUiTests(unittest.TestCase):
    def test_tap_requests_mic_before_anything_async(self):
        for marker in (
                "navigator.mediaDevices.getUserMedia({audio:{",
                "const mic = requestMicrophone();",
                "startLiveWithMic(requestMicrophone())",
                "listenOnce(mic,",
                "window.MediaRecorder",
                '"/api/transcribe?lang="',
                "audio/mp4"):
            self.assertIn(marker, INDEX_HTML)
        home = INDEX_HTML.index('$("#homeTalk").onclick')
        self.assertLess(
            INDEX_HTML.index("requestMicrophone()", home),
            INDEX_HTML.index('select("aanvi")', home))

    def test_ios_records_instead_of_speech_recognition(self):
        self.assertIn("if(!SR || isiOS) return recordAndTranscribe",
                      INDEX_HTML)
        self.assertIn("recognition-", INDEX_HTML)
        self.assertIn("recordAndTranscribe(again, lang, opts)",
                      INDEX_HTML)

    def test_denied_steps_and_typed_fallback(self):
        for marker in ("Microphone is blocked. On iPhone: Settings",
                       "Privacy and Security, Microphone",
                       "Website Settings, Microphone, Allow",
                       "Typing works now",
                       '$("#aCmd").focus()',
                       "if(input) input.focus()"):
            self.assertIn(marker, INDEX_HTML)


class TranscribeBrainTests(unittest.TestCase):
    def test_no_brain_honest_free_route(self):
        with self.assertRaisesRegex(ValueError, "free Groq key"):
            BrainStore().transcribe(b"audio-bytes", "audio/mp4", "en")

    def test_groq_whisper_mock(self):
        store = BrainStore()
        store.connect("groq", "gsk-test-key-123456")
        seen = {}

        def transport(url, fields, field, filename, data, mime, headers):
            seen.update(url=url, fields=fields, filename=filename,
                        data=data, mime=mime, headers=headers)
            return {"text": "remind me tomorrow"}

        result = store.transcribe(b"fake-m4a", "audio/mp4", "en",
                                  transport=transport)
        self.assertEqual(result["text"], "remind me tomorrow")
        self.assertEqual(seen["fields"]["model"],
                         "whisper-large-v3-turbo")
        self.assertEqual(seen["filename"], "talk.m4a")
        self.assertIn("api.groq.com", seen["url"])

    def test_gemini_audio_mock(self):
        store = BrainStore()
        store.connect("gemini", "gemini-test-key-123")
        result = store.transcribe(
            b"fake", "audio/mp4", "en",
            transport=lambda url, payload, headers: {
                "candidates": [{"content": {"parts": [
                    {"text": "hello aanvi"}]}}]})
        self.assertEqual(result["text"], "hello aanvi")


class TranscribeEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = server_mod.make_server(port=0, require_auth=True)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.thread = threading.Thread(target=cls.srv.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, path, data, content_type, cookie=None):
        headers = {"Content-Type": content_type}
        if cookie:
            headers["Cookie"] = cookie
        req = urllib.request.Request(self.base + path, data=data,
                                     headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, dict(r.headers), json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), json.loads(e.read() or b"{}")

    def test_headers_allow_mic_and_guest_blocked(self):
        code, headers, _ = self.call(
            "/api/transcribe?lang=en", b"fake", "audio/mp4")
        self.assertEqual(code, 401)
        self.assertIn("microphone=(self)",
                      headers.get("Permissions-Policy", ""))

    def test_profile_without_brain_gets_clear_next_step(self):
        code, headers, _ = self.call(
            "/api/auth",
            json.dumps({"action": "register", "username": "micuser",
                        "password": "longenough1"}).encode(),
            "application/json")
        self.assertEqual(code, 200)
        cookie = headers["Set-Cookie"].split(";")[0]
        code, _, data = self.call(
            "/api/transcribe?lang=en", b"fake-m4a", "audio/mp4", cookie)
        self.assertEqual(code, 400)
        self.assertIn("Groq", data["error"])


if __name__ == "__main__":
    unittest.main()
