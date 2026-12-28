"""Personal warm learning, emotional voice, offline/PWA, free cloud."""

import json
import os
import tempfile
import threading
import unittest
import urllib.request

from aanvi import persona
from aanvi.agent import Aanvi
from integrations import LocalLLM, export_bundle, import_bundle
from server import handle_api, make_server


class TestLearning(unittest.TestCase):
    def test_learns_name_tone_length_mix(self):
        agent = Aanvi()
        result = agent.command(
            "call me Vaibhav, keep answers short and be playful")
        self.assertEqual(agent.persona["name"], "Vaibhav")
        self.assertEqual(agent.persona["tone"], "playful")
        self.assertEqual(agent.persona["length"], "short")
        self.assertIn("Call you Vaibhav", result["learned"])
        agent.command("mix in Telugu please")
        self.assertEqual(agent.persona["language_mix"], "telugu")

    def test_i_am_tired_is_not_a_name(self):
        agent = Aanvi()
        agent.command("I am tired today")
        self.assertEqual(agent.persona["name"], "")

    def test_interests_counted_from_own_words(self):
        agent = Aanvi()
        agent.command("remember train platform nine for my trip")
        agent.command("remind me to book the train tomorrow")
        self.assertIn("trains & travel",
                      persona.top_interests(agent.persona))

    def test_persona_persists_and_can_be_forgotten(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "a.db")
            first = Aanvi(db)
            first.command("call me Vaibhav")
            first.close()
            second = Aanvi(db)
            self.assertEqual(second.persona["name"], "Vaibhav")
            second.set_persona(forget=True)
            self.assertEqual(second.persona["name"], "")
            self.assertGreater(second.persona["interactions"], 0)
            second.close()

    def test_set_persona_validates(self):
        agent = Aanvi()
        with self.assertRaises(ValueError):
            agent.set_persona(tone="shouty")
        view = agent.set_persona(tone="calm", length="detailed")
        self.assertEqual(view["tone"], "calm")


class TestWarmChatAndEmotion(unittest.TestCase):
    def test_greeting_is_warm_day_one_and_personal_later(self):
        profile = persona.default_profile()
        self.assertIn("learn how you like things",
                      persona.greeting(profile, hour=9))
        profile["name"] = "Vaibhav"
        profile["interactions"] = 9
        profile["interests"] = {"writing": 4}
        greeting = persona.greeting(profile, hour=9)
        self.assertIn("Good morning, Vaibhav", greeting)
        self.assertIn("writing", greeting)

    def test_chat_feels_human_not_generic(self):
        agent = Aanvi()
        tired = agent.command("I am so tired today")
        self.assertIn("go slow", tired["reply"])
        self.assertEqual(tired["emotion"], "tired")
        self.assertLess(tired["voice"]["rate"], 0.95)
        sad = agent.command("I miss her")
        self.assertEqual(sad["emotion"], "sad")
        self.assertGreater(sad["voice"]["pause_ms"], 400)
        who = agent.command("who are you?")
        self.assertIn("yours", who["reply"])
        self.assertNotIn("As an AI", who["reply"])

    def test_greeting_does_not_hijack_commands(self):
        agent = Aanvi()
        result = agent.command("hi remember train platform nine")
        self.assertTrue(result.get("stored"))

    def test_unknown_is_warm_and_uses_memory(self):
        agent = Aanvi()
        agent.command("call me Vaibhav")
        agent.command("remember passport appointment Friday")
        result = agent.command("passport")
        self.assertIn("passport appointment", result["reply"].lower())
        self.assertNotIn("usage:", result["reply"])

    def test_emotion_voice_mapping(self):
        self.assertEqual(persona.detect_emotion("great news, yay!"),
                         "joyful")
        self.assertEqual(persona.detect_emotion("thank you so much"),
                         "grateful")
        self.assertEqual(persona.detect_emotion("plain words"), "warm")
        self.assertGreater(persona.voice_for("excited")["pitch"],
                           persona.voice_for("sad")["pitch"])


