"""NEAR watch together: YouTube embed, OTT room-clock workaround."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from aanvi.agent import Aanvi
from aanvi.features import Near
from aanvi.watch import WatchRoom, parse_watch_link
import server
import ui


class ParseLinkTests(unittest.TestCase):
    def test_youtube_forms_embed_nocookie(self):
        for link in (
                "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
                "https://youtu.be/aqz-KE-bpKQ?t=1m30s",
                "https://www.youtube.com/shorts/aqz-KE-bpKQ",
                "https://m.youtube.com/watch?v=aqz-KE-bpKQ&list=x"):
            info = parse_watch_link(link)
            self.assertTrue(info["embeddable"], link)
            self.assertEqual(info["video_id"], "aqz-KE-bpKQ")
            self.assertIn("youtube-nocookie.com/embed/aqz-KE-bpKQ",
                          info["embed_url"])
        self.assertEqual(parse_watch_link(
            "https://youtu.be/aqz-KE-bpKQ?t=1m30s")["start_seconds"], 90)

    def test_ott_not_embeddable_honest_workaround(self):
        for link, name in (
                ("https://www.netflix.com/watch/123", "Netflix"),
                ("https://www.primevideo.com/detail/x", "Prime Video"),
                ("https://www.hotstar.com/in/movies/x", "Disney+ Hotstar"),
                ("https://www.disneyplus.com/video/x", "Disney+")):
            info = parse_watch_link(link)
            self.assertFalse(info["embeddable"], link)
            self.assertEqual(info["provider"], name)
            self.assertIsNone(info["embed_url"])
            self.assertIn("countdown", info["note"])
            self.assertIn("never share a password", info["note"])

    def test_bad_link_refused(self):
        with self.assertRaises(ValueError):
            parse_watch_link("netflix.com/watch/1")
        # A YouTube lookalike host must not become an embed.
        info = parse_watch_link(
            "https://youtube.com.evil.example/watch?v=aqz-KE-bpKQ")
        self.assertFalse(info["embeddable"])


class RoomClockTests(unittest.TestCase):
    def test_play_pause_seek_countdown_checkin(self):
        room = WatchRoom()
        room.start("Partner", "Film",
                   "https://www.netflix.com/watch/1", now=1000)
        out = room.control("Partner", "countdown", now=1000)
        self.assertEqual(out["countdown_seconds_left"], 5)
        out = room.control("Partner", "play", position=0, now=1005)
        self.assertEqual(out["status"], "playing")
        # 65 seconds later both phones read the same room position.
        self.assertEqual(room.public(now=1070)["room_position_seconds"],
                         65)
        out = room.control("Me", "pause", now=1070)
        self.assertEqual(out["room_position_seconds"], 65)
        self.assertEqual(room.public(now=2000)["room_position_seconds"],
                         65)
        out = room.control("Me", "seek", position=754, now=2000)
        self.assertEqual(out["room_position_seconds"], 754)
        out = room.control("Partner", "checkin", position=750, now=2000)
        self.assertEqual(out["checkins"][-1]["room_seconds"], 754)
        seqs = out["seq"]
        out = room.control("Partner", "end", now=2001)
        self.assertEqual(out["status"], "ended")
        self.assertGreater(out["seq"], seqs)


class NearWatchTests(unittest.TestCase):
    def test_consent_gated_and_state_carries_room(self):
        near = Near()
        refused = near.start_watch(
            "Partner", "x", "https://youtu.be/aqz-KE-bpKQ")
        self.assertFalse(refused["shared"])
        near.set_consent("Partner", True)
        result = near.start_watch(
            "Partner", "Our song", "https://youtu.be/aqz-KE-bpKQ")
        self.assertTrue(result["watch"]["embeddable"])
        self.assertEqual(near.state()["watch"]["provider"], "YouTube")
        near.control_watch("Partner", "play", 0)
        self.assertEqual(near.watch_state()["status"], "playing")

    def test_server_actions_and_voice_route(self):
        agent = Aanvi()
        agent.near.set_consent("Partner", True)
        result = server.handle_api(agent, "/api/near", {
            "action": "watch_start", "person": "Partner",
            "title": "Film",
            "link": "https://www.netflix.com/watch/1"})
        self.assertFalse(result["watch"]["embeddable"])
        result = server.handle_api(agent, "/api/near", {
            "action": "watch_control", "person": "Partner",
            "control": "countdown"})
        self.assertIsNotNone(result["watch"]["countdown_seconds_left"])
        state = server.handle_api(agent, "/api/near",
                                  {"action": "watch_state"})
        self.assertEqual(state["watch"]["provider"], "Netflix")
        self.assertNotIn("history_entry", state)  # polling is silent
        reply = agent.command(
            "watch together https://youtu.be/aqz-KE-bpKQ")
        self.assertEqual(reply["module"], "near")
        self.assertIn("YouTube", reply["reply"])
        reply = agent.command("pause the film")
        self.assertIn("pause", reply["reply"])

    def test_room_persists_and_syncs_paused(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "a.db")
            agent = Aanvi(db)
            agent.near.set_consent("Partner", True)
            agent.near.start_watch("Partner", "x",
                                   "https://youtu.be/aqz-KE-bpKQ")
            agent.near.control_watch("Partner", "play", 42)
            agent.save()
            again = Aanvi(db)
            self.assertEqual(again.near.watch_state()["provider"],
                             "YouTube")
            import integrations
            bundle = integrations.export_bundle(agent)
            other = Aanvi()
            integrations.import_bundle(other, bundle)
            room = other.near.watch_state()
            self.assertEqual(room["provider"], "YouTube")
            self.assertEqual(room["status"], "paused")  # never lies

    def test_ui_has_player_and_ott_workaround(self):
        html = ui.INDEX_HTML
        for marker in ("Watch together now", "wCountdown", "wCheck",
                       "youtube.com/iframe_api", "room.embed_url",
                       "block playing inside other apps",
                       "watch_state", "room clock"):
            self.assertIn(marker, html)


if __name__ == "__main__":
    unittest.main()
