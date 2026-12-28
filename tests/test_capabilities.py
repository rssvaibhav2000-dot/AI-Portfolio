"""Aanvi knows what she can do: registry, router, API, UI, docs."""

import pathlib
import re
import unittest

from aanvi import capabilities as caps
from aanvi import persona
from aanvi.agent import Aanvi
import server
from ui import INDEX_HTML

ROOT = pathlib.Path(__file__).resolve().parent.parent


class RegistryTest(unittest.TestCase):
    def test_every_ui_tab_has_a_capability_entry(self):
        tabs = re.findall(r'\{id:"(\w+)", name:"([A-Z]+)"', INDEX_HTML)
        self.assertGreaterEqual(len(tabs), 14)
        self.assertEqual([t[0] for t in tabs],
                         [m["id"] for m in caps.MODULES])
        self.assertEqual([t[1] for t in tabs],
                         [m["name"] for m in caps.MODULES])

    def test_every_module_is_complete_and_honest(self):
        for module in caps.MODULES:
            self.assertTrue(module["summary"], module["id"])
            self.assertGreaterEqual(len(module["can"]), 2, module["id"])
            self.assertTrue(module["examples"], module["id"])
            self.assertTrue(module["limits"], module["id"])

    def test_answer_spells_out_everything(self):
        found = caps.answer()
        for module in caps.MODULES:
            self.assertIn(module["name"], found["reply"])
            self.assertIn(module["name"], found["spoken"])
            for limit in module["limits"]:
                self.assertIn(limit, found["reply"])
        self.assertIn("without your OK", found["reply"])

    def test_one_module_answer_and_aliases(self):
        for query in ("study", "STUDY", "students", "research"):
            found = caps.answer(query)
            self.assertEqual([m["id"] for m in found["modules"]],
                             ["study"])
        with self.assertRaises(ValueError):
            caps.answer("teleport")

    def test_installed_skills_are_listed(self):
        found = caps.answer(skills=[{"title": "Track water",
                                     "trigger": "water"}])
        self.assertIn("YOUR SKILLS", found["reply"])
        self.assertIn("Track water", found["reply"])


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_what_can_you_do_variants(self):
        for text in ("what can you do?", "What can you do",
                     "what are your features", "help",
                     "show me your capabilities",
                     "hi, what can Aanvi do?",
                     "how can you help me?"):
            result = self.agent.command(text)
            self.assertIn("capabilities", result, text)
            self.assertEqual(
                len(result["capabilities"]["modules"]),
                len(caps.MODULES), text)
            self.assertTrue(result["spoken"], text)

    def test_what_can_one_module_do(self):
        result = self.agent.command("what can STUDY do?")
        self.assertEqual(
            [m["id"] for m in result["capabilities"]["modules"]],
            ["study"])
        result = self.agent.command("what can you do in NEAR?")
        self.assertEqual(
            [m["id"] for m in result["capabilities"]["modules"]],
            ["near"])

    def test_short_answer_preference_never_truncates_it(self):
        self.agent.set_persona(length="short")
        result = self.agent.command("what can you do?")
        self.assertIn("FINTRACE", result["reply"])
        self.assertIn("PROFILE", result["reply"])

    def test_normal_commands_still_route(self):
        self.assertTrue(
            self.agent.command("remember platform nine").get("stored"))
        self.assertIn("task", self.agent.command(
            "remind me to call mum tomorrow"))


class ApiUiDocsTest(unittest.TestCase):
    def test_api_and_brain_intercept(self):
        agent = Aanvi()
        try:
            found = server.handle_api(
                agent, "/api/capabilities", {})["capabilities"]
            self.assertEqual(len(found["modules"]), len(caps.MODULES))
            one = server.handle_api(
                agent, "/api/capabilities",
                {"module": "learn"})["capabilities"]
            self.assertEqual(one["modules"][0]["id"], "learn")
            # Ask smarter answers from the registry, never a brain
            # inventing features (no brain connected here at all).
            ctx = {"llm": server.LocalLLM(), "brains": None,
                   "profile": None, "profiles": None}
            asked = server.handle_api(
                agent, "/api/llm",
                {"action": "ask", "text": "what can you do?"}, ctx)
            self.assertEqual(asked["source"], "capabilities")
            self.assertIn("STUDY", asked["reply"])
        finally:
            agent.close()

    def test_brain_prompt_knows_the_map(self):
        prompt = persona.persona_prompt(persona.default_profile())
        for module in caps.MODULES:
            self.assertIn(module["name"], prompt)
        self.assertIn("never invent a feature", prompt)

    def test_ui_cards_and_buttons(self):
        for marker in ("What can you do?", "capsGrid", "renderCaps",
                       "/api/capabilities", "homeCaps",
                       "What Aanvi can do"):
            self.assertIn(marker, INDEX_HTML, marker)

    def test_docs_match_the_registry(self):
        doc = (ROOT / "docs" / "WHAT-AANVI-CAN-DO.md").read_text(
            encoding="utf-8")
        for module in caps.MODULES:
            self.assertIn(f"## {module['name']}", doc)
            self.assertIn(module["summary"], doc)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("WHAT-AANVI-CAN-DO.md", readme)
        self.assertIn("what can you do?", readme.lower())


if __name__ == "__main__":
    unittest.main()