class TestPersonaPromptAndSync(unittest.TestCase):
    def test_prompt_is_personal(self):
        profile = persona.default_profile()
        profile.update(name="Vaibhav", tone="playful",
                       language_mix="telugu",
                       interests={"writing": 3},
                       learned=["Keep answers short"])
        prompt = persona.persona_prompt(profile, "- platform nine")
        for marker in ("Vaibhav", "playful", "telugu", "writing",
                       "platform nine", "never like"):
            self.assertIn(marker, prompt)

    def test_persona_travels_in_sync_bundle(self):
        source = Aanvi()
        source.command("call me Vaibhav, be calm")
        bundle = export_bundle(source, {"username": "vaibhav"})
        self.assertEqual(bundle["persona"]["name"], "Vaibhav")
        target = Aanvi()
        import_bundle(target, bundle)
        self.assertEqual(target.persona["name"], "Vaibhav")
        self.assertEqual(target.persona["tone"], "calm")

    def test_llm_receives_persona_system_prompt(self):
        captured = {}

        class FakeLLM(LocalLLM):
            def _request(self, path, payload=None, timeout=None):
                captured.update(payload)
                return {"message": {"content": "Platform nine, Vaibhav."}}

        agent = Aanvi()
        agent.command("call me Vaibhav")
        agent.command("remember train platform nine")
        result = handle_api(agent, "/api/llm",
                            {"action": "ask",
                             "text": "which train platform?"},
                            {"llm": FakeLLM(), "profiles": None,
                             "profile": None, "token": None})
        system = captured["messages"][0]["content"]
        self.assertIn("Vaibhav", system)
        self.assertIn("platform nine", system)
        self.assertTrue(result["available"])
        self.assertIn("voice", result)


class TestServerPersonaAndPWA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(
            port=0, llm=LocalLLM(url="http://127.0.0.1:9"))
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=5) as r:
            return r.status, r.headers.get_content_type(), r.read().decode()

    def post(self, path, payload):
        request = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=5) as r:
            return json.loads(r.read())

    def test_pwa_assets_and_health(self):
        status, kind, body = self.get("/manifest.webmanifest")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["short_name"], "Aanvi")
        _, _, sw = self.get("/sw.js")
        self.assertIn("aanvi-shell", sw)
        self.assertIn("/api/", sw)  # API never cached
        _, kind, icon = self.get("/icon.svg")
        self.assertEqual(kind, "image/svg+xml")
        _, _, health = self.get("/health")
        self.assertTrue(json.loads(health)["ok"])

    def test_persona_api_and_ui_markers(self):
        self.post("/api/aanvi", {"text": "call me Vaibhav"})
        data = self.post("/api/persona", {"action": "get"})
        self.assertEqual(data["persona"]["name"], "Vaibhav")
        self.assertIn("Vaibhav", data["greeting"])
        data = self.post("/api/persona",
                         {"action": "set", "tone": "playful"})
        self.assertEqual(data["persona"]["tone"], "playful")
        _, _, page = self.get("/")
        for marker in ("How Aanvi knows you", "manifest.webmanifest",
                       "serviceWorker", "aanvi-offline-queue",
                       "Her voice on this device", "greeting",
                       "Every device, even offline"):
            self.assertIn(marker, page)


class TestFreeCloudDocs(unittest.TestCase):
    def test_docs_and_deploy_files_exist_and_are_honest(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        for name in ("docs/OFFLINE-AND-DEVICES.md", "docs/FREE-CLOUD.md",
                     "Dockerfile"):
            self.assertTrue(os.path.exists(os.path.join(root, name)), name)
        self.assertFalse(os.path.exists(os.path.join(root, "render.yaml")))
        with open(os.path.join(root, "docs/FREE-CLOUD.md"),
                  encoding="utf-8") as handle:
            cloud = handle.read()
        self.assertIn("Oracle", cloud)
        self.assertIn("SnapDeploy", cloud)
        self.assertIn("aanvi-master-ac7b6.containers.snapdeploy.app", cloud)
        self.assertIn("Checked live", cloud)
        self.assertNotIn("Render", cloud)
        self.assertIn("Tailscale", cloud)
        with open(os.path.join(root, "Dockerfile"), encoding="utf-8") as h:
            self.assertIn("/health", h.read())


if __name__ == "__main__":
    unittest.main()


class TestPremiumAndLiveVoice(unittest.TestCase):
    def test_premium_and_live_conversation_markers(self):
        from ui import INDEX_HTML
        for marker in ("premium polish", "Talk with Aanvi",
                       "Start talking", "liveOrb", "transcript",
                       "Tap Talk. She helps while you speak.",
                       "startListening", "speakLive", "addBubble"):
            self.assertIn(marker, INDEX_HTML)
