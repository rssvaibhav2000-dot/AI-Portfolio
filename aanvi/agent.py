"""AANVI: local-first personal agent core.

Rule-based router over GLANCE memory, tasks, lists, an approval ledger
and negotiation flags. No LLM is bundled; language detection is a small
keyword heuristic for English/Telugu/Hindi/Nepali/German roman text.
Consequential actions are only recorded in the ledger with an
``approval_required`` status until the user approves or rejects them
here -- this code never sends, pays or deletes anything itself.

Usability layer: tasks have due dates, priority and a done state;
lists can be checked off; approvals can be decided; ``remind me to X
tomorrow`` works; everything (tasks, lists, ledger, NEAR, your own
glossary words) persists next to the memory database, so closing the
app no longer wipes your day.
"""

import datetime
import json
import math
import os
import re

from glance.store import MemoryStore

from .features import Near, worldlens
from . import persona as persona_mod

LANG = {
    "telugu": ["meeru", "ela", "unnaru", "dhanyavadalu"],
    "hindi": ["kaisa", "hai", "shukriya", "mera"],
    "german": ["und", "die", "rechnung", "bahnhof"],
    "nepali": ["tapai", "kasto", "dhanyabad"],
}

_NEGOTIATION_PATTERNS = {
    "pressure": r"today only|last chance|expires",
    "vague_terms": r"trust me|standard terms|later",
    "number_change": r"actually|revised|new price",
}

_HELP = ("Noted. Try: remember …, recall …, add task … tomorrow, "
         "remind me to … tomorrow, done 1, add … to Groceries, "
         "request pay rent 500, approve 1, translate …, today, "
         "search ….")

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
             "friday": 4, "saturday": 5, "sunday": 6}
_PRIORITY_WORDS = {"urgent": "high", "important": "high", "!high": "high",
                   "!low": "low"}


def _today():
    return datetime.date.today()


def parse_due(text, today=None):
    """Pull a due date out of free text; return (clean_text, iso|None).

    Understands today / tomorrow / day after tomorrow / weekday names /
    YYYY-MM-DD / DD.MM.YYYY. Only a trailing or clearly marked phrase is
    removed, so 'call mum tomorrow' keeps its meaning and loses the date.
    """
    today = today or _today()
    low = text.lower()
    patterns = [
        (r"\bday after tomorrow\b", today + datetime.timedelta(days=2)),
        (r"\btomorrow\b", today + datetime.timedelta(days=1)),
        (r"\btoday\b", today),
    ]
    for pattern, due in patterns:
        match = re.search(pattern, low)
        if match:
            clean = (text[:match.start()] + text[match.end():])
            return _tidy(clean), due.isoformat()
    match = re.search(r"\b(?:on\s+)?(\d{4})-(\d{2})-(\d{2})\b", low)
    if match:
        try:
            due = datetime.date(int(match[1]), int(match[2]), int(match[3]))
        except ValueError:
            return text.strip(), None
        return _tidy(text[:match.start()] + text[match.end():]), due.isoformat()
    match = re.search(r"\b(?:on\s+)?(\d{1,2})\.(\d{1,2})\.(\d{4})\b", low)
    if match:
        try:
            due = datetime.date(int(match[3]), int(match[2]), int(match[1]))
        except ValueError:
            return text.strip(), None
        return _tidy(text[:match.start()] + text[match.end():]), due.isoformat()
    for name, weekday in _WEEKDAYS.items():
        match = re.search(r"\b(?:on\s+)?" + name + r"\b", low)
        if match:
            delta = (weekday - today.weekday()) % 7 or 7
            due = today + datetime.timedelta(days=delta)
            return _tidy(text[:match.start()] + text[match.end():]), due.isoformat()
    return text.strip(), None


def _tidy(text):
    return re.sub(r"\s+", " ", text).strip(" ,;-")


def _parse_priority(text):
    low = text.lower()
    for word, priority in _PRIORITY_WORDS.items():
        match = re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", low)
        if match:
            return _tidy(text[:match.start()] + text[match.end():]), priority
    return text.strip(), "normal"


