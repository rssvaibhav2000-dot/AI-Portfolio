"""AANVI: local-first personal agent core.

Rule-based router over GLANCE memory, tasks, lists, an approval ledger
and negotiation flags. No LLM is bundled; language detection is a small
keyword heuristic for English/Telugu/Hindi/Nepali/German roman text.
Consequential actions are only recorded in the ledger with an
``approval_required`` status unless explicitly approved -- this code
never sends, pays or deletes anything itself.
"""

import math
import re

from glance.store import MemoryStore

from .features import Near, worldlens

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

_HELP = ("Noted. Ask me to remember, recall, add a task, add to a list, "
         "translate, request an action, or check a negotiation.")


class Aanvi:
    """Agent with GLANCE memory, tasks/lists and an approval ledger."""

    def __init__(self, db=":memory:"):
        self.memory = MemoryStore(db)
        self.tasks = []
        self.lists = {}
        self.ledger = []
        self.near = Near()

    def close(self):
        self.memory.close()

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

    def request_action(self, action, amount=0, approved=False):
        """Record an action in the approval ledger; never executes it."""
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if (isinstance(amount, bool)
                or not isinstance(amount, (int, float))
                or not math.isfinite(amount) or amount < 0):
            raise ValueError("amount must be a non-negative number")
        entry = {
            "action": action.strip(),
            "amount": amount,
            "status": "approved" if approved or amount == 0
                      else "approval_required",
        }
        self.ledger.append(entry)
        return dict(entry)

    def command(self, text):
        if not isinstance(text, str):
            raise TypeError("command text must be a string")
        stripped = text.strip()
        low = stripped.lower()
        if low.startswith("remember "):
            return self.memory.capture(stripped[len("remember "):])
        if low.startswith("recall "):
            return {"results": self.memory.recall(stripped[len("recall "):])}
        if low.startswith("add task "):
            self.tasks.append(stripped[len("add task "):].strip())
            return {"tasks": list(self.tasks)}
        if low == "tasks":
            return {"tasks": list(self.tasks)}
        if low.startswith("add ") and " to " in low:
            parts = re.split(r"\s+to\s+", stripped[len("add "):],
                             maxsplit=1, flags=re.I)
            item, list_name = parts if len(parts) == 2 else ("", "")
            if not item.strip() or not list_name.strip():
                return {"error": "usage: add <item> to <list>"}
            self.lists.setdefault(list_name.strip(), []).append(item.strip())
            return {"lists": {name: list(items)
                              for name, items in self.lists.items()}}
        if low == "lists":
            return {"lists": {name: list(items)
                              for name, items in self.lists.items()}}
        if low.startswith("request "):
            return self._request_command(stripped[len("request "):])
        if low == "ledger":
            return {"ledger": [dict(entry) for entry in self.ledger]}
        if "negotiate" in low or "discount" in low:
            return {"flags": self.negotiate_flags(stripped),
                    "move": "Ask for it in writing, then pause."}
        if low.startswith("translate "):
            return {"glossary": worldlens(stripped[len("translate "):])}
        return {"language": self.detect_language(stripped), "reply": _HELP}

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
