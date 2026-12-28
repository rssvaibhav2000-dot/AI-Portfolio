"""NEAR / WORLDLENS / BUYWISE / OVERLAY as honest local features in AANVI.

Small, real, local implementations. None of them sends, pays, locates
or records anything; NEAR sharing is consent-gated by design.
"""

import math
import re

from .watch import WatchRoom, parse_watch_link


class Near:
    """Shared-life space for two people: consent-gated, no surveillance."""

    def __init__(self):
        self.items = []
        self.consent = {}
        self.dates = []          # planned long-distance dates
        self.movies = []         # watch-together queue with votes
        self.games = []          # games they created themselves
        self.prompt_answers = [] # daily prompt answers
        self.watch = WatchRoom() # shared watch-together room
        self.cam_signals = []    # ephemeral WebRTC signalling only
        self._cam_seq = 0
        self._next_id = 1

    def set_consent(self, person, ok):
        if not isinstance(person, str) or not person.strip():
            raise ValueError("person must be a non-empty string")
        self.consent[person] = bool(ok)

    def share(self, person, kind, text):
        if not isinstance(person, str) or not person.strip():
            raise ValueError("person must be a non-empty string")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if not self.consent.get(person):
            return {"shared": False, "reason": "consent_required"}
        item = {"id": self._next_id, "person": person,
                "kind": str(kind), "text": text}
        self._next_id += 1
        self.items.append(item)
        return {"shared": True, "item": dict(item)}

    def timeline(self):
        return [dict(item) for item in self.items]

    # -- long-distance together -------------------------------------
    def _require_consent(self, person):
        if not self.consent.get(person):
            return {"shared": False, "reason": "consent_required"}
        return None

    def plan_date(self, person, title, when, idea="",
                  city_a="", city_b="", offset_hours=0):
        refused = self._require_consent(person)
        if refused:
            return refused
        if not str(title).strip() or not str(when).strip():
            raise ValueError("a date needs a title and a time")
        import datetime as _dt
        start = _dt.datetime.fromisoformat(str(when))
        other = start + _dt.timedelta(hours=float(offset_hours or 0))
        entry = {"id": self._next_id, "person": person,
                 "title": str(title).strip(),
                 "when": start.isoformat(timespec="minutes"),
                 "idea": str(idea or ""), "city_a": str(city_a or ""),
                 "city_b": str(city_b or ""),
                 "when_other": other.isoformat(timespec="minutes")}
        self._next_id += 1
        self.dates.append(entry)
        self.share(person, "date",
                   f"{entry['title']} · {entry['when'].replace('T',' ')}")
        return {"shared": True, "date": dict(entry)}

    def upcoming_dates(self, now=None):
        import datetime as _dt
        now = now or _dt.datetime.now()
        out = []
        for entry in sorted(self.dates, key=lambda d: d["when"]):
            start = _dt.datetime.fromisoformat(entry["when"])
            out.append({**entry,
                        "in_hours": round(
                            (start - now).total_seconds() / 3600, 1)})
        return out

    def add_movie(self, person, title, link=""):
        refused = self._require_consent(person)
        if refused:
            return refused
        if not str(title).strip():
            raise ValueError("a film needs a title")
        if link and not str(link).lower().startswith(
                ("http://", "https://")):
            raise ValueError("watch link must start with http(s)://")
        entry = {"id": self._next_id, "person": person,
                 "title": str(title).strip(), "link": str(link or ""),
                 "votes": 0, "watched": False}
        self._next_id += 1
        self.movies.append(entry)
        return {"shared": True, "movie": dict(entry)}

    def vote_movie(self, movie_id):
        for entry in self.movies:
            if entry["id"] == movie_id:
                entry["votes"] += 1
                return dict(entry)
        raise ValueError(f"no film with id {movie_id}")

    def pick_movie(self, seed=0):
        queue = [m for m in self.movies if not m["watched"]]
        if not queue:
            return None
        top = max(m["votes"] for m in queue)
        finalists = [m for m in queue if m["votes"] == top]
        return dict(finalists[int(seed) % len(finalists)])

    def mark_watched(self, movie_id):
        for entry in self.movies:
            if entry["id"] == movie_id:
                entry["watched"] = True
                return dict(entry)
        raise ValueError(f"no film with id {movie_id}")

    def answer_prompt(self, person, answer, on=None):
        refused = self._require_consent(person)
        if refused:
            return refused
        if not str(answer).strip():
            raise ValueError("an answer is needed")
        import datetime as _dt
        day = (on or _dt.date.today()).isoformat()
        entry = {"id": self._next_id, "person": person, "date": day,
                 "prompt": daily_prompt(_dt.date.fromisoformat(day)),
                 "answer": str(answer).strip()}
        self._next_id += 1
        self.prompt_answers.append(entry)
        return {"shared": True, "entry": dict(entry)}

    def create_game(self, person, name, questions):
        """Their own quiz: [{question, answer}, ...], played together."""
        refused = self._require_consent(person)
        if refused:
            return refused
        clean = [{"question": str(q.get("question", "")).strip(),
                  "answer": str(q.get("answer", "")).strip()}
                 for q in (questions or []) if isinstance(q, dict)]
        clean = [q for q in clean if q["question"] and q["answer"]]
        if not str(name).strip() or not clean:
            raise ValueError(
                "a game needs a name and at least one question+answer")
        entry = {"id": self._next_id, "person": person,
                 "name": str(name).strip(), "questions": clean,
                 "plays": 0, "best_score": None}
        self._next_id += 1
        self.games.append(entry)
        return {"shared": True, "game": dict(entry)}

    def score_game(self, game_id, score):
        for entry in self.games:
            if entry["id"] == game_id:
                entry["plays"] += 1
                score = int(score)
                if entry["best_score"] is None or \
                        score > entry["best_score"]:
                    entry["best_score"] = score
                return dict(entry)
        raise ValueError(f"no game with id {game_id}")

    # -- watch together: YouTube inside, OTT by room clock --------
    def start_watch(self, person, title, link):
        refused = self._require_consent(person)
        if refused:
            return refused
        room = self.watch.start(person, title, link)
        return {"shared": True, "watch": room}

    def control_watch(self, person, action, position=None):
        refused = self._require_consent(person)
        if refused:
            return refused
        return {"shared": True,
                "watch": self.watch.control(person, action, position)}

    def watch_state(self):
        return self.watch.public()

    # -- floating partner camera while watching ----------------------
    # Video itself is peer to peer (WebRTC) and never touches this
    # server. Only the tiny setup messages pass through here, and
    # only after each side taps the camera on themselves.
    _CAM_KINDS = {"ready", "offer", "answer", "ice", "bye"}

    def _prune_cam(self, now):
        self.cam_signals = [s for s in self.cam_signals
                            if now - s["at"] < 180][-200:]

    def cam_signal(self, peer, kind, payload=None, now=None):
        import json as _json
        import time as _time
        peer = str(peer or "").strip()
        kind = str(kind or "").strip().lower()
        if not peer or len(peer) > 80:
            raise ValueError("camera needs a peer id")
        if kind not in self._CAM_KINDS:
            raise ValueError("unknown camera signal %r" % kind)
        if payload is not None and len(_json.dumps(payload)) > 30000:
            raise ValueError("camera signal too large")
        now = _time.time() if now is None else float(now)
        self._prune_cam(now)
        self._cam_seq += 1
        entry = {"seq": self._cam_seq, "from": peer, "kind": kind,
                 "payload": payload, "at": now}
        self.cam_signals.append(entry)
        return {"seq": self._cam_seq}

    def cam_poll(self, peer, since=0, now=None):
        import time as _time
        peer = str(peer or "").strip()
        now = _time.time() if now is None else float(now)
        self._prune_cam(now)
        fresh = [dict(s) for s in self.cam_signals
                 if s["seq"] > int(since or 0) and s["from"] != peer]
        return {"signals": fresh, "seq": self._cam_seq}

    def state(self):
        return {"consent": dict(self.consent),
                "watch": self.watch.public(),
                "items": self.timeline(),
                "dates": self.upcoming_dates(),
                "movies": [dict(m) for m in self.movies],
                "games": [dict(g) for g in self.games],
                "prompt_answers": [dict(a)
                                   for a in self.prompt_answers],
                "prompt_today": daily_prompt()}

    def delete(self, item_id):
        for item in self.items:
            if item.get("id") == item_id:
                self.items.remove(item)
                return {"deleted": item["text"]}
        raise ValueError(f"no shared item with id {item_id}")


