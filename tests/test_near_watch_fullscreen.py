"""NEAR watch fullscreen: only the screen, play syncs both sides."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import ui


class FullscreenUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = ui.INDEX_HTML

    def test_fullscreen_stage_blanks_everything_else(self):
        for marker in (
                'id="wStage"', 'id="wFullscreen"', 'id="wExitFs"',
                "enterWatchFullscreen", "requestFullscreen",
                ".watch-stage.cinema", ".watch-stage:fullscreen",
                "position:fixed;inset:0", "body.cinema-open",
                "show-controls"):
            self.assertIn(marker, self.html)
        # Controls fade away so only the screen stays visible.
        self.assertIn("opacity:0;pointer-events:none", self.html)
        self.assertIn("2600", self.html)

    def test_ott_fullscreen_shows_only_clock_and_controls(self):
        for marker in ('id="wCinemaInfo"', "Play on zero",
                       "Open your own app. Press play on zero"):
            self.assertIn(marker, self.html)

    def test_play_on_one_screen_plays_on_both(self):
        # Player play/pause changes the shared room.
        self.assertIn('watchControl("play", ytPlayer.getCurrentTime())',
                      self.html)
        self.assertIn('watchControl("pause", ytPlayer.getCurrentTime())',
                      self.html)
        # The other screen polls the room and follows a new seq.
        self.assertIn("r.watch.seq !== watchSeq", self.html)
        self.assertIn("renderWatch(r.watch)", self.html)
        # A screen that fell behind is brought back in step.
        self.assertIn('r.watch.status === "playing" && state === 2',
                      self.html)
        self.assertIn('r.watch.status === "paused" && state === 1',
                      self.html)
        self.assertIn("drift > 4", self.html)
        # Fullscreen overlay uses the same shared controls.
        for marker in ('id="wFsPlay"', 'id="wFsPause"',
                       'id="wFsCountdown"', "Play both", "Pause both"):
            self.assertIn(marker, self.html)


if __name__ == "__main__":
    unittest.main()
