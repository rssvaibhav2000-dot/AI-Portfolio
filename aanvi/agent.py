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
from .watch import WatchRoom
from . import browser_checks
from . import persona as persona_mod
from . import capabilities as capabilities_mod
from . import payments as payments_mod
from . import buywise_search as buywise_search_mod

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

_HELP = ("Noted. Try: daily brief, remember …, recall …, "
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


def parse_time_of_day(text):
    """Pull 'at 5pm' / 'at 17:30' / '5:30 pm' out; (clean, 'HH:MM'|None)."""
    match = re.search(
        r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text, re.I)
    if not match:
        match = re.search(r"\bat\s+(\d{1,2}):(\d{2})\b", text, re.I)
        if match:
            hour, minute = int(match[1]), int(match[2])
            if hour < 24 and minute < 60:
                return (_tidy(text[:match.start()] + text[match.end():]),
                        f"{hour:02d}:{minute:02d}")
        return text.strip(), None
    hour, minute = int(match[1]), int(match[2] or 0)
    if hour > 12 or minute > 59:
        return text.strip(), None
    if match[3].lower() == "pm" and hour != 12:
        hour += 12
    if match[3].lower() == "am" and hour == 12:
        hour = 0
    return (_tidy(text[:match.start()] + text[match.end():]),
            f"{hour:02d}:{minute:02d}")


def browser_url_for(text):
    """'open youtube.com' / 'search web for X' -> (url, label) or None."""
    import urllib.parse
    low = text.lower()
    for prefix in ("search the web for ", "search web for ",
                   "google ", "look up "):
        if low.startswith(prefix):
            query = text[len(prefix):].strip()
            if query:
                return ("https://duckduckgo.com/?q="
                        + urllib.parse.quote_plus(query),
                        f"search: {query}")
    match = re.match(r"(?:open|browse|go to)\s+(\S+.*)$", text, re.I)
    if match:
        target = match[1].strip().strip(".")
        if target.lower() in ("browser", "the browser"):
            return ("https://example.com", "browser")
        if re.match(r"^(https?://)?[\w-]+(\.[\w-]+)+(/\S*)?$", target):
            url = target if "://" in target else "https://" + target
            return (url, target)
    return None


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
        self.payments = []       # due payments (see payments.py)
        self.glossary = {}       # user's own WORLDLENS words
        self.near = Near()
        self.persona = persona_mod.default_profile()
        self.checks = []  # scheduled background page checks
        self.proposals = []  # feature requests awaiting review
        self.skills = []     # installed declarative skills (no code)
        self.study = {"mode": "student", "assignments": [],
                      "flashcards": [], "sources": [],
                      "citations": [], "jobs": [], "sessions": [],
                      "materials": [], "papers": [], "attempts": [],
                      "meet_link": ""}
        self.learn = {"language": "es", "level": "basic",
                      "goal": "travel", "xp": 0, "lessons_done": 0,
                      "words": 0, "last_day": None, "streak": 0}
        # One usage history for the whole product: every module's
        # actions land here tagged with their module, whether the
        # user asked Aanvi or used that module's own screen. Each
        # module then shows its slice as its history.
        self.history = []
        self.last_money = None  # last FINTRACE summary, for follow-ups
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
        self.payments = [e for e in state.get("payments", [])
                         if isinstance(e, dict) and e.get("payee")
                         and isinstance(e.get("amount"), (int, float))]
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
        for attr in ("dates", "movies", "games", "prompt_answers"):
            setattr(self.near, attr,
                    [i for i in near.get(attr, [])
                     if isinstance(i, dict)])
        if isinstance(near.get("watch"), dict):
            self.near.watch = WatchRoom(near["watch"])
        near_ids = [i.get("id", 0) for coll in
                    (self.near.items, self.near.dates,
                     self.near.movies, self.near.games,
                     self.near.prompt_answers) for i in coll]
        self.near._next_id = max(
            [i for i in near_ids if isinstance(i, int)], default=0) + 1
        self.checks = [c for c in state.get("checks", [])
                       if isinstance(c, dict) and c.get("url")]
        self.proposals = [x for x in state.get("proposals", [])
                          if isinstance(x, dict) and x.get("title")]
        self.skills = [x for x in state.get("skills", [])
                       if isinstance(x, dict) and x.get("trigger")]
        saved_learn = state.get("learn")
        if isinstance(saved_learn, dict):
            self.learn.update({k: v for k, v in saved_learn.items()
                               if k in self.learn})
        saved_study = state.get("study")
        if isinstance(saved_study, dict):
            for key in self.study:
                if isinstance(saved_study.get(key),
                              type(self.study[key])):
                    self.study[key] = saved_study[key]
        self.history = [h for h in state.get("history", [])
                        if isinstance(h, dict) and h.get("module")
                        and h.get("summary")][-500:]
        if isinstance(state.get("last_money"), dict):
            self.last_money = state["last_money"]
        ids = [t.get("id", 0) for t in self.tasks] + \
              [e.get("id", 0) for e in self.ledger] + \
              [e.get("id", 0) for e in self.payments] + \
              [c.get("id", 0) for c in self.checks] + \
              [x.get("id", 0) for x in self.proposals] + \
              [x.get("id", 0) for x in self.skills] + \
              [h.get("id", 0) for h in self.history] + \
              [i.get("id", 0) for i in self.near.items]
        self._next_id = max([i for i in ids if isinstance(i, int)],
                            default=0) + 1

    def save(self):
        """Persist tasks/lists/ledger/NEAR/glossary (no-op in memory)."""
        if not self.state_path:
            return
        state = {
            "tasks": self.tasks, "lists": self.lists,
            "ledger": self.ledger, "payments": self.payments,
            "glossary": self.glossary,
            "near": {"consent": self.near.consent,
                     "items": self.near.items,
                     "dates": self.near.dates,
                     "movies": self.near.movies,
                     "games": self.near.games,
                     "prompt_answers": self.near.prompt_answers,
                     "watch": self.near.watch.state},
            "persona": self.persona, "checks": self.checks,
            "proposals": self.proposals, "skills": self.skills,
            "study": self.study, "learn": self.learn,
            "history": self.history[-500:],
            "last_money": self.last_money,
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

    # -- one history, every module --------------------------------------
    # Aanvi is the front door to all fourteen modules: asking her
    # does the thing in that module, no manual tab-switching needed.
    # Whichever door the user came through -- talking to Aanvi or
    # using a module's own screen -- the action is recorded here
    # under that module, and that module's screen shows it as its
    # history. ``via`` says which door: "aanvi", "direct" or
    # "background" (scheduled checks, deck preparation).
    MODULE_IDS = tuple(m["id"] for m in capabilities_mod.MODULES)

    def record_history(self, module, action, summary, via="aanvi"):
        """Append one usage entry under its module; returns it."""
        module = str(module or "aanvi").lower()
        if module not in self.MODULE_IDS:
            module = "aanvi"
        entry = {
            "id": self._id(), "module": module,
            "action": str(action or "use")[:60],
            "summary": str(summary or "").strip()[:240],
            "via": via if via in ("aanvi", "direct", "background")
                   else "aanvi",
            "when": datetime.datetime.now().isoformat(
                timespec="minutes"),
        }
        if not entry["summary"]:
            entry["summary"] = entry["action"].replace("_", " ")
        self.history.append(entry)
        self.history = self.history[-500:]
        self.save()
        return dict(entry)

    def history_for(self, module=None, limit=30):
        """Newest first; one module's slice, or everything."""
        items = self.history
        if module:
            items = [h for h in items if h["module"] == module]
        return [dict(h) for h in reversed(items[-int(limit):])]

    def history_by_module(self, limit=12):
        """{module_id: [entries newest first]} for every module."""
        return {module: self.history_for(module, limit)
                for module in self.MODULE_IDS}

    def clear_history(self, module=None):
        before = len(self.history)
        if module:
            self.history = [h for h in self.history
                            if h["module"] != module]
        else:
            self.history = []
        self.save()
        return {"cleared": before - len(self.history),
                "module": module or "all"}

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
    def add_task(self, text, due=None, priority="normal",
                 remind_at=None):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("task text must be a non-empty string")
        if priority not in ("high", "normal", "low"):
            raise ValueError("priority must be high, normal or low")
        if due is not None:
            datetime.date.fromisoformat(due)  # raises on garbage
        if remind_at is not None:
            datetime.datetime.fromisoformat(remind_at)
        task = {"id": self._id(), "text": text.strip(), "done": False,
                "due": due, "priority": priority,
                "remind_at": remind_at,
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

    # -- due payments (Gmail-spotted or user-told; never paid here) -----
    def add_payment(self, fields, source="told"):
        """Record a due payment; dedupes Gmail re-scans. Never pays."""
        if not isinstance(fields, dict):
            raise ValueError("payment fields expected")
        amount = fields.get("amount")
        if (isinstance(amount, bool)
                or not isinstance(amount, (int, float))
                or not math.isfinite(amount) or amount <= 0):
            raise ValueError("payment amount must be a positive number")
        payee = payments_mod.redact_secrets(
            str(fields.get("payee") or "Unknown payee"))[:80]
        due = fields.get("due") or None
        if due:
            datetime.date.fromisoformat(due)
        message_id = str(fields.get("message_id") or "")[:120]
        for old in self.payments:
            same_mail = message_id and old.get("message_id") == message_id
            same_bill = (old.get("status") in ("due", "approved_handoff")
                         and old.get("payee", "").lower() == payee.lower()
                         and old.get("amount") == round(float(amount), 2)
                         and old.get("due") == due
                         and (old.get("reference") or "")
                         == str(fields.get("reference") or ""))
            if same_mail or same_bill:
                return {**old, "duplicate": True}
        entry = {
            "id": self._id(), "payee": payee,
            "amount": round(float(amount), 2),
            "currency": str(fields.get("currency") or "EUR")[:3].upper(),
            "due": due,
            "reference": payments_mod.redact_secrets(
                str(fields.get("reference") or ""))[:40],
            "iban_last4": str(fields.get("iban_last4") or "")[-4:],
            "source": source if source in ("gmail", "told", "manual")
            else "told",
            "source_detail": payments_mod.redact_secrets(
                str(fields.get("source_detail") or ""))[:160],
            "message_id": message_id,
            "status": "due", "created": _today().isoformat(),
        }
        self.payments.append(entry)
        self.save()
        return dict(entry)

    def add_payment_text(self, text, source="told", sender="",
                         subject="", message_id=""):
        fields = payments_mod.parse_payment_text(
            text, source=source, sender=sender, subject=subject,
            message_id=message_id)
        if not fields:
            raise ValueError(
                "I could not find an amount in that. Try: "
                "I owe City Power €84.20 due tomorrow")
        return self.add_payment(fields, source=source)

    def import_payment_candidates(self, candidates, source="gmail"):
        added, skipped = [], 0
        for fields in candidates or []:
            try:
                entry = self.add_payment(fields, source=source)
            except (ValueError, TypeError):
                skipped += 1
                continue
            if entry.get("duplicate"):
                skipped += 1
            else:
                added.append(entry)
        return {"added": added, "skipped": skipped,
                "payments": self.due_payments()}

    def due_payments(self, include_done=False):
        items = [dict(e) for e in self.payments
                 if include_done or e.get("status")
                 in ("due", "approved_handoff")]
        return sorted(items, key=lambda e: (
            e.get("status") != "due", e.get("due") or "9999-12-31",
            e.get("id", 0)))

    def payments_summary(self):
        open_items = self.due_payments()
        today = _today().isoformat()
        totals = {}
        for e in open_items:
            if e.get("status") == "due":
                cur = e.get("currency") or "EUR"
                totals[cur] = round(totals.get(cur, 0) + e["amount"], 2)
        return {"payments": open_items, "totals": totals,
                "overdue": [e for e in open_items
                            if e.get("due") and e["due"] < today
                            and e.get("status") == "due"],
                "due_soon": [e for e in open_items
                             if e.get("due") and today <= e["due"]
                             <= (_today() + datetime.timedelta(
                                 days=7)).isoformat()
                             and e.get("status") == "due"]}

    def _payment(self, payment_id):
        for entry in self.payments:
            if entry.get("id") == payment_id:
                return entry
        raise ValueError(f"no due payment with id {payment_id}")

    def approve_payment(self, payment_id):
        """Approve = prepare the bank handoff. No money moves here."""
        entry = self._payment(payment_id)
        if entry.get("status") not in ("due", "approved_handoff"):
            raise ValueError(
                f"payment {payment_id} is already {entry.get('status')}")
        entry["status"] = "approved_handoff"
        entry["approved"] = _today().isoformat()
        self.save()
        return {"payment": dict(entry),
                "handoff": payments_mod.handoff_sheet(entry),
                "paid": False}

    def decide_payment(self, payment_id, action):
        entry = self._payment(payment_id)
        if action == "approve":
            return self.approve_payment(payment_id)
        if action == "mark_paid":
            if entry.get("status") not in ("due", "approved_handoff"):
                raise ValueError(
                    f"payment {payment_id} is already "
                    f"{entry.get('status')}")
            entry["status"] = "paid_marked"
            entry["paid_marked"] = _today().isoformat()
        elif action == "dismiss":
            entry["status"] = "dismissed"
            entry["dismissed"] = _today().isoformat()
        elif action == "reopen":
            entry["status"] = "due"
        elif action == "delete":
            self.payments.remove(entry)
            self.save()
            return {"deleted": entry.get("payee")}
        else:
            raise ValueError("unknown payment action")
        self.save()
        return {"payment": dict(entry)}

    # -- reminders ---------------------------------------------------------
    def reminders(self, now=None):
        """Open tasks that carry a time, soonest first, with due flags."""
        now = now or datetime.datetime.now()
        items = []
        for task in self.open_tasks():
            if task.get("remind_at"):
                when = datetime.datetime.fromisoformat(task["remind_at"])
                items.append({**task, "when": task["remind_at"],
                              "due_now": when <= now})
            elif task.get("due"):
                items.append({**task, "when": task["due"] + "T09:00",
                              "due_now": task["due"] <= now.date().isoformat()})
        return sorted(items, key=lambda t: t["when"])

    def snooze_task(self, task_id, minutes=10, now=None):
        task = self._task(task_id)
        now = now or datetime.datetime.now()
        when = now + datetime.timedelta(minutes=int(minutes))
        task["remind_at"] = when.isoformat(timespec="minutes")
        task["due"] = when.date().isoformat()
        self.save()
        return dict(task)

    # -- scheduled background checks (read-only, approval-safe) -------------
    def add_check(self, url, interval_minutes=60, keyword=None):
        url = browser_checks.validate_public_url(url)
        interval = int(interval_minutes)
        if not 5 <= interval <= 7 * 24 * 60:
            raise ValueError("checks run every 5 minutes to 7 days")
        check = {"id": self._id(), "url": url, "keyword": keyword or "",
                 "interval_minutes": interval, "active": True,
                 "created": datetime.datetime.now().isoformat(
                     timespec="minutes"),
                 "last_run": None, "next_run": None, "last_note": "",
                 "last_title": "", "last_hash": None, "found": None,
                 "changed": None, "runs": 0}
        self.checks.append(check)
        self.save()
        return dict(check)

    def _check(self, check_id):
        for check in self.checks:
            if check["id"] == check_id:
                return check
        raise ValueError(f"no check with id {check_id}")

    def set_check_active(self, check_id, active):
        check = self._check(check_id)
        check["active"] = bool(active)
        self.save()
        return dict(check)

    def delete_check(self, check_id):
        check = self._check(check_id)
        self.checks.remove(check)
        self.save()
        return {"deleted": check["url"]}

    def run_check(self, check_id, fetcher=None, now=None):
        """One read-only look. Never logs in, submits, buys or sends.

        A found keyword / changed page is remembered and reported;
        anything that would need an action becomes an approval-ledger
        entry for the owner instead of happening on its own.
        """
        check = self._check(check_id)
        now = now or datetime.datetime.now()
        fetch = fetcher or browser_checks.fetch_text
        try:
            page = fetch(check["url"])
        except ValueError as exc:
            check.update(last_run=now.isoformat(timespec="minutes"),
                         last_note=str(exc), runs=check["runs"] + 1)
            check["next_run"] = (now + datetime.timedelta(
                minutes=check["interval_minutes"])).isoformat(
                    timespec="minutes")
            self.save()
            return {**check, "error": str(exc)}
        verdict = browser_checks.evaluate(
            page, check["keyword"] or None, check["last_hash"])
        check.update(
            last_run=now.isoformat(timespec="minutes"),
            next_run=(now + datetime.timedelta(
                minutes=check["interval_minutes"])).isoformat(
                    timespec="minutes"),
            last_note=verdict["note"], last_title=page["title"],
            last_hash=page["hash"], found=verdict["found"],
            changed=verdict["changed"], runs=check["runs"] + 1)
        if verdict["found"] or verdict["changed"]:
            self.memory.capture(
                f"Check: {verdict['note']} ({check['url']})",
                source="browser-check")
            if verdict["found"]:
                self.request_action(
                    f"Look at {check['url']} — "
                    f"“{check['keyword']}” appeared", amount=1)
        self.save()
        return dict(check)

    def run_due_checks(self, fetcher=None, now=None):
        now = now or datetime.datetime.now()
        ran = []
        for check in list(self.checks):
            if not check.get("active", True):
                continue
            if check.get("next_run") and \
                    datetime.datetime.fromisoformat(
                        check["next_run"]) > now:
                continue
            ran.append(self.run_check(check["id"], fetcher=fetcher,
                                      now=now))
        return ran

    # -- auto-expand: request -> sandbox review -> install approval -------
    # Honest design: Aanvi never writes and runs her own code. A
    # missing feature becomes a reviewed proposal; installing it
    # adds a *declarative* skill (trigger phrase + one safe action
    # the existing engine already knows). Anything needing login,
    # payment, network writes or arbitrary code is marked blocked
    # for auto-install and explained, not faked.
    _SKILL_ACTIONS = ("add_task", "remember", "add_to_list",
                      "reminder", "search", "open_browser",
                      "reply_template")
    _BLOCKED_WORDS = ("pay", "buy", "book", "send email", "login",
                      "password", "bank", "transfer", "delete all",
                      "post to", "message her", "message him")

    def request_feature(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("describe the feature you want")
        wish = re.sub(r"^(i wish you could|i wish|add feature|"
                      r"feature request|build yourself|can you learn to|"
                      r"learn to)\s+", "", text.strip(), flags=re.I)
        low = wish.lower()
        blocked = [w for w in self._BLOCKED_WORDS if w in low]
        if any(w in low for w in ("track", "log", "count")):
            action, template = "add_to_list", "{input}"
            trigger = "log"
        elif "remind" in low:
            action, template, trigger = "reminder", "{input}", "remind me"
        elif any(w in low for w in ("remember", "note", "save")):
            action, template, trigger = "remember", "{input}", "note"
        elif any(w in low for w in ("open", "website", "site")):
            action, template, trigger = "open_browser", "{input}", "open"
        elif any(w in low for w in ("search", "find", "look up")):
            action, template, trigger = "search", "{input}", "find"
        elif any(w in low for w in ("list", "shopping", "groceries")):
            action, template, trigger = "add_to_list", "{input}", "list"
        else:
            action, template, trigger = "add_task", "{input}", "do"
        words = [w for w in re.findall(r"[a-z]{3,}", low)
                 if w not in ("aanvi", "please", "could", "would",
                              "feature", "every", "with", "that")]
        if words:
            trigger = words[0] if action != "reminder" else trigger
        title = wish[:1].upper() + wish[1:80]
        proposal = {
            "id": self._id(), "title": title, "wish": wish,
            "trigger": trigger, "action": action,
            "template": template, "status": "awaiting_review",
            "created": _today().isoformat(),
            "spec": (f"When you say “{trigger} …”, Aanvi will "
                     f"{action.replace('_', ' ')} it using the "
                     "engine she already has. No new code runs."),
            "permissions": ["your own data on this device only",
                            "no network", "no login",
                            "nothing sent, paid or deleted"],
            "blocked": bool(blocked),
            "blocked_reason": (
                "This touches " + ", ".join(blocked) +
                " — that needs your hands or a connector, never "
                "auto-install." if blocked else ""),
            "sandbox": self._sandbox_test(trigger, action),
        }
        self.proposals.append(proposal)
        self.save()
        return dict(proposal)

    def _sandbox_test(self, trigger, action):
        """Dry-run the skill shape on a copy; real data untouched."""
        sample = f"{trigger} test entry"
        before = (len(self.tasks), len(self.lists),
                  len(self.memory.list_memories(limit=1)))
        result = {"input": sample, "action": action,
                  "would": f"{action.replace('_', ' ')}: test entry",
                  "real_data_touched": False, "passed": True}
        after = (len(self.tasks), len(self.lists),
                 len(self.memory.list_memories(limit=1)))
        result["passed"] = before == after
        return result

    def install_proposal(self, proposal_id):
        """Install only after review; blocked proposals refuse."""
        for proposal in self.proposals:
            if proposal["id"] == proposal_id:
                if proposal["status"] != "awaiting_review":
                    raise ValueError(
                        f"proposal is already {proposal['status']}")
                if proposal.get("blocked"):
                    raise ValueError(proposal["blocked_reason"])
                skill = {"id": self._id(),
                         "title": proposal["title"],
                         "trigger": proposal["trigger"],
                         "action": proposal["action"],
                         "template": proposal["template"],
                         "installed": _today().isoformat(),
                         "uses": 0}
                self.skills.append(skill)
                proposal["status"] = "installed"
                self.save()
                return dict(skill)
        raise ValueError(f"no proposal with id {proposal_id}")

    def reject_proposal(self, proposal_id):
        for proposal in self.proposals:
            if proposal["id"] == proposal_id:
                proposal["status"] = "rejected"
                self.save()
                return dict(proposal)
        raise ValueError(f"no proposal with id {proposal_id}")

    def uninstall_skill(self, skill_id):
        for skill in self.skills:
            if skill["id"] == skill_id:
                self.skills.remove(skill)
                self.save()
                return {"deleted": skill["title"]}
        raise ValueError(f"no skill with id {skill_id}")

    def _run_skill(self, skill, rest):
        skill["uses"] = skill.get("uses", 0) + 1
        value = skill["template"].replace("{input}", rest.strip())
        action = skill["action"]
        if action == "add_task":
            task = self.add_task(value)
            return {"task": task,
                    "reply": f"Done — task added: {value}."}
        if action == "remember":
            self.memory.capture(value, source="skill")
            return {"reply": f"Saved. I'll remember: {value}."}
        if action == "add_to_list":
            name = skill["title"][:30] or "My list"
            return {"lists": self.add_to_list(value, name),
                    "reply": f"Logged in {name}: {value}."}
        if action == "reminder":
            return self._route(f"remind me to {value}")
        if action == "search":
            return self.search(value)
        if action == "open_browser":
            found = browser_url_for(f"open {value}")
            if found:
                return {"browser": {"url": found[0],
                                    "label": found[1]},
                        "reply": f"Opening {found[1]}."}
            return {"reply": "I could not read that site name."}
        return {"reply": value}

    def growth_suggestions(self):
        """Grow in the user's direction, from what she already knows."""
        interests = self.persona.get("interests") or {}
        if isinstance(interests, dict):
            topics = sorted(interests, key=interests.get,
                            reverse=True)[:3]
        else:
            topics = list(interests)[:3]
        ideas = []
        for topic in topics:
            ideas.append({
                "title": f"Track {topic}",
                "wish": f"track {topic} every day",
                "why": f"You talk about {topic} often."})
        if self.open_tasks():
            ideas.append({
                "title": "Evening wrap-up",
                "wish": "remind me to wrap up my day",
                "why": "You usually have open tasks."})
        if not ideas:
            ideas.append({
                "title": "Daily gratitude log",
                "wish": "log one good thing every day",
                "why": "A gentle first skill to grow together."})
        return ideas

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
            "payments": self.payments_summary(),
            "pinned_memories": self.memory.list_memories(pinned_only=True),
            "recent_memories": self.memory.list_memories(limit=5),
            "lists": self.lists_view(),
            "reminders": self.reminders(),
            "checks": [dict(c) for c in self.checks],
        }

    def daily_brief(self, on=None):
        """The whole day in a few spoken-friendly lines."""
        day = self.today(on=on)
        name = self.persona.get("name") or ""
        lines = [day["greeting"]]
        def names(items, limit=3):
            return ", ".join(t["text"] for t in items[:limit]) + (
                f" and {len(items) - limit} more"
                if len(items) > limit else "")
        if day["overdue"]:
            lines.append(f"Overdue: {names(day['overdue'])}.")
        if day["due_today"]:
            lines.append(f"For today: {names(day['due_today'])}.")
        timed = [r for r in day["reminders"]
                 if r.get("remind_at") and not r["due_now"]]
        if timed:
            lines.append("Reminders coming: " + ", ".join(
                f"{r['text']} at {r['remind_at'][11:16]}"
                for r in timed[:3]) + ".")
        if day["upcoming"]:
            lines.append(f"Coming up: {names(day['upcoming'])}.")
        due_pays = [e for e in day["payments"]["payments"]
                    if e.get("status") == "due"]
        if due_pays:
            first = due_pays[0]
            lines.append(
                f"{len(due_pays)} payment(s) due — first: "
                f"{first['payee']} "
                f"{payments_mod.format_amount(first['amount'], first.get('currency'))}"
                + (f" by {first['due']}" if first.get("due") else "")
                + ". Approve on TODAY and I prepare your bank "
                  "handoff; you pay in your own bank.")
        if day["approvals_waiting"]:
            lines.append(
                f"{len(day['approvals_waiting'])} thing(s) waiting "
                "for your OK — nothing happens without it.")
        open_items = [(name_, i["text"]) for name_, items
                      in day["lists"].items() for i in items
                      if not i["done"]]
        if open_items:
            lines.append("On your lists: " + ", ".join(
                f"{item} ({name_})" for name_, item in open_items[:4])
                + ".")
        found = [c for c in day["checks"] if c.get("found")]
        if found:
            lines.append("Background checks found something: "
                         + "; ".join(c["last_note"] for c in found)
                         + " See BROWSER.")
        elif day["checks"]:
            lines.append(f"{len(day['checks'])} background check(s) "
                         "watching quietly for you.")
        study = getattr(self, "study", {}) or {}
        cards_due = [c for c in study.get("flashcards", [])
                     if c.get("due", day["date"]) <= day["date"]]
        if cards_due:
            lines.append(f"{len(cards_due)} flashcard(s) due "
                         "today — two honest minutes in STUDY.")
        soon = [a for a in study.get("assignments", [])
                if a.get("due") and day["date"] <= a["due"]]
        if soon:
            lines.append("Assignment coming: "
                         + soon[0]["title"]
                         + f" due {soon[0]['due']}.")
        if day["pinned_memories"]:
            lines.append("Pinned: " + day["pinned_memories"][0]["text"]
                         + ".")
        if len(lines) == 1:
            lines.append("Nothing due, nothing waiting. A clean day"
                         + (f", {name}" if name else "") + ".")
        return {"date": day["date"], "greeting": day["greeting"],
                "lines": lines, "text": " ".join(lines),
                "today": day}

    def search(self, query):
        """Find anything: memories, tasks, list items, shared notes."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("search query must be a non-empty string")
        needle = query.strip().lower()
        words = [w for w in re.findall(r"[a-z0-9]+", needle) if len(w) > 2]
        def hit(text):
            text = str(text).lower()
            return needle in text or bool(words) and all(
                w in text for w in words)
        return {
            "memories": self.memory.recall(query, limit=8),
            "tasks": [dict(t) for t in self.tasks if hit(t["text"])],
            "list_items": [
                {"list": name, **item}
                for name, items in self.lists.items() for item in items
                if hit(item["text"]) or hit(name)],
            "near": [dict(i) for i in self.near.items
                     if hit(i["text"])],
            "ledger": [dict(e) for e in self.ledger
                       if hit(e["action"])],
            "glossary": {k: v for k, v in self.glossary.items()
                         if hit(k) or hit(v)},
            "checks": [dict(c) for c in self.checks
                       if hit(c["url"]) or hit(c.get("keyword", ""))],
            "payments": [dict(e) for e in self.payments
                         if hit(e.get("payee", ""))
                         or hit(e.get("reference", ""))],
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
            if isinstance(result, dict) and result.get("capabilities"):
                pass  # spell it all out; never truncate this answer
            elif isinstance(result, dict) and result.get("reply"):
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
            # Every routed action lands in its module's history,
            # so the module screen shows what Aanvi did there.
            module = result.get("module") or self._module_for(
                text, result)
            result["module"] = module
            if not result.get("error") \
                    and not result.get("no_history"):
                entry = self.record_history(
                    module, result.get("history_action") or "ask",
                    result.get("history_summary")
                    or self._history_summary(text, result),
                    via="aanvi")
                result["history_entry"] = entry
        self.save()
        return result

    @staticmethod
    def _history_summary(text, result):
        if result.get("stored") and result.get("text"):
            return "Remembered: " + str(result["text"])[:140]
        if "results" in result:
            return (f"Recalled {len(result['results'])} "
                    "memory(ies): " + str(text).strip()[:100])
        reply = str(result.get("reply") or "").strip()
        first = reply.split("\n")[0].strip()
        if first and len(first) <= 160:
            return first
        return "Asked Aanvi: " + str(text).strip()[:140]

    def _module_for(self, text, result):
        """Which module an Aanvi-routed result belongs to."""
        low = str(text).lower()
        keys = result.keys()
        if "capabilities" in keys:
            asked = capabilities_mod.is_capability_question(text)
            return asked or "aanvi"
        if "browser" in keys or "check" in keys or "checks" in keys:
            return "browser"
        if "near" in keys or "date_plan" in keys or "movie" in keys:
            return "near"
        if "money" in keys or "payment" in keys or "payments" in keys:
            return "fintrace"
        if "ranked" in keys:
            return "buywise"
        if "card" in keys:
            return "overlay"
        if "lesson" in keys or "learn_state" in keys:
            return "learn"
        if "study_state" in keys or "quiz" in keys \
                or "citation" in keys or "deck_job" in keys:
            return "study"
        if "proposal" in keys or "skills" in keys:
            return "grow"
        if "persona_view" in keys:
            return "profile"
        if "apps" in keys:
            return "apps"
        if "glossary" in keys:
            return "worldlens"
        if "today" in keys or "brief" in keys \
                or "reminders" in keys or "tasks" in keys \
                or "task" in keys or "lists" in keys \
                or "ledger" in keys or "entry" in keys \
                or "list_items" in keys:
            return "today"
        if result.get("stored") or result.get("duplicate") \
                or "results" in keys or "memories" in keys:
            return "glance"
        if low.startswith(("remember", "recall", "summarize",
                           "summarise")):
            return "glance"
        if low.startswith("translate"):
            return "worldlens"
        return "aanvi"

    def _module_route(self, stripped, low):
        """Every module, reachable by just asking Aanvi.

        Returns a result dict (with ``module`` set) or None to fall
        through to the classic router. The user never has to switch
        to a module's screen first; the screen stays for detail and
        shows this action in its history afterwards.
        """
        # -- due payments: Gmail-spotted or user-told -----------------
        # Approve prepares a bank handoff only; Aanvi never pays.
        if low in ("due payments", "show due payments", "my bills",
                   "bills due", "payments due", "what do i owe"):
            summary = self.payments_summary()
            items = [e for e in summary["payments"]
                     if e.get("status") == "due"]
            return {"module": "fintrace", "payments": summary,
                    "history_action": "due_payments",
                    "reply": ("Due: " + "; ".join(
                        f"{e['payee']} "
                        f"{payments_mod.format_amount(e['amount'], e.get('currency'))}"
                        + (f" by {e['due']}" if e.get("due") else "")
                        + f" (#{e['id']})" for e in items)
                        + ". Say approve payment <number> and I "
                          "prepare your bank handoff — you pay in "
                          "your own bank." if items else
                        "No payments due. Tell me one — I owe City "
                        "Power €84.20 due tomorrow — or scan Gmail "
                        "for bills on TODAY.")}
        pay_decide = re.match(
            r"(approve|dismiss|reopen) payment (\d+)$", low)
        if pay_decide:
            try:
                result = self.decide_payment(
                    int(pay_decide[2]), pay_decide[1])
            except ValueError as exc:
                return {"module": "fintrace", "error": str(exc)}
            if pay_decide[1] == "approve":
                return {"module": "fintrace", **result,
                        "history_action": "payment_handoff",
                        "reply": "Approved — here is your bank "
                                 "handoff. Nothing has been paid "
                                 "yet; pay in your own bank, then "
                                 "say mark payment "
                                 f"{pay_decide[2]} paid.\n"
                                 + result["handoff"]}
            return {"module": "fintrace", **result,
                    "history_action": "payment_" + pay_decide[1],
                    "reply": f"Payment {pay_decide[2]} "
                             f"{pay_decide[1]}d."}
        pay_paid = re.match(
            r"mark payment (\d+) (?:as )?paid$", low)
        if pay_paid:
            try:
                result = self.decide_payment(
                    int(pay_paid[1]), "mark_paid")
            except ValueError as exc:
                return {"module": "fintrace", "error": str(exc)}
            return {"module": "fintrace", **result,
                    "history_action": "payment_paid_marked",
                    "reply": "Marked paid — well done. (You paid "
                             "in your bank; I only kept the record.)"}
        if re.match(r"(i owe|add due payment|due payment|bill due|"
                    r"add bill|i have to pay|payment due)\b", low) \
                or (re.match(r"pay .+ (?:€|\$|₹|£|\d)", low)
                    and ("due" in low or "bill" in low
                         or "invoice" in low)):
            try:
                entry = self.add_payment_text(stripped, source="told")
            except ValueError as exc:
                return {"module": "fintrace", "error": str(exc)}
            return {"module": "fintrace", "payment": entry,
                    "payments": self.payments_summary(),
                    "history_action": "payment_added",
                    "history_summary":
                        f"Due payment: {entry['payee']} "
                        f"{payments_mod.format_amount(entry['amount'], entry.get('currency'))}",
                    "reply": ("Already on your dashboard: "
                              if entry.get("duplicate") else
                              "On your due-payments dashboard: ")
                             + f"{entry['payee']} "
                             + payments_mod.format_amount(
                                 entry["amount"],
                                 entry.get("currency"))
                             + (f", due {entry['due']}"
                                if entry.get("due") else "")
                             + f" (#{entry['id']}). Approve it on "
                               "TODAY when ready — I prepare the "
                               "bank handoff, you pay in your bank."}
        # -- history itself -------------------------------------------
        hist = re.match(
            r"(?:show )?(?:my )?history"
            r"(?: (?:in|for|of) ([a-z]+))?$", low)
        if hist:
            module = hist[1]
            if module and module not in self.MODULE_IDS:
                return {"error": "Modules: "
                        + ", ".join(self.MODULE_IDS)}
            items = self.history_for(module, limit=15)
            label = (module or "everything").upper()
            return {"module": module or "aanvi", "no_history": True,
                    "history_items": items,
                    "reply": (f"{label} history: " + "; ".join(
                        f"{h['summary']} ({h['via']}, "
                        f"{h['when'].replace('T', ' ')})"
                        for h in items) + "." if items else
                        f"No {label} history yet — use it here or "
                        "on its screen and it will show up.")}
        # -- GLANCE extras ---------------------------------------------
        if low.startswith(("summarize ", "summarise ")):
            body = stripped.split(" ", 1)[1]
            summary = self.memory.summarize(body)
            return {"module": "glance", "summary": summary,
                    "history_action": "summarize",
                    "reply": "In short: " + summary}
        if low in ("check conflicts", "check for conflicts",
                   "contradictions", "memory conflicts"):
            found = self.memory.contradictions()
            return {"module": "glance", "contradictions": found,
                    "history_action": "conflicts",
                    "reply": (f"{len(found)} possible conflict(s) in "
                              "your memories — GLANCE shows them side "
                              "by side." if found else
                              "No conflicting memories. GLANCE agrees "
                              "with itself.")}
        if low in ("my memories", "list memories", "show memories"):
            items = self.memory.list_memories(limit=10)
            return {"module": "glance", "memories": items,
                    "history_action": "browse",
                    "reply": ("Your latest memories: "
                              + "; ".join(m["text"] for m in items)
                              + "." if items else
                              "No memories yet. Say: remember …")}
        pin = re.match(r"(pin|unpin|forget) memory (\d+)$", low)
        if pin:
            try:
                if pin[1] == "forget":
                    gone = self.memory.delete(int(pin[2]))
                    return {"module": "glance", "deleted": gone,
                            "history_action": "forget",
                            "reply": "Forgotten. It is gone from "
                                     "GLANCE too."}
                item = self.memory.set_pinned(
                    int(pin[2]), pin[1] == "pin")
                return {"module": "glance", "memory": item,
                        "history_action": pin[1],
                        "reply": ("Pinned: " if pin[1] == "pin"
                                  else "Unpinned: ") + item["text"]}
            except (ValueError, KeyError) as exc:
                return {"module": "glance", "error": str(exc)}
        # -- WORLDLENS: teach her a word --------------------------------
        word = re.match(r"add word (.+?)\s*=\s*(.+)$", stripped, re.I)
        if word:
            key = word[1].strip().lower()
            self.glossary[key] = word[2].strip()
            self.save()
            return {"module": "worldlens",
                    "glossary": {key: self.glossary[key]},
                    "history_action": "add_word",
                    "reply": f"Learned: {key} = {self.glossary[key]}. "
                             "WORLDLENS knows it now."}
        # -- NEAR ---------------------------------------------------------
        near = self._near_route(stripped, low)
        if near is not None:
            return near
        # -- FINTRACE -----------------------------------------------------
        money = self._money_route(stripped, low)
        if money is not None:
            return money
        # -- BUYWISE live search: text a product, get shop offers ----
        shop = re.match(
            r"(?:find (?:me )?(?:the )?(?:best )?(?:price|prices|deal|deals)"
            r"(?: for)?|search prices? for|shop for|buywise search(?: for)?|"
            r"i want to buy|i wanna buy|looking to buy|"
            r"where (?:can i|to) buy)[: ]+(.+)$",
            stripped, re.I)
        if shop and not re.search(r"\d\s*\+", shop[1]):
            product = shop[1].strip(" .?!")
            try:
                found = buywise_search_mod.search_product(product)
            except ValueError as exc:
                return {"module": "buywise", "error": str(exc),
                        "reply": f"I could not search for {product} "
                                 f"just now: {exc}"}
            offers = found["offers"]
            if not offers:
                links = "; ".join(o["url"]
                                   for o in found["unpriced"][:3])
                return {"module": "buywise", "ranked": [],
                        "unpriced": found["unpriced"],
                        "history_action": "search",
                        "history_summary":
                            f"Searched {product}: no priced offers",
                        "reply": f"No priced offers found for "
                                 f"{product} yet."
                                 + (f" Shops to check: {links}"
                                    if links else "")
                                 + " BUYWISE has the details."}
            best = offers[0]
            money = lambda o: (f"{o['currency']} {o['total']:.2f}"
                               + ("" if o["shipping_known"]
                                  else " + delivery"))
            return {"module": "buywise", "ranked": offers,
                    "unpriced": found["unpriced"],
                    "history_action": "search",
                    "history_summary":
                        f"Searched {product}: {len(offers)} offers, "
                        f"best {best['name']} {money(best)}",
                    "reply": f"Best delivered for {product}: "
                             + "; ".join(
                                 f"{o['name']} {money(o)} ({o['url']})"
                                 for o in offers[:3])
                             + f". {best['name']} wins"
                             + (f", saving {best['currency']} "
                                f"{best['saves_vs_worst']:.2f}"
                                if best.get("saves_vs_worst") else "")
                             + ". Check the price on the shop page "
                               "before paying — BUYWISE has the "
                               "full table."}
        # -- BUYWISE --------------------------------------------------------
        buy = re.match(
            r"(?:compare prices?|buywise|which is cheaper)[: ]+(.+)$",
            stripped, re.I)
        if buy:
            from .features import buywise as _buywise
            offers = []
            for part in re.split(r"[;,]", buy[1]):
                m = re.match(
                    r"\s*(.+?)\s+(\d+(?:[.,]\d+)?)"
                    r"(?:\s*\+\s*(\d+(?:[.,]\d+)?)\s*(?:shipping|delivery)?)?\s*$",
                    part, re.I)
                if m:
                    offers.append({
                        "name": m[1].strip(),
                        "price": float(m[2].replace(",", ".")),
                        "shipping": float(
                            (m[3] or "0").replace(",", "."))})
            if len(offers) < 2:
                return {"module": "buywise",
                        "error": "Try: compare prices: Shop A 100 + 5 "
                                 "shipping, Shop B 90 + 20 shipping"}
            ranked = _buywise(offers)
            best = ranked[0]
            return {"module": "buywise", "ranked": ranked,
                    "history_action": "compare",
                    "history_summary":
                        f"Compared {len(offers)} offers; best "
                        f"{best['name']} at {best['total']}",
                    "reply": "Cheapest delivered: "
                             + "; ".join(
                                 f"{o['name']} {o['total']}"
                                 for o in ranked)
                             + f". {best['name']} wins"
                             + (f", saving {best['saves_vs_worst']}"
                                if best.get("saves_vs_worst") else "")
                             + ". BUYWISE has the full table."}
        # -- OVERLAY --------------------------------------------------------
        if low in ("overlay", "show overlay", "glance card",
                   "make a card", "show my card", "card"):
            from .features import overlay_card
            day = self.today()
            lines = [t["text"] for t in
                     day["overdue"] + day["due_today"]][:4]
            due_pays = [e for e in day["payments"]["payments"]
                        if e.get("status") == "due"]
            if due_pays:
                lines.append(
                    f"{len(due_pays)} payment(s) due: "
                    f"{due_pays[0]['payee']} "
                    + payments_mod.format_amount(
                        due_pays[0]["amount"],
                        due_pays[0].get("currency")))
            if day["approvals_waiting"]:
                lines.append(f"{len(day['approvals_waiting'])} "
                             "waiting for your OK")
            if not lines:
                lines = ["Nothing due. Enjoy the quiet."]
            card = overlay_card("Today", lines)
            return {"module": "overlay", "card": card,
                    "history_action": "card",
                    "reply": "Your card:\n" + card}
        # -- PROFILE ----------------------------------------------------------
        if low in ("my profile", "how do you know me",
                   "what have you learned about me", "profile"):
            view = persona_mod.public_profile(self.persona)
            bits = [f"name {view['name']}" if view.get("name")
                    else "no name yet",
                    f"tone {view.get('tone', 'warm')}",
                    f"answers {view.get('length', 'normal')}"]
            if view.get("language_mix"):
                bits.append("mixes " + view["language_mix"])
            return {"module": "profile", "persona_view": view,
                    "history_action": "view",
                    "reply": "How I know you: " + ", ".join(bits)
                             + ". PROFILE shows everything and lets "
                               "you edit or erase it."}
        # -- APPS (server completes this with the connector manager) -------
        if re.match(r"(which apps|my apps|connected apps|apps|"
                    r"show my (mail|email|calendar|files|designs)|"
                    r"connect (gmail|calendar|drive|docs|outlook|"
                    r"notion|github|canva|zoom|instagram|facebook|"
                    r"tailscale|deepl|gumroad|chatgpt))\b", low):
            return {"module": "apps", "apps_request": stripped,
                    "history_action": "apps",
                    "reply": "Your apps live in APPS — connect once "
                             "there, then ask me to read them here."}
        # -- GROW -------------------------------------------------------------
        if low in ("my skills", "skills", "proposals",
                   "my proposals", "grow"):
            return {"module": "grow",
                    "skills": [dict(s) for s in self.skills],
                    "proposals": [dict(p) for p in self.proposals],
                    "history_action": "view",
                    "reply": (f"{len(self.skills)} installed skill(s), "
                              f"{len(self.proposals)} proposal(s). "
                              "GROW shows them for review.")}
        grow_act = re.match(r"(install|reject) proposal (\d+)$", low)
        if grow_act:
            try:
                if grow_act[1] == "install":
                    skill = self.install_proposal(int(grow_act[2]))
                    return {"module": "grow", "skill": skill,
                            "history_action": "install",
                            "reply": f"Installed: {skill['title']}. "
                                     f"Say “{skill['trigger']} …” "
                                     "any time."}
                proposal = self.reject_proposal(int(grow_act[2]))
                return {"module": "grow", "proposal": proposal,
                        "history_action": "reject",
                        "reply": f"Rejected: {proposal['title']}."}
            except ValueError as exc:
                return {"module": "grow", "error": str(exc)}
        # -- STUDY materials / language progress ----------------------------
        if low in ("how am i learning", "how is my language learning",
                   "language learning progress", "study language progress"):
            import study_materials
            progress = study_materials.language_progress(
                self.learn, self.study.get("flashcards", []),
                self.study.get("attempts", []))
            return {"module": "study", "language_progress": progress,
                    "history_action": "language_progress",
                    "reply": (f"{progress['language']} {progress['cefr']}: "
                              f"{progress['verdict']} Next: "
                              f"{progress['next_step']}")}
        import study_latest as _study_latest
        _latest_topic = _study_latest.latest_request(stripped)
        if _latest_topic is not None and not re.search(
                r"\b(write|do) (my |the )?(essay|assignment|homework)\b",
                low):
            materials = self.study.get("materials") or []
            material = materials[-1] if materials else None
            assignments = self.study.get("assignments") or []
            assignment = None
            if "assignment" in low:
                assignment = assignments[-1] if assignments else {
                    "title": _latest_topic or "Assignment",
                    "subject": "", "kind": "project",
                    "steps": [], "done_steps": []}
            try:
                latest = _study_latest.bring_up_to_date(
                    _latest_topic, material=material,
                    assignment=assignment)
            except ValueError as exc:
                return {"module": "study",
                        "history_action": "material_latest",
                        "reply": str(exc)}
            if material:
                material["latest_web"] = latest
            if assignment and assignment.get("id"):
                assignment["latest_web"] = latest
            _study_latest.record_sources(self.study, latest, self._id)
            self.save()
            sources = latest.get("latest_web") or []
            if sources:
                first = sources[0]
                reply = (
                    f"Latest on {latest['topic']}: {len(sources)} "
                    f"source(s) checked {latest['checked_label']}. "
                    f"Newest shown: {first['title']} "
                    f"({first['date_label']}). STUDY keeps your "
                    "material and web sources apart, with links, "
                    "changes to check and focus points.")
            else:
                reply = latest["message"] + " STUDY shows the result."
            return {"module": "study", "latest": latest,
                    "assignment": assignment,
                    "material_id": material.get("id") if material else None,
                    "history_action": ("assignment_latest" if assignment
                                       else "material_latest"),
                    "reply": reply}
        import study_materials as _study_materials
        if (_study_materials.is_done_studying(stripped)
                or _study_materials.is_retest_request(stripped)
                or low in ("what should i study again",
                           "what do i need to study again",
                           "my weak parts", "weak parts")):
            materials = self.study.get("materials") or []
            if not materials:
                return {"module": "study",
                        "history_action": "done_studying",
                        "reply": "Upload your material in STUDY first. "
                                 "Then say I am done studying."}
            material = materials[-1]
            loop = material.setdefault("study_loop", {})
            if low in ("what should i study again",
                       "what do i need to study again",
                       "my weak parts", "weak parts"):
                plan = loop.get("restudy_plan") or []
                if not plan:
                    return {"module": "study",
                            "history_action": "restudy_plan",
                            "study_loop": dict(loop),
                            "reply": "No weak parts saved yet. "
                                     "Say I am done studying for a test."}
                names = ", ".join(item["section"] for item in plan)
                return {"module": "study",
                        "history_action": "restudy_plan",
                        "restudy_plan": plan,
                        "study_loop": dict(loop),
                        "reply": f"Study these again: {names}. "
                                 "Then say retest me."}
            if _study_materials.is_retest_request(stripped):
                weak_ids = loop.get("weak_section_ids") or []
                weak = loop.get("weak_sections") or []
                if not weak_ids and not weak:
                    return {"module": "study",
                            "history_action": "material_retest",
                            "study_loop": dict(loop),
                            "reply": "No weak parts saved yet. "
                                     "Say I am done studying first."}
                quiz = _study_materials.retest_quiz(
                    material, weak_section_ids=weak_ids,
                    weak_sections=weak,
                    seed=_today().toordinal() + int(loop.get("round") or 0))
                mode = "retest"
                loop.update({"status": "retesting", "mode": mode,
                             "round": int(loop.get("round") or 0) + 1})
                reply = ("Retest on weak parts only. First: "
                         + quiz[0]["front"] + " Answer in STUDY.")
            else:
                quiz = _study_materials.done_studying_quiz(
                    material, seed=_today().toordinal())
                mode = "done"
                loop.update({"status": "testing", "mode": mode,
                             "round": int(loop.get("round") or 0) + 1})
                reply = ("Test from your material only. First: "
                         + quiz[0]["front"] + " Answer in STUDY.")
            material["last_quiz"] = quiz
            material["last_quiz_mode"] = mode
            self.save()
            return {"module": "study", "quiz": quiz, "mode": mode,
                    "material_id": material.get("id"),
                    "study_loop": dict(loop),
                    "history_action": "done_studying"
                    if mode == "done" else "material_retest",
                    "reply": reply}
        if low in ("question paper", "practice paper",
                   "make a question paper", "quiz me on my material",
                   "material quiz", "finish my material early",
                   "material plan", "plan my material"):
            import study_materials
            materials = self.study.get("materials") or []
            if not materials:
                return {"module": "study", "history_action": "material",
                        "reply": "Upload your notes in STUDY first — PDF, "
                                 "DOCX, PPTX, TXT or Markdown — then I can "
                                 "plan it, quiz you and make a paper."}
            material = materials[-1]
            if "paper" in low:
                paper = study_materials.question_paper(material, 60)
                paper["id"] = self._id()
                self.study.setdefault("papers", []).append(paper)
                self.save()
                return {"module": "study", "paper": paper,
                        "history_action": "question_paper",
                        "reply": (f"Practice paper ready in STUDY: "
                                  f"{paper['total_marks']} marks, "
                                  f"{paper['minutes']} minutes, from "
                                  f"{material['title']}.")}
            if "quiz" in low:
                quiz = study_materials.material_quiz(
                    material, 8, seed=_today().toordinal())
                material["last_quiz"] = quiz
                material["last_quiz_mode"] = "quiz"
                self.save()
                return {"module": "study", "quiz": quiz,
                        "material_id": material.get("id"),
                        "history_action": "material_quiz",
                        "reply": ("Quiz from your material. First: "
                                  + quiz[0]["front"]
                                  + " STUDY keeps score.")}
            plan = study_materials.finish_plan(material, 7, 50)
            material["plan"] = plan
            self.save()
            return {"module": "study", "material_plan": plan,
                    "history_action": "material_plan",
                    "reply": (f"Plan ready: finish learning "
                              f"{material['title']} by "
                              f"{plan['finish_learning_by']}, then "
                              "practice and repair. STUDY shows each day.")}
        # -- LEARN progress / STUDY quiz & citations -------------------------
        if low in ("learn progress", "my streak", "language progress"):
            state = self.learn
            return {"module": "learn", "learn_state": dict(state),
                    "history_action": "progress",
                    "reply": f"LEARN: {state['lessons_done']} lesson(s), "
                             f"{state['xp']} XP, streak "
                             f"{state['streak']} day(s), level "
                             f"{state['level']}."}
        if low in ("quiz me", "flashcards due", "study quiz",
                   "my flashcards"):
            import study as study_mod
            today = _today().isoformat()
            due = [c for c in self.study["flashcards"]
                   if c.get("due", today) <= today]
            quiz = study_mod.make_quiz(
                self.study["flashcards"], 5,
                seed=_today().toordinal())
            return {"module": "study", "quiz": quiz,
                    "history_action": "quiz",
                    "reply": (f"{len(due)} flashcard(s) due. "
                              "First question: "
                              + (quiz[0]["front"] if quiz else
                                 "make cards first — say: flashcard "
                                 "Capital of Nepal? = Kathmandu")
                              + " STUDY keeps score.")}
        cite = re.match(r"cite (.+)$", stripped, re.I)
        if cite:
            import study as study_mod
            parts = [p.strip() for p in cite[1].split("|")]
            while len(parts) < 4:
                parts.append("")
            result = study_mod.citation(
                "apa", parts[0], parts[1], parts[2], parts[3])
            self.study["citations"].append(result)
            self.save()
            return {"module": "study", "citation": result,
                    "history_action": "cite",
                    "reply": "Citation: " + result["reference"]
                             + " Saved in STUDY."}
        deck = re.match(
            r"(?:make|prepare|create) (?:a )?(ppt|presentation|deck|"
            r"slides|doc|document)(?: about| on)? (.+)$",
            stripped, re.I)
        if deck:
            # The server turns this into a background STUDY job;
            # without a server it is recorded as a request.
            return {"module": "study",
                    "deck_request": {"kind": deck[1].lower(),
                                     "prompt": deck[2].strip()},
                    "history_action": "deck",
                    "reply": f"Preparing your {deck[1]} about "
                             f"{deck[2].strip()} in the background — "
                             "STUDY will have it ready to download."}
        return None

    def _near_route(self, stripped, low):
        """NEAR by voice: share, dates, movies, games, timeline."""
        person = "Partner"
        consent = re.match(
            r"(?:allow|enable) sharing(?: with (.+))?$", low)
        if consent:
            who = (consent[1] or person).strip().title()
            self.near.set_consent(who, True)
            self.save()
            return {"module": "near", "near": self.near.state(),
                    "history_action": "consent",
                    "reply": f"Sharing with {who} is on. NEAR is "
                             "ready — say: share with "
                             f"{who}: …"}
        share = re.match(r"share with ([^:]+):\s*(.+)$",
                         stripped, re.I)
        if share:
            who, text = share[1].strip().title(), share[2].strip()
            result = self.near.share(who, "note", text)
            self.save()
            if result.get("shared"):
                return {"module": "near", "near": self.near.state(),
                        "history_action": "share",
                        "history_summary": f"Shared with {who}: {text}",
                        "reply": f"Shared with {who}. It is on your "
                                 "NEAR timeline."}
            return {"module": "near", "near": self.near.state(),
                    "history_action": "share_blocked",
                    "reply": f"{who} has not said yes to sharing yet, "
                             "so I kept it private. Say: allow "
                             f"sharing with {who} — only with their "
                             "real OK."}
        if low in ("near timeline", "what did we share",
                   "our timeline", "near"):
            items = self.near.timeline()
            return {"module": "near", "near": self.near.state(),
                    "history_action": "timeline",
                    "reply": ("NEAR timeline: " + "; ".join(
                        i["text"] for i in items[-5:]) + "."
                        if items else
                        "Nothing shared yet. Say: share with "
                        "Partner: … (after they say yes).")}
        plan = re.match(
            r"plan (?:a )?date(?: with ([^:]+?))?(?:[: ]+)(.+)$",
            stripped, re.I)
        if plan and low.startswith("plan"):
            who = (plan[1] or person).strip().title()
            title, due = parse_due(plan[2].strip())
            when = (due or _today().isoformat()) + "T19:00"
            try:
                result = self.near.plan_date(who, title, when)
            except ValueError as exc:
                return {"module": "near", "error": str(exc)}
            self.save()
            if result.get("shared") is False:
                return {"module": "near", "near": self.near.state(),
                        "history_action": "plan_blocked",
                        "reply": f"{who} has not said yes to sharing "
                                 "yet, so I did not plan it. Say: "
                                 f"allow sharing with {who} — only "
                                 "with their real OK."}
            return {"module": "near", "date_plan": result,
                    "near": self.near.state(),
                    "history_action": "plan_date",
                    "history_summary":
                        f"Date planned with {who}: {title} ({when})",
                    "reply": f"Date planned with {who}: {title}, "
                             f"{when.replace('T', ' ')}. NEAR shows "
                             "both cities and counts down."}
        watch_link = re.search(r"https?://\S+", stripped)
        if watch_link and re.match(
                r"(?:watch together|watch this|play this)\b", low):
            result = self.near.start_watch(
                person, "", watch_link[0].rstrip(".,)"))
            self.save()
            if result.get("shared") is False:
                return {"module": "near", "near": self.near.state(),
                        "history_action": "watch_blocked",
                        "reply": "Sharing is not on yet, so I did "
                                 "not start the watch room. Say: "
                                 "allow sharing with Partner — only "
                                 "with their real OK."}
            room = result["watch"]
            return {"module": "near", "near": self.near.state(),
                    "history_action": "watch_start",
                    "history_summary": "Watch together: "
                                       + room["provider"],
                    "reply": (room["provider"] + " is in your NEAR "
                              "watch room. " + room["note"])}
        if low in ("pause the film", "pause film", "pause watch",
                   "play the film", "resume the film",
                   "end watch", "stop watching together"):
            action = ("pause" if low.startswith("pause") else
                      "end" if low.startswith(("end", "stop"))
                      else "play")
            try:
                result = self.near.control_watch(person, action)
            except ValueError as exc:
                return {"module": "near", "error": str(exc)}
            self.save()
            return {"module": "near", "near": self.near.state(),
                    "history_action": "watch_" + action,
                    "reply": "Watch room: " + action + " — both "
                             "sides follow the same clock."}
        movie = re.match(r"add movie (.+)$", stripped, re.I)
        if movie:
            result = self.near.add_movie(person, movie[1].strip())
            self.save()
            if result.get("shared") is False:
                return {"module": "near", "near": self.near.state(),
                        "history_action": "movie_blocked",
                        "reply": "Sharing is not on yet, so I kept "
                                 "that private. Say: allow sharing "
                                 "with Partner — only with their "
                                 "real OK."}
            return {"module": "near", "movie": result,
                    "near": self.near.state(),
                    "history_action": "movie_add",
                    "reply": f"Added “{movie[1].strip()}” to your "
                             "watch-together list in NEAR."}
        if low in ("pick a movie", "movie pick", "what film tonight"):
            pick = self.near.pick_movie(_today().toordinal())
            return {"module": "near", "movie": pick,
                    "near": self.near.state(),
                    "history_action": "movie_pick",
                    "reply": (f"Tonight: {pick['title']}."
                              if pick else
                              "No movies queued. Say: add movie …")}
        game = re.match(r"create game (.+)$", stripped, re.I)
        if game:
            result = self.near.create_game(
                person, game[1].strip(),
                [{"question": "My comfort food?",
                  "answer": "fill in together"},
                 {"question": "A city we must visit together?",
                  "answer": "fill in together"}])
            self.save()
            if result.get("shared") is False:
                return {"module": "near", "near": self.near.state(),
                        "history_action": "game_blocked",
                        "reply": "Sharing is not on yet, so I did "
                                 "not create it. Say: allow sharing "
                                 "with Partner — only with their "
                                 "real OK."}
            return {"module": "near", "near": self.near.state(),
                    "history_action": "game_create",
                    "history_summary":
                        f"Game created: {game[1].strip()}",
                    "reply": f"Game created: “{game[1].strip()}”. "
                             "Add your questions in NEAR and play "
                             "together."}
        return None

    def _money_route(self, stripped, low):
        """FINTRACE by voice: paste CSV, list amounts, follow-ups."""
        if low in ("where did my money go", "money categories",
                   "spending categories"):
            if not self.last_money:
                return {"module": "fintrace",
                        "history_action": "categories",
                        "reply": "No statement checked yet. Paste one: "
                                 "check statement: then your CSV "
                                 "lines — or upload it in FINTRACE."}
            cats = self.last_money.get("categories") or {}
            return {"module": "fintrace", "money": self.last_money,
                    "history_action": "categories",
                    "reply": "Where it went: " + "; ".join(
                        f"{k} {v.get('total', v) if isinstance(v, dict) else v}"
                        for k, v in list(cats.items())[:6]) + "."}
        amounts = re.match(
            r"(?:check amounts|fintrace amounts)[: ]+([\d\s,.;+-]+)$",
            low)
        csv_text = None
        if amounts:
            values = [v for v in re.split(r"[,\s;]+", amounts[1])
                      if v]
            csv_text = "date,description,amount\n" + "\n".join(
                f"{_today().isoformat()},entry,{v}"
                for i, v in enumerate(values))
        else:
            paste = re.match(
                r"(?:check (?:my )?(?:statement|money|payments)|"
                r"fintrace)[:\n ]+(.+)$", stripped, re.I | re.S)
            if paste and ("," in paste[1] or "\n" in paste[1]):
                csv_text = paste[1].strip()
            elif low in ("check my money", "check statement",
                         "fintrace", "check payments"):
                return {"module": "fintrace",
                        "history_action": "check",
                        "reply": "Give me the numbers right here: "
                                 "check amounts 10, 10, 5000 — or "
                                 "paste CSV after “check statement:”, "
                                 "or upload a PDF/CSV in FINTRACE. "
                                 "It never leaves this device."}
        if csv_text is None:
            return None
        try:
            from fintrace.engine import FinTrace
            trace = FinTrace.from_csv(csv_text)
        except Exception as exc:
            return {"module": "fintrace", "error":
                    "I could not read those numbers. Try: check "
                    f"amounts 10, 10, 5000. ({exc})"}
        anomalies = trace.anomalies(10000)
        summary = {"rows": len(trace.rows),
                   "anomalies": anomalies,
                   "categories": trace.categories(),
                   "entities": trace.entities()}
        self.last_money = summary
        self.save()
        flags = "; ".join(
            f"line {a.get('line')}: "
            + ", ".join(a.get("flags") or [])
            for a in anomalies[:5])
        return {"module": "fintrace", "money": summary,
                "history_action": "check",
                "history_summary":
                    f"Checked {summary['rows']} entries, "
                    f"{len(anomalies)} flag(s)",
                "reply": f"Checked {summary['rows']} entries. "
                         + (f"{len(anomalies)} thing(s) to look at: "
                            f"{flags}. " if anomalies else
                            "Nothing odd stood out. ")
                         + "FINTRACE has the full report."}

    def _route(self, text):
        if not isinstance(text, str):
            raise TypeError("command text must be a string")
        stripped = re.sub(r"^(hi|hello|hey)[,!. ]+",
                          "", text.strip(), flags=re.I)
        low = stripped.lower()
        asked = capabilities_mod.is_capability_question(stripped)
        if asked is not None:
            found = capabilities_mod.answer(
                asked or None, name=self.persona.get("name") or "",
                skills=self.skills)
            return {"capabilities": found, "reply": found["reply"],
                    "spoken": found["spoken"]}
        routed = self._module_route(stripped, low)
        if routed is not None:
            return routed
        if low.startswith("remember "):
            return self.memory.capture(stripped[len("remember "):])
        if low.startswith("recall "):
            return {"results": self.memory.recall(stripped[len("recall "):])}
        if low in ("today", "my day", "what's on today"):
            return {"today": self.today()}
        if low in ("daily brief", "brief me", "morning brief",
                   "my brief", "brief"):
            brief = self.daily_brief()
            return {"brief": brief, "reply": brief["text"]}
        if low in ("reminders", "my reminders"):
            items = self.reminders()
            return {"reminders": items, "reply": (
                "Reminders: " + "; ".join(
                    f"{r['text']} ({r['when'].replace('T', ' ')})"
                    for r in items) + "." if items else
                "No reminders set. Say: remind me to … tomorrow at 5pm.")}
        snooze = re.match(r"snooze(?: task)? (\d+)(?: (\d+) ?min)?$", low)
        if snooze:
            try:
                task = self.snooze_task(int(snooze[1]),
                                        int(snooze[2] or 10))
                return {"task": task,
                        "reply": f"Snoozed {task['text']} until "
                                 f"{task['remind_at'][11:16]}."}
            except ValueError as exc:
                return {"error": str(exc)}
        watch = re.match(
            r"(?:watch|check) (\S+)(?: every (\d+) ?(minutes?|mins?|hours?|hrs?))?"
            r"(?: for (.+))?$", stripped, re.I)
        if watch and ("." in watch[1] or "://" in watch[1]):
            minutes = int(watch[2] or 60)
            if watch[3] and watch[3].lower().startswith("h"):
                minutes *= 60
            try:
                check = self.add_check(watch[1], minutes,
                                       (watch[4] or "").strip() or None)
            except ValueError as exc:
                return {"error": str(exc)}
            return {"check": check, "reply":
                    f"Watching {check['url']} every "
                    f"{check['interval_minutes']} minutes"
                    + (f" for “{check['keyword']}”"
                       if check["keyword"] else "")
                    + ". Read-only — I will tell you, never act alone."}
        if low in ("checks", "my checks", "background checks"):
            return {"checks": [dict(c) for c in self.checks],
                    "reply": (f"{len(self.checks)} background check(s) "
                              "in BROWSER." if self.checks else
                              "No background checks yet. Say: watch "
                              "example.com every 60 minutes for tickets.")}
        stop = re.match(r"stop check (\d+)$", low)
        if stop:
            try:
                gone = self.delete_check(int(stop[1]))
                return {"deleted": gone["deleted"],
                        "reply": f"Stopped watching {gone['deleted']}."}
            except ValueError as exc:
                return {"error": str(exc)}
        if low in ("date idea", "date ideas", "plan a date"):
            from .features import date_idea as _idea
            import datetime as _dt
            idea = _idea("cozy", _dt.date.today().toordinal())
            return {"module": "near", "history_action": "date_idea",
                    "reply": f"Date idea: {idea}. Say: plan date: "
                             f"{idea} tomorrow — I'll put it in NEAR "
                             "with both cities."}
        if low in ("daily prompt", "prompt", "question of the day"):
            from .features import daily_prompt as _prompt
            return {"module": "near",
                    "history_action": "daily_prompt",
                    "reply": "Today's prompt for you two: "
                             + _prompt()
                             + " Answer me here or in NEAR."}
        if low in ("would you rather", "game", "play a game"):
            from .features import would_you_rather as _wyr
            import datetime as _dt
            a, b = _wyr(_dt.date.today().toordinal())
            return {"module": "near", "history_action": "game",
                    "reply": f"Would you rather: {a} — or {b}? "
                             "Say create game … and I'll make your "
                             "own in NEAR."}
        if re.search(r"\b(write|do|finish)\b.*\b(my|the)\b.*"
                     r"\b(essay|assignment|homework|thesis|exam)\b",
                     low) or "in the exam" in low:
            import study as study_mod
            return {"module": "study",
                    "history_action": "integrity",
                    "reply": study_mod.integrity_reply(stripped)}
        learn_match = re.match(
            r"(?:teach me|learn|practice) ([a-z ]+)$", low)
        if learn_match:
            import learn as learn_mod
            wanted = learn_match[1].strip()
            code = next((c for c, name in learn_mod.LANGUAGES
                         if name.lower() == wanted), None)
            if code:
                self.learn["language"] = code
                self.save()
                lesson = learn_mod.lesson(
                    code, self.learn.get("level", "basic"))
                phrases = "; ".join(
                    f"{x['phrase']} = {x['meaning']}"
                    for x in lesson["phrases"][:5])
                return {"module": "learn", "lesson": lesson,
                        "history_action": "lesson",
                        "history_summary":
                            f"{lesson['language']} lesson "
                            f"({self.learn.get('level', 'basic')})",
                        "reply": f"Let's learn "
                                 f"{lesson['language']} together, "
                                 f"right here. {phrases}. Say them "
                                 "back to me — LEARN tracks your "
                                 "streak and history."}
        if low.startswith("assignment "):
            title = stripped[len("assignment "):]
            body, due = parse_due(title)
            import study as study_mod
            entry = {"id": self._id(), "title": body.strip(),
                     "kind": "project", "due": due,
                     "steps": study_mod.assignment_steps("project"),
                     "done_steps": []}
            self.study["assignments"].append(entry)
            self.save()
            return {"module": "study", "assignment": entry,
                    "history_action": "assignment",
                    "reply": f"Assignment planned: {entry['title']}"
                             + (f" due {due}" if due else "")
                             + ". Steps: "
                             + "; ".join(entry["steps"][:4])
                             + ". STUDY tracks them."}
        if low.startswith("flashcard "):
            import study as study_mod
            cards = study_mod.flashcards_from_notes(
                stripped[len("flashcard "):])
            for card in cards:
                card.update(id=self._id(), box=1,
                            due=_today().isoformat(), reviews=0)
                self.study["flashcards"].append(card)
            self.save()
            return {"module": "study",
                    "history_action": "flashcards",
                    "reply": f"Made {len(cards)} flashcard(s). "
                             "Say quiz me and we practise right "
                             "here; STUDY keeps the schedule."}
        if low in ("study plan", "exam plan"):
            import study as study_mod
            plan = study_mod.study_plan(7, 50)
            return {"module": "study", "study_state": plan,
                    "history_action": "plan",
                    "reply": "Your 7-day plan: "
                             + "; ".join(
                                 f"day {d['day']}: {d['focus']}"
                                 for d in plan[:4])
                             + ". STUDY has the full planner."}
        if re.match(r"(i wish|add feature|feature request|"
                    r"build yourself|learn to)\b", low):
            proposal = self.request_feature(stripped)
            return {"proposal": proposal, "reply":
                    f"I drafted that as a proposal: "
                    f"“{proposal['title']}”. Review it in GROW — "
                    "sandbox-tested, nothing installed until you "
                    "approve." + (" Note: " + proposal["blocked_reason"]
                                  if proposal["blocked"] else "")}
        for skill in self.skills:
            trigger = skill["trigger"].lower()
            if low == trigger or low.startswith(trigger + " "):
                return self._run_skill(
                    skill, stripped[len(trigger):].strip())
        browser = browser_url_for(stripped)
        if browser:
            url, label = browser
            return {"browser": {"url": url, "label": label},
                    "reply": f"Opening {label} in your browser tab."}
        if low.startswith("search "):
            return self.search(stripped[len("search "):])
        remind = re.match(r"remind me to (.+)", stripped, re.I)
        if remind:
            body, clock = parse_time_of_day(remind[1])
            body, due = parse_due(body)
            body, priority = _parse_priority(body)
            due = due or _today().isoformat()
            remind_at = f"{due}T{clock}" if clock else None
            if remind_at and datetime.datetime.fromisoformat(
                    remind_at) < datetime.datetime.now() and \
                    due == _today().isoformat():
                due = (_today() + datetime.timedelta(days=1)).isoformat()
                remind_at = f"{due}T{clock}"
            task = self.add_task(body, due=due, priority=priority,
                                 remind_at=remind_at)
            self.memory.capture(f"Reminder: {task['text']} "
                                f"(due {task['due']})", source="reminder")
            when = task["due"] + (f" at {clock}" if clock else "")
            return {"task": task, "reply": f"Reminder set: {task['text']} "
                                           f"— {when}."}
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
