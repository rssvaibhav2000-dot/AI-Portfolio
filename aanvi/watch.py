"""NEAR watch-together: YouTube inside Aanvi, OTT in sync beside it.

Honest split, by what the platforms actually allow:

* YouTube links embed in the NEAR screen (youtube-nocookie iframe +
  the IFrame API), so both people watch the same player and Aanvi
  keeps play / pause / seek in step through the shared watch room.
* OTT services (Netflix, Prime Video, Disney+, Hotstar, ...) refuse
  embedding and control from other sites -- DRM + frame blocking.
  No workaround can legally put their player inside Aanvi or press
  play for you. The workaround that does work: Aanvi runs the room
  clock (shared countdown, play/pause/seek timestamps, "I'm at
  12:34" check-ins) while each person plays the title in their own
  OTT app/account. Nobody shares a password, ever.
"""

import re
import time
from urllib.parse import parse_qs, urlsplit

_YT_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com",
             "music.youtube.com", "youtube-nocookie.com",
             "www.youtube-nocookie.com"}
_YT_ID = re.compile(r"^[A-Za-z0-9_-]{6,20}$")

# host suffix -> (display name, note)
_OTT = {
    "netflix.com": "Netflix",
    "primevideo.com": "Prime Video",
    "amazon.com": "Prime Video", "amazon.in": "Prime Video",
    "amazon.de": "Prime Video", "amazon.co.uk": "Prime Video",
    "disneyplus.com": "Disney+",
    "hotstar.com": "Disney+ Hotstar",
    "hulu.com": "Hulu",
    "max.com": "Max", "hbomax.com": "Max",
    "tv.apple.com": "Apple TV+",
    "jiocinema.com": "JioCinema",
    "zee5.com": "ZEE5",
    "sonyliv.com": "SonyLIV",
    "paramountplus.com": "Paramount+",
    "peacocktv.com": "Peacock",
    "mubi.com": "MUBI",
    "crunchyroll.com": "Crunchyroll",
}


def _seconds(raw):
    """YouTube t= values: 90, 90s, 1m30s, 1h2m3s -> seconds."""
    if not raw:
        return 0
    raw = str(raw).strip().lower()
    if raw.isdigit():
        return int(raw)
    total = 0
    for amount, unit in re.findall(r"(\d+)([hms])", raw):
        total += int(amount) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total


def parse_watch_link(link):
    """Classify a watch link. Returns a plain dict, never guesses.

    YouTube -> embeddable, with a youtube-nocookie embed URL.
    Known OTT -> not embeddable (they block it), with the sync
    workaround spelled out. Anything else https -> open outside.
    """
    link = str(link or "").strip()
    if not link.lower().startswith(("http://", "https://")):
        raise ValueError("watch link must start with http(s)://")
    parts = urlsplit(link)
    host = (parts.hostname or "").lower()
    query = parse_qs(parts.query)
    video_id = None
    if host in ("youtu.be", "www.youtu.be"):
        video_id = parts.path.strip("/").split("/")[0]
    elif host in _YT_HOSTS:
        if parts.path == "/watch":
            video_id = (query.get("v") or [""])[0]
        else:
            match = re.match(r"^/(?:shorts|live|embed|v)/([^/]+)",
                             parts.path)
            if match:
                video_id = match[1]
    if video_id and _YT_ID.match(video_id):
        start = _seconds((query.get("t") or query.get("start")
                          or [""])[0])
        return {
            "provider": "YouTube", "embeddable": True,
            "video_id": video_id, "link": link,
            "start_seconds": start,
            "embed_url": ("https://www.youtube-nocookie.com/embed/"
                          + video_id
                          + "?enablejsapi=1&rel=0&playsinline=1"),
            "note": "Plays right here in NEAR, in sync for both "
                    "of you. Some videos disable embedding -- if "
                    "this one does, open it outside and use the "
                    "room clock below.",
        }
    for suffix, name in _OTT.items():
        if host == suffix or host.endswith("." + suffix):
            return {
                "provider": name, "embeddable": False,
                "video_id": None, "link": link, "start_seconds": 0,
                "embed_url": None,
                "note": (name + " does not allow its player inside "
                         "other apps, so Aanvi cannot play or "
                         "control it here. Workaround that works: "
                         "both open it in your own " + name +
                         " app, then use this room's countdown and "
                         "clock -- press play on zero, and Aanvi "
                         "keeps your place in step. Your own "
                         "accounts, always; never share a password."),
            }
    return {
        "provider": host or "link", "embeddable": False,
        "video_id": None, "link": link, "start_seconds": 0,
        "embed_url": None,
        "note": "This site may refuse to play inside Aanvi. Open it "
                "outside on both sides and use the room clock to "
                "stay in step.",
    }


