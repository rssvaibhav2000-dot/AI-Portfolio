"""Short interface copy with no dash punctuation, phone and web ready."""

import re
import unittest

import brains
import connectors
from aanvi.capabilities import MODULES
from ui import INDEX_HTML


class ShortCopyTest(unittest.TestCase):
    def test_no_em_or_en_dash_in_interface_copy(self):
        self.assertNotIn("—", INDEX_HTML)
        self.assertNotIn("–", INDEX_HTML)
        for module in MODULES:
            copy = [module["summary"], *module["can"], *module["limits"]]
            for text in copy:
                self.assertNotIn("—", text, module["id"])
                self.assertNotIn("–", text, module["id"])
        for app in connectors.CATALOG:
            for key in ("what", "free", "limit"):
                self.assertNotIn("—", app[key], app["id"])
                self.assertNotIn("–", app[key], app["id"])
        for provider in brains.PROVIDERS.values():
            self.assertNotIn("—", provider["cost"])
            self.assertNotIn("–", provider["cost"])

    def test_no_hyphenated_display_words(self):
        for word in (
                "Read-only", "read-only", "one-tap", "finish-early",
                "full-screen", "always-on", "long-distance",
                "screen-switching", "brain-enhanced", "your-username"):
            self.assertNotIn(word, INDEX_HTML, word)

    def test_feature_descriptions_are_short(self):
        blurbs = re.findall(r'blurb:"([^"]*)"', INDEX_HTML)
        self.assertEqual(len(blurbs), 14)
        for blurb in blurbs:
            self.assertLessEqual(len(blurb), 45, blurb)
        for module in MODULES:
            self.assertLessEqual(len(module["summary"]), 60, module["id"])
            for text in module["can"]:
                self.assertLessEqual(len(text), 45, text)
            for text in module["limits"]:
                self.assertLessEqual(len(text), 55, text)
        self.assertIn(
            "Before we start, make this space yours. It stays private.",
            INDEX_HTML)

    def test_static_notes_are_short(self):
        notes = re.findall(
            r'<(?:p|span)[^>]*class="[^"]*(?:muted|lede|scene-line)'
            r'[^"]*"[^>]*>(.*?)</(?:p|span)>', INDEX_HTML, re.S)
        for note in notes:
            if "${" in note:
                continue
            text = re.sub(r"<[^>]+>", " ", note)
            text = re.sub(r"\s+", " ", text).strip()
            self.assertLessEqual(len(text), 90, text)

    def test_purpose_built_for_phone_and_web(self):
        for marker in (
                "viewport-fit=cover",
                "width:min(1280px,100%)",
                "grid-template-columns:repeat(2,minmax(0,1fr))",
                "minmax(min(300px,100%),1fr)",
                "height:100dvh",
                "env(safe-area-inset-top)",
                "@media(max-width:820px)",
                "@media(max-width:420px)",
                ".module-talk .row{display:grid",
                "overflow-x:hidden",
                "table{display:block;max-width:100%;overflow-x:auto"):
            self.assertIn(marker, INDEX_HTML, marker)


if __name__ == "__main__":
    unittest.main()
