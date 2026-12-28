"""Siri and Google Assistant: shortcuts, deep links, honest limits."""

import json
import pathlib
import unittest

from aanvi import capabilities as caps
from ui import INDEX_HTML, MANIFEST_JSON

ROOT = pathlib.Path(__file__).resolve().parent.parent


class DeepLinkTest(unittest.TestCase):
    def test_boot_handles_every_voice_link(self):
        for marker in ('bootParams.has("talk")',
                       'bootParams.has("brief")',
                       'bootParams.get("open")',
                       'bootParams.get("ask")',
                       'bootParams.get("say")',
                       'bootParams.has("speak")',
                       '$("#aSpeak").checked = true'):
            self.assertIn(marker, INDEX_HTML, marker)

    def test_profile_card_builds_links_for_this_address(self):
        for marker in ("Siri and Google", "vaTalk", "vaAsk",
                       "vaBrief", "/?talk=1", "/?speak=1&ask=",
                       "/?brief=1", "Add the Talk link in Shortcuts",
                       "say open Aanvi", "Dictate Text"):
            self.assertIn(marker, INDEX_HTML, marker)

    def test_manifest_shortcuts_include_ask(self):
        manifest = json.loads(MANIFEST_JSON)
        urls = {s["name"]: s["url"] for s in manifest["shortcuts"]}
        self.assertEqual(urls["Talk to Aanvi"], "/?talk=1")
        self.assertEqual(urls["Daily brief"], "/?brief=1")
        self.assertTrue(urls["Ask Aanvi"].startswith("/?speak=1&ask="))


class DocsAndCapabilityTest(unittest.TestCase):
    def test_guide_has_recipes_and_honest_limits(self):
        doc = (ROOT / "docs" / "SIRI-AND-GOOGLE-ASSISTANT.md").read_text(
            encoding="utf-8")
        for marker in ("Hey Siri, Talk to Aanvi", "Ask Aanvi",
                       "Dictate Text", "URL Encode",
                       "Hey Google, open Aanvi", "?talk=1",
                       "?speak=1&ask=", "?open=study",
                       "13 June 2023", "native"):
            self.assertIn(marker, doc, marker)

    def test_aanvi_knows_the_route_and_its_limit(self):
        found = caps.answer("aanvi")
        reply = found["reply"]
        self.assertIn("Siri shortcut and Google open command", reply)
        self.assertIn("not full chat", reply)

    def test_readme_links_the_guide(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("SIRI-AND-GOOGLE-ASSISTANT.md", readme)


if __name__ == "__main__":
    unittest.main()