class WatchRoom:
    """One shared watch session: a room clock both sides follow.

    State is a small dict so it persists with NEAR and travels in
    the sync file. ``seq`` rises on every control change so the
    other phone knows to follow; position is computed from the
    server clock, so two phones agree without trusting each other.
    """

    def __init__(self, state=None):
        self.state = state if isinstance(state, dict) else None

    def start(self, person, title, link, now=None):
        info = parse_watch_link(link)
        now = time.time() if now is None else float(now)
        self.state = {
            "title": str(title or "").strip() or info["provider"],
            "person": str(person), **info,
            "status": "ready",  # ready -> playing <-> paused, ended
            "position_seconds": float(info["start_seconds"]),
            "updated_at": now, "seq": 1, "updated_by": str(person),
            "countdown_ends_at": None, "checkins": [],
        }
        return self.public(now)

    def _require(self):
        if not self.state:
            raise ValueError("no watch session yet -- add a link first")

    def position(self, now=None):
        self._require()
        now = time.time() if now is None else float(now)
        pos = float(self.state["position_seconds"])
        if self.state["status"] == "playing":
            pos += max(0.0, now - float(self.state["updated_at"]))
        return round(pos, 1)

    def control(self, person, action, position=None, now=None):
        """play / pause / seek / countdown / checkin / end."""
        self._require()
        now = time.time() if now is None else float(now)
        action = str(action or "").strip().lower()
        if action == "countdown":
            # Both press play (OTT) or Aanvi presses it (YouTube)
            # when this hits zero -- same moment on both phones.
            self.state["countdown_ends_at"] = now + 5
            self.state["status"] = "ready"
            self.state["position_seconds"] = float(
                position if position is not None
                else self.state["start_seconds"])
        elif action == "play":
            if position is not None:
                self.state["position_seconds"] = max(0.0, float(position))
            else:
                self.state["position_seconds"] = self.position(now)
            self.state["status"] = "playing"
            self.state["countdown_ends_at"] = None
        elif action == "pause":
            self.state["position_seconds"] = (
                max(0.0, float(position)) if position is not None
                else self.position(now))
            self.state["status"] = "paused"
            self.state["countdown_ends_at"] = None
        elif action == "seek":
            if position is None:
                raise ValueError("seek needs a position in seconds")
            self.state["position_seconds"] = max(0.0, float(position))
            if self.state["status"] == "ready":
                self.state["status"] = "paused"
        elif action == "checkin":
            # OTT drift check: "I'm at 12:34" from either side.
            if position is None:
                raise ValueError("check-in needs your timestamp")
            self.state.setdefault("checkins", []).append({
                "person": str(person),
                "position_seconds": max(0.0, float(position)),
                "room_seconds": self.position(now), "at": now})
            self.state["checkins"] = self.state["checkins"][-10:]
        elif action == "end":
            self.state["position_seconds"] = self.position(now)
            self.state["status"] = "ended"
            self.state["countdown_ends_at"] = None
        else:
            raise ValueError("unknown watch action %r" % action)
        self.state["updated_at"] = now
        self.state["updated_by"] = str(person)
        self.state["seq"] = int(self.state.get("seq", 0)) + 1
        return self.public(now)

    def public(self, now=None):
        if not self.state:
            return None
        now = time.time() if now is None else float(now)
        out = dict(self.state)
        out["room_position_seconds"] = self.position(now)
        out["server_now"] = now
        ends = self.state.get("countdown_ends_at")
        out["countdown_seconds_left"] = (
            round(max(0.0, ends - now), 1) if ends else None)
        return out