GLOSSARY = {
    "ausgang": "exit",
    "bahnhof": "station",
    "rechnung": "bill",
    "danke": "thank you",
    "panik": "panic",
    "dhanyavadalu": "thank you (Telugu roman)",
    "shukriya": "thank you (Hindi roman)",
}


def worldlens(text, extra=None):
    """Glossary lookup; your own words (extra) win over the built-ins.

    Unknown words are skipped, never guessed.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    glossary = {**GLOSSARY,
                **{str(k).lower(): str(v) for k, v in (extra or {}).items()}}
    found = {}
    for raw in text.lower().split():
        word = raw.strip(".,!?;:\"'()[]")
        if word in glossary:
            found[word] = glossary[word]
    return found


def buywise(offers):
    """Rank offers by delivered total (price + shipping), best first.

    Each offer is a dict with numeric ``price`` and optional
    ``shipping`` and ``rating``. Ties on total break toward the higher
    rating. Inputs are not mutated; results carry a rounded ``total``.
    """
    ranked = []
    for index, offer in enumerate(offers):
        if not isinstance(offer, dict) or "price" not in offer:
            raise ValueError(f"offer {index} must be a dict with a price")
        price = offer["price"]
        shipping = offer.get("shipping", 0)
        for label, value in (("price", price), ("shipping", shipping)):
            if (isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value) or value < 0):
                raise ValueError(
                    f"offer {index} {label} must be a non-negative number")
        quantity = offer.get("quantity", 1)
        if (isinstance(quantity, bool)
                or not isinstance(quantity, (int, float))
                or not math.isfinite(quantity) or quantity <= 0):
            raise ValueError(f"offer {index} quantity must be positive")
        rating = offer.get("rating")
        if rating is not None and (isinstance(rating, bool)
                                   or not isinstance(rating, (int, float))
                                   or not math.isfinite(rating)):
            raise ValueError(f"offer {index} rating must be a number")
        total = round(price + shipping, 2)
        ranked.append({**offer, "total": total,
                       "unit_price": round(total / quantity, 2)})
    ranked.sort(key=lambda offer: (offer["unit_price"],
                                   -(offer.get("rating") or 0)))
    if ranked:
        worst = max(offer["unit_price"] for offer in ranked)
        for offer in ranked:
            offer["saves_vs_worst"] = round(worst - offer["unit_price"], 2)
    return ranked


def overlay_card(title, lines, width=42):
    """Render a fixed-width text card, e.g. for a glasses-style overlay."""
    if isinstance(width, bool) or not isinstance(width, int) or width < 8:
        raise ValueError("width must be an integer of at least 8")
    body = [str(title).upper(), ""] + [str(line) for line in lines]
    inner = width - 4
    return "\n".join(
        "│ " + re.sub(r"\s+", " ", line).ljust(inner)[:inner] + " │"
        for line in body
    )


# --- NEAR long-distance: dates, watch-together, games, daily prompt ---
# Curated local decks: no network, no account, works offline. Real
# sync between two phones still needs the same Aanvi server/profile
# or the data file -- NEAR never pretends otherwise.

DATE_IDEAS = {
    "cozy": ["Cook the same recipe on video call, eat together",
             "Blanket fort + childhood stories, hot chocolate both sides",
             "Read one chapter of the same book aloud, alternate pages"],
    "fun": ["Online quiz night: loser picks next week's film",
            "Draw each other in 5 minutes, no erasing, frame the worst",
            "Same playlist, dance break between songs, camera on"],
    "romantic": ["Sunset on one side, sunrise on the other, same call",
                 "Write letters, open them together on the call",
                 "Recreate your first date from your own kitchens"],
    "free": ["Walk your own streets on call, show each other everything",
             "Stargazing: same constellation app, same sky, different roofs",
             "Photo hunt: 10 things that remind you of them, 15 minutes"],
}

DAILY_PROMPTS = [
    "What small thing today made you think of me?",
    "If we had one free day together tomorrow, first thing?",
    "What is a song that sounds like us right now?",
    "Tell me one thing you are proud of this week.",
    "What do you want our next meeting to feel like?",
    "A place you want to show me in your city?",
    "What made you laugh today?",
    "One thing you wish I could taste from where you are?",
    "What is the kindest thing someone did for you lately?",
    "If distance disappeared for one hour, how would we spend it?",
    "What are you learning about yourself right now?",
    "Describe your perfect slow morning, together.",
    "What is a tiny ritual of ours you want to keep forever?",
    "Which photo of us do you look at most, and why?",
]

WOULD_YOU_RATHER = [
    ("Beach sunrise", "Mountain sunset"),
    ("Cook together", "Order the same food"),
    ("One long call weekly", "Little calls every day"),
    ("Travel somewhere new", "Return to a favourite place"),
    ("Watch a film", "Play a game"),
    ("Handwritten letters", "Voice notes"),
    ("City lights", "Quiet village"),
    ("Dance in the kitchen", "Sing in the car"),
]


def date_idea(mood="cozy", seed=0):
    ideas = DATE_IDEAS.get(str(mood).lower(), DATE_IDEAS["cozy"])
    return ideas[int(seed) % len(ideas)]


def daily_prompt(on=None):
    import datetime as _dt
    on = on or _dt.date.today()
    return DAILY_PROMPTS[on.toordinal() % len(DAILY_PROMPTS)]


def would_you_rather(seed=0):
    return list(WOULD_YOU_RATHER[int(seed) % len(WOULD_YOU_RATHER)])
