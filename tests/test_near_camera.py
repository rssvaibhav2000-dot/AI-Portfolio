"""NEAR floating partner camera: WebRTC signalling, consent by tap."""

import unittest

from aanvi.features import Near
from server import handle_api
from ui import INDEX_HTML


class CamSignalTests(unittest.TestCase):
    def test_partner_receives_setup_notes_sender_does_not(self):
        near = Near()
        near.cam_signal("peer-a", "ready", now=1000)
        near.cam_signal("peer-a", "offer",
                        {"type": "offer", "sdp": "v=0"}, now=1001)
        got = near.cam_poll("peer-b", since=0, now=1002)
        self.assertEqual([s["kind"] for s in got["signals"]],
                         ["ready", "offer"])
        self.assertEqual(got["signals"][1]["payload"]["sdp"], "v=0")
        mine = near.cam_poll("peer-a", since=0, now=1002)
        self.assertEqual(mine["signals"], [])
        later = near.cam_poll("peer-b", since=got["seq"], now=1003)
        self.assertEqual(later["signals"], [])

    def test_answer_ice_and_bye_flow(self):
        near = Near()
        near.cam_signal("peer-b", "answer",
                        {"type": "answer", "sdp": "v=0"}, now=1000)
        near.cam_signal("peer-b", "ice",
                        {"candidate": "candidate:1"}, now=1001)
        near.cam_signal("peer-b", "bye", now=1002)
        kinds = [s["kind"] for s in
                 near.cam_poll("peer-a", now=1003)["signals"]]
        self.assertEqual(kinds, ["answer", "ice", "bye"])

    def test_old_signals_are_pruned(self):
        near = Near()
        near.cam_signal("peer-a", "ready", now=1000)
        got = near.cam_poll("peer-b", since=0, now=1000 + 181)
        self.assertEqual(got["signals"], [])

    def test_bad_signals_refused(self):
        near = Near()
        with self.assertRaises(ValueError):
            near.cam_signal("", "ready")
        with self.assertRaises(ValueError):
            near.cam_signal("peer-a", "record")
        with self.assertRaises(ValueError):
            near.cam_signal("peer-a", "offer", {"sdp": "x" * 31000})

    def test_server_actions(self):
        from aanvi.agent import Aanvi
        agent = Aanvi()
        sent = handle_api(agent, "/api/near",
                          {"action": "cam_signal", "peer": "peer-a",
                           "kind": "ready"})
        self.assertIn("seq", sent)
        got = handle_api(agent, "/api/near",
                         {"action": "cam_poll", "peer": "peer-b",
                          "since": 0})
        self.assertEqual(got["signals"][0]["kind"], "ready")

    def test_signals_never_enter_shared_state(self):
        near = Near()
        near.cam_signal("peer-a", "offer", {"sdp": "secret"}, now=1000)
        self.assertNotIn("secret", str(near.state()))

    def test_floating_camera_ui_markers(self):
        for marker in ("camFloat", "camPartner", "camSelf",
                       "See each other", "getUserMedia",
                       "RTCPeerConnection", "cam_signal", "cam_poll",
                       "Waiting for your partner"):
            self.assertIn(marker, INDEX_HTML, marker)
        # Camera only from a tap: no auto start on load.
        self.assertNotIn("camStart();", INDEX_HTML)


if __name__ == "__main__":
    unittest.main()