class Aanvi:
    """Agent with GLANCE memory, tasks/lists and an approval ledger."""

    def __init__(self, db=":memory:", state_path=None):
        self.memory = MemoryStore(db)
        if state_path is None and db != ":memory:":
            state_path = str(db) + ".state.json"
        self.state_path = state_path
        self.tasks = []          # dicts: id, text, done, due, priority
        self.lists = {}          # name -> [{text, done}]
        self.ledger = []         # dicts: id, action, amount, status
        self.glossary = {}       # user's own WORLDLENS words
        self.near = Near()
        self.persona = persona_mod.default_profile()
        self._next_id = 1
        self._load()

    # -- persistence ---------------------------------------------------
    def _load(self):
        if not self.state_path or not os.path.exists(self.state_path):
            return
        try:
            with open(self.state_path, encoding="utf-8") as handle:
                state = json.load(handle)
        except (OSError, ValueError):
            return  # corrupt state must never brick the agent
        if not isinstance(state, dict):
            return
        self.tasks = [t for t in state.get("tasks", [])
                      if isinstance(t, dict) and t.get("text")]
        self.lists = {str(k): [i for i in v if isinstance(i, dict)]
                      for k, v in (state.get("lists") or {}).items()
                      if isinstance(v, list)}
        self.ledger = [e for e in state.get("ledger", [])
                       if isinstance(e, dict) and e.get("action")]
        self.glossary = {str(k): str(v) for k, v in
                         (state.get("glossary") or {}).items()}
        saved_persona = state.get("persona")
        if isinstance(saved_persona, dict):
            merged = persona_mod.default_profile()
            merged.update({k: v for k, v in saved_persona.items()
                           if k in merged})
            self.persona = merged
        near = state.get("near") or {}
        self.near.consent = {str(k): bool(v) for k, v in
                             (near.get("consent") or {}).items()}
        self.near.items = [i for i in near.get("items", [])
                           if isinstance(i, dict) and i.get("text")]
        ids = [t.get("id", 0) for t in self.tasks] + \
              [e.get("id", 0) for e in self.ledger] + \
              [i.get("id", 0) for i in self.near.items]
        self._next_id = max([i for i in ids if isinstance(i, int)],
                            default=0) + 1

    def save(self):
        """Persist tasks/lists/ledger/NEAR/glossary (no-op in memory)."""
        if not self.state_path:
            return
        state = {
            "tasks": self.tasks, "lists": self.lists,
            "ledger": self.ledger, "glossary": self.glossary,
            "near": {"consent": self.near.consent,
                     "items": self.near.items},
            "persona": self.persona,
        }
        tmp = self.state_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=1)
        os.replace(tmp, self.state_path)

    def _id(self):
        value, self._next_id = self._next_id, self._next_id + 1
        return value

    def close(self):
        self.memory.close()

    # -- helpers ---------------------------------------------------------
    def detect_language(self, text):
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        words = set(re.findall(r"[a-z]+", text.lower()))
        best = max(LANG, key=lambda lang: len(words & set(LANG[lang])))
        return best if words & set(LANG[best]) else "english"

    def negotiate_flags(self, text):
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        return [name for name, pattern in _NEGOTIATION_PATTERNS.items()
                if re.search(pattern, text, re.I)]

    # -- tasks -----------------------------------------------------------
    def add_task(self, text, due=None, priority="normal"):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("task text must be a non-empty string")
        if priority not in ("high", "normal", "low"):
            raise ValueError("priority must be high, normal or low")
        if due is not None:
            datetime.date.fromisoformat(due)  # raises on garbage
        task = {"id": self._id(), "text": text.strip(), "done": False,
                "due": due, "priority": priority,
                "created": _today().isoformat()}
        self.tasks.append(task)
        self.save()
        return dict(task)

    def _task(self, task_id):
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        raise ValueError(f"no task with id {task_id}")

    def set_task_done(self, task_id, done=True):
        task = self._task(task_id)
        task["done"] = bool(done)
        self.save()
        return dict(task)

    def delete_task(self, task_id):
        task = self._task(task_id)
        self.tasks.remove(task)
        self.save()
        return {"deleted": task["text"]}

    def open_tasks(self):
        order = {"high": 0, "normal": 1, "low": 2}
        return sorted((t for t in self.tasks if not t["done"]),
                      key=lambda t: (t["due"] or "9999-12-31",
                                     order.get(t["priority"], 1), t["id"]))

    # -- lists -------------------------------------------------------------
    def add_to_list(self, item, list_name):
        if not item.strip() or not list_name.strip():
            raise ValueError("usage: add <item> to <list>")
        items = self.lists.setdefault(list_name.strip(), [])
        if not any(i["text"].lower() == item.strip().lower()
                   for i in items):
            items.append({"text": item.strip(), "done": False})
        self.save()
        return self.lists_view()

    def lists_view(self):
        return {name: [dict(i) for i in items]
                for name, items in self.lists.items()}

    def set_list_item_done(self, list_name, item_text, done=True):
        for item in self.lists.get(list_name, []):
            if item["text"].lower() == str(item_text).lower():
                item["done"] = bool(done)
                self.save()
                return self.lists_view()
        raise ValueError(f"no item {item_text!r} in list {list_name!r}")

    def remove_list_item(self, list_name, item_text):
        items = self.lists.get(list_name, [])
        kept = [i for i in items
                if i["text"].lower() != str(item_text).lower()]
        if len(kept) == len(items):
            raise ValueError(f"no item {item_text!r} in list {list_name!r}")
        if kept:
            self.lists[list_name] = kept
        else:
            self.lists.pop(list_name, None)
        self.save()
        return self.lists_view()

    # -- approval ledger ---------------------------------------------------
    def request_action(self, action, amount=0, approved=False):
        """Record an action in the approval ledger; never executes it."""
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if (isinstance(amount, bool)
                or not isinstance(amount, (int, float))
                or not math.isfinite(amount) or amount < 0):
            raise ValueError("amount must be a non-negative number")
        entry = {
            "id": self._id(),
            "action": action.strip(),
            "amount": amount,
            "status": "approved" if approved or amount == 0
                      else "approval_required",
        }
        self.ledger.append(entry)
        self.save()
        return dict(entry)

    def decide_ledger(self, entry_id, approve):
        """Approve or reject a pending ledger entry (records only)."""
        for entry in self.ledger:
            if entry.get("id") == entry_id:
                if entry["status"] != "approval_required":
                    raise ValueError(
                        f"entry {entry_id} is already {entry['status']}")
                entry["status"] = "approved" if approve else "rejected"
                entry["decided"] = _today().isoformat()
                self.save()
                return dict(entry)
        raise ValueError(f"no ledger entry with id {entry_id}")

    # -- today / search ------------------------------------------------------
    def today(self, on=None):
        """One glance: overdue, due today, approvals waiting, pinned."""
        on = on or _today()
        iso = on.isoformat()
        open_tasks = self.open_tasks()
        return {
            "greeting": persona_mod.greeting(self.persona, {
                "overdue": [t for t in open_tasks
                            if t["due"] and t["due"] < iso],
                "due_today": [t for t in open_tasks if t["due"] == iso],
                "pinned_memories":
                    self.memory.list_memories(pinned_only=True)}),
            "persona": persona_mod.public_profile(self.persona),
            "date": iso,
            "overdue": [dict(t) for t in open_tasks
                        if t["due"] and t["due"] < iso],
            "due_today": [dict(t) for t in open_tasks if t["due"] == iso],
            "upcoming": [dict(t) for t in open_tasks
                         if t["due"] and t["due"] > iso][:5],
            "no_date": [dict(t) for t in open_tasks if not t["due"]],
            "approvals_waiting": [dict(e) for e in self.ledger
                                  if e["status"] == "approval_required"],
            "pinned_memories": self.memory.list_memories(pinned_only=True),
            "recent_memories": self.memory.list_memories(limit=5),
            "lists": self.lists_view(),
        }

    def search(self, query):
        """Find anything: memories, tasks, list items, shared notes."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("search query must be a non-empty string")
        needle = query.strip().lower()
        return {
            "memories": self.memory.recall(query, limit=8),
            "tasks": [dict(t) for t in self.tasks
                      if needle in t["text"].lower()],
            "list_items": [
                {"list": name, **item}
                for name, items in self.lists.items() for item in items
                if needle in item["text"].lower()],
            "near": [dict(i) for i in self.near.items
                     if needle in i["text"].lower()],
        }

    # -- command router --------------------------------------------------------
    def command(self, text):
        """Learn from every message, answer warmly, then route."""
        if not isinstance(text, str):
            raise TypeError("command text must be a string")
        learned = persona_mod.learn(self.persona, text)
        emotion = persona_mod.detect_emotion(text)
        chat = persona_mod.chat_reply(self.persona, text)
        if chat is not None:
            result = {"reply": persona_mod.warm_wrap(
                          self.persona, chat, emotion),
                      "chat": True}
        else:
            result = self._route(text)
            if isinstance(result, dict) and result.get("reply"):
                result = dict(result)
                result["reply"] = persona_mod.warm_wrap(
                    self.persona, result["reply"], emotion)
        if isinstance(result, dict):
            result = dict(result)
            result["emotion"] = emotion
            result["voice"] = persona_mod.voice_for(emotion)
            if learned:
                result["learned"] = learned
                if result.get("reply"):
                    result["reply"] += (" (Noted — I'll remember: "
                                        + "; ".join(learned) + ".)")
        self.save()
        return result

    def _route(self, text):
        if not isinstance(text, str):
            raise TypeError("command text must be a string")
        stripped = re.sub(r"^(hi|hello|hey)[,!. ]+",
                          "", text.strip(), flags=re.I)
        low = stripped.lower()
        if low.startswith("remember "):
            return self.memory.capture(stripped[len("remember "):])
        if low.startswith("recall "):
            return {"results": self.memory.recall(stripped[len("recall "):])}
        if low in ("today", "my day", "what's on today"):
            return {"today": self.today()}
        if low.startswith("search "):
            return self.search(stripped[len("search "):])
        remind = re.match(r"remind me to (.+)", stripped, re.I)
        if remind:
            body, due = parse_due(remind[1])
            body, priority = _parse_priority(body)
            task = self.add_task(body, due=due or _today().isoformat(),
                                 priority=priority)
            self.memory.capture(f"Reminder: {task['text']} "
                                f"(due {task['due']})", source="reminder")
            return {"task": task, "reply": f"Reminder set: {task['text']} "
                                           f"— due {task['due']}."}
        if low.startswith("add task "):
            body, due = parse_due(stripped[len("add task "):])
            body, priority = _parse_priority(body)
            if not body:
                return {"error": "usage: add task <text> [tomorrow]"}
            self.add_task(body, due=due, priority=priority)
            return {"tasks": [dict(t) for t in self.tasks]}
        done = re.match(r"(?:done|complete|finish)(?: task)? (\d+)$", low)
        if done:
            try:
                return {"task": self.set_task_done(int(done[1]))}
            except ValueError as exc:
                return {"error": str(exc)}
        delete = re.match(r"delete task (\d+)$", low)
        if delete:
            try:
                return self.delete_task(int(delete[1]))
            except ValueError as exc:
                return {"error": str(exc)}
        if low == "tasks":
            return {"tasks": [dict(t) for t in self.tasks]}
        if low.startswith("add ") and " to " in low:
            parts = re.split(r"\s+to\s+", stripped[len("add "):],
                             maxsplit=1, flags=re.I)
            item, list_name = parts if len(parts) == 2 else ("", "")
            if not item.strip() or not list_name.strip():
                return {"error": "usage: add <item> to <list>"}
            return {"lists": self.add_to_list(item, list_name)}
        if low == "lists":
            return {"lists": self.lists_view()}
        decide = re.match(r"(approve|reject)(?: entry)? (\d+)$", low)
        if decide:
            try:
                return {"entry": self.decide_ledger(
                    int(decide[2]), decide[1] == "approve")}
            except ValueError as exc:
                return {"error": str(exc)}
        if low.startswith("request "):
            return self._request_command(stripped[len("request "):])
        if low == "ledger":
            return {"ledger": [dict(entry) for entry in self.ledger]}
        if "negotiate" in low or "discount" in low:
            return {"flags": self.negotiate_flags(stripped),
                    "move": "Ask for it in writing, then pause."}
        if low.startswith("translate "):
            return {"glossary": worldlens(stripped[len("translate "):],
                                          self.glossary)}
        return {"language": self.detect_language(stripped),
                "reply": self._unknown_reply(stripped)}

    def _unknown_reply(self, text):
        """Never a cold menu: acknowledge, recall, offer one next step."""
        name = self.persona.get("name") or ""
        memories = self.memory.recall(text, limit=2) if text else []
        if memories:
            return ("That makes me think of this: "
                    + memories[0]["text"]
                    + ". Want me to remember more about it, or shall "
                      "we make it a task?")
        hello = f"{name}, " if name else ""
        if self.persona.get("length") == "short":
            return hello + "I'm listening. Say remember, remind me, or today."
        return (hello + "I'm listening. Tell me a little more — or "
                "say remember …, remind me to … tomorrow, or today, "
                "and I'll take it from there.")

    def set_persona(self, **changes):
        """User edits what Aanvi learned; validated, then saved."""
        for key, allowed in (("tone", persona_mod.TONES),
                             ("length", persona_mod.LENGTHS)):
            if key in changes and changes[key] is not None:
                if changes[key] not in allowed:
                    raise ValueError(f"{key} must be one of {allowed}")
                self.persona[key] = changes[key]
        for key in ("name", "language_mix"):
            if key in changes and changes[key] is not None:
                self.persona[key] = str(changes[key]).strip()[:40]
        if changes.get("forget"):
            keep = {k: self.persona.get(k)
                    for k in ("interactions", "first_seen")}
            self.persona = persona_mod.default_profile()
            self.persona.update(keep)
        self.save()
        return persona_mod.public_profile(self.persona)

    def _request_command(self, rest):
        """Parse 'request pay rent 500' / 'request send email'."""
        parts = rest.rsplit(None, 1)
        amount = 0
        action = rest.strip()
        if len(parts) == 2:
            try:
                amount = float(parts[1].replace(",", ""))
                action = parts[0].strip()
            except ValueError:
                amount = 0
        if not action:
            return {"error": "usage: request <action> [amount]"}
        try:
            return self.request_action(action, amount)
        except ValueError as exc:
            return {"error": str(exc)}
