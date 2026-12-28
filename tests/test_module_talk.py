"""Talking feature on every one of the 14 modules.

Each panel carries the same talk strip (Talk button, typed fallback,
spoken reply) and an example phrase. The example is not decoration:
it must really route to that module through Aanvi, so what the
screen promises is what talking there does.
"""

import re
import unittest

from aanvi.agent import Aanvi
from aanvi.capabilities import MODULES as CAP_MODULES
from ui import INDEX_HTML

MODULE_IDS = [m["id"] for m in CAP_MODULES]


def talk_hints():
    block = re.search(r"const TALK_HINTS = \{(.*?)\};", INDEX_HTML, re.S)
    assert block, "TALK_HINTS missing from UI"
    return dict(re.findall(r'(\w+):"([^"]+)"', block.group(1)))


class ModuleTalkTests(unittest.TestCase):
    def test_fourteen_modules(self):
        self.assertEqual(len(MODULE_IDS), 14)

    def test_every_module_has_a_talk_strip(self):
        # One strip is built per module in the panel loop, keyed by id.
        for marker in ('data-talk-module="${m.id}"',
                       'data-talk="${m.id}"',
                       'data-talk-input="${m.id}"',
                       'data-talk-ask="${m.id}"',
                       'id="talk-out-${m.id}"',
                       "🎙 Talk in ${m.name}",
                       "module-talk"):
            self.assertIn(marker, INDEX_HTML)
        # A hint exists for every module, no extras, none missing.
        self.assertEqual(sorted(talk_hints()), sorted(MODULE_IDS))

    def test_talk_is_tap_to_talk_with_typed_fallback(self):
        for marker in ("function moduleTalk(id, btn)",
                       "async function moduleTalkRun(id, text)",
                       "function speakModule(text, voice)",
                       "Listening only starts when you tap",
                       "microphone permission",
                       'api("/api/aanvi", {text:said})'):
            self.assertIn(marker, INDEX_HTML)

    def test_each_hint_really_routes_to_its_module(self):
        agent = Aanvi()
        # NEAR consent first so its hint is not blocked by the rail.
        agent.command("allow sharing with Partner")
        for module_id, hint in talk_hints().items():
            with self.subTest(module=module_id, hint=hint):
                result = agent.command(hint)
                self.assertNotIn("error", result, f"{hint}: {result}")
                if module_id == "aanvi":
                    # "what can you do?" answers with the capability map.
                    self.assertIn("capabilities", result)
                else:
                    self.assertEqual(result.get("module"), module_id,
                                     f"{hint!r} routed to "
                                     f"{result.get('module')}")


if __name__ == "__main__":
    unittest.main()
