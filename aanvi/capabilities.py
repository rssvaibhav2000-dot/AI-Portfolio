"""Aanvi knows what she can do -- one registry, every surface.

This is the single source of truth for "what can you do?". The chat
router, the live voice conversation, the capability cards in the UI,
the optional brain's system prompt and docs/WHAT-AANVI-CAN-DO.md all
read from here, so she can never promise a feature in one place that
does not exist in another. Every entry names what it does, a plain
example the user can say or tap, and its honest limit. If a feature
ships, add it here; if it does not exist, it must not appear here.
"""

import re

# Order = the order of the tabs in the UI. Keep them in step:
# tests/test_capabilities.py fails if a tab has no entry here.
MODULES = [
    {
        "id": "today", "name": "TODAY", "tag": "your day at a glance",
        "summary": "Your day, reminders and brief on one screen.",
        "can": [
            "Daily brief and reminders",
            "Tasks, search and bills due",
            "Install like an app",
        ],
        "examples": ["daily brief",
                     "remind me to call mum tomorrow at 5pm",
                     "today"],
        "limits": [
            "Reminders need Aanvi open or always on hosting.",
        ],
    },
    {
        "id": "aanvi", "name": "AANVI", "tag": "your assistant",
        "summary": "Talk or type. She acts and learns how you like things.",
        "can": [
            "Live voice and typed commands",
            "Memory, tasks, lists and approvals",
            "Every module through her",
            "History for each module",
            "Siri shortcut and Google open command",
        ],
        "examples": ["what can you do?",
                     "remember Berlin train platform nine",
                     "teach me Spanish",
                     "compare prices: Shop A 100 + 5 shipping, "
                     "Shop B 90 + 20 shipping",
                     "history in near"],
        "limits": [
            "No brain means warm rule based replies.",
            "Important actions wait for your OK.",
            "Speech may use browser servers while you talk.",
            "Siri and Google open Aanvi, not full chat.",
        ],
    },
    {
        "id": "browser", "name": "BROWSER", "tag": "the web, inside Aanvi",
        "summary": "Browse here. She can watch public pages for you.",
        "can": [
            "Open and search by voice",
            "Saved and recent pages",
            "Scheduled page checks",
        ],
        "examples": ["open youtube.com",
                     "search web for Berlin trains",
                     "watch example.com every 60 minutes for tickets"],
        "limits": [
            "Read only. No login, forms, buying or booking.",
            "Login pages may read empty.",
            "Checks sleep with her server.",
        ],
    },
    {
        "id": "glance", "name": "GLANCE", "tag": "your memory",
        "summary": "Save what matters. Find it in your own words.",
        "can": [
            "Capture and recall memories",
            "Pin, forget, download and import",
            "Summaries and conflict checks",
            "Source switches",
        ],
        "examples": ["remember passport renewal on Friday",
                     "recall passport"],
        "limits": [
            "Recall uses your saved words only.",
        ],
    },
    {
        "id": "near", "name": "NEAR", "tag": "share with someone close",
        "summary": "Dates, films and games together, consent first.",
        "can": [
            "Plan dates in both cities",
            "Watch together with synced play.",
            "See each other while you watch",
            "Daily prompt and games",
            "Invite your partner by link",
        ],
        "examples": ["date idea", "daily prompt", "would you rather",
                     "watch together https://youtu.be/…"],
        "limits": [
            "Nothing is shared until consent is on.",
            "Invite links work once for 7 days.",
            "OTT apps sync by countdown in your own apps.",
            "Camera needs both taps. Nothing records.",
        ],
    },
    {
        "id": "fintrace", "name": "FINTRACE", "tag": "check your money",
        "summary": "Check statements and bills due. You approve payment.",
        "can": [
            "Upload PDF or CSV statements",
            "Flag repeats and unusual entries",
            "Totals by person and category",
            "Bills from Gmail or your words",
            "Bank handoff after approval",
        ],
        "examples": ["I owe City Power €84.20 due tomorrow",
                     "due payments", "approve payment 1",
                     "Upload your statement in FINTRACE"],
        "limits": [
            "Scans cannot be read yet.",
            "Flags are prompts, not proof.",
            "She never links your bank or moves money.",
            "Check Gmail bills against the invoice.",
        ],
    },
    {
        "id": "worldlens", "name": "WORLDLENS",
        "tag": "understand foreign words",
        "summary": "Plain meanings for foreign words.",
        "can": [
            "Everyday word meanings",
            "Your own saved glossary",
        ],
        "examples": ["translate Bahnhof Ausgang Rechnung"],
        "limits": [
            "Glossary only. Use DeepL or a brain for sentences.",
        ],
    },
    {
        "id": "buywise", "name": "BUYWISE", "tag": "compare true prices",
        "summary": "Find the best delivered price.",
        "can": [
            "Search shops and compare links",
            "Rank by price plus delivery",
            "Compare offers you already have",
        ],
        "examples": ["find best price for wireless earbuds",
                     "compare prices: Shop A 100 + 5 shipping, "
                     "Shop B 90 + 20 shipping"],
        "limits": [
            "Prices can change. Check before paying.",
            "She never buys for you.",
        ],
    },
    {
        "id": "overlay", "name": "OVERLAY",
        "tag": "simple cards, at a glance",
        "summary": "One clear card with only what matters.",
        "can": [
            "Card from your real day",
            "Write your own lines",
            "Copy as plain text",
        ],
        "examples": ["Fill the card from my day in OVERLAY"],
        "limits": [
            "Glasses are a future plan.",
        ],
    },
    {
        "id": "apps", "name": "APPS", "tag": "connect your other apps",
        "summary": "Connect your apps. She reads only.",
        "can": [
            "Mail, calendar, files and meetings",
            "Plain setup for each app",
            "Disconnect deletes your key",
        ],
        "examples": ["Connect Gmail in APPS, then: show my recent mail"],
        "limits": [
            "Nothing is sent, posted, paid or deleted.",
            "Some apps need one time setup or review.",
        ],
    },
    {
        "id": "learn", "name": "LEARN", "tag": "any language, talk and learn",
        "summary": "Learn any language by talking.",
        "can": [
            "Basic to expert lessons",
            "Listen, repeat and roleplay",
            "Words flow into flashcards",
        ],
        "examples": ["teach me German", "practice Spanish"],
        "limits": [
            "Phrase packs work offline. A brain adds depth.",
            "Practice partner, not a certified exam.",
        ],
    },
    {
        "id": "study", "name": "STUDY",
        "tag": "student, research, professor",
        "summary": "Plans, quizzes, papers and latest web sources.",
        "can": [
            "Upload notes for a finish early plan",
            "Say I am done studying for a test",
            "Weak parts named with a study again plan",
            "Retest weak parts until strong",
            "Latest web sources beside your material",
            "Assignment outline with dated citations",
            "Quizzes and question papers",
            "Assignments, flashcards and citations",
            "Planner, calendar and Meet links",
            "Slides and docs in the background",
            "Language progress beside study",
        ],
        "examples": ["I am done studying", "retest me",
                     "bring me up to date",
                     "latest sources for my assignment",
                     "quiz me on my material", "make a question paper",
                     "how am I learning", "study plan"],
        "limits": [
            "She will not write work to submit as yours.",
            "Web snippets are leads. Check each source.",
            "Tests use readable text from your material only.",
            "Scans need OCR.",
        ],
    },
    {
        "id": "grow", "name": "GROW", "tag": "she grows with you",
        "summary": "Ask for a feature. Approve it before it installs.",
        "can": [
            "Wish to proposal",
            "Safe recipes only",
            "Suggestions from what she knows",
        ],
        "examples": ["I wish you could track water glasses"],
        "limits": [
            "Login, payment and sending stay blocked.",
        ],
    },
    {
        "id": "profile", "name": "PROFILE", "tag": "your account",
        "summary": "Your private space, brain and portable data.",
        "can": [
            "Create your profile first",
            "Connect a brain or local helper",
            "Move data between devices",
            "See or erase what she learned",
            "Free always on route",
        ],
        "examples": ["Connect a brain in PROFILE, then Ask smarter"],
        "limits": [
            "API billing is separate from subscriptions.",
            "Keys and passwords stay on this device.",
        ],
    },
]

_ALIASES = {
    "today": ("today", "home", "daily brief", "reminders"),
    "aanvi": ("aanvi", "assistant", "voice", "talk"),
    "browser": ("browser", "web", "internet", "background checks"),
    "glance": ("glance", "memory", "memories"),
    "near": ("near", "long distance", "long distance", "partner",
             "couple"),
    "fintrace": ("fintrace", "money", "bank", "statement", "finance"),
    "worldlens": ("worldlens", "glossary", "translate", "words"),
    "buywise": ("buywise", "prices", "shopping", "offers"),
    "overlay": ("overlay", "cards", "glasses"),
    "apps": ("apps", "connectors", "gmail", "calendar", "notion"),
    "learn": ("learn", "language", "languages"),
    "study": ("study", "student", "students", "research", "professor",
              "assignments", "flashcards"),
    "grow": ("grow", "auto expand", "auto-expand", "new features",
             "skills"),
    "profile": ("profile", "account", "brain", "brains", "claude",
                "chatgpt", "gemini", "settings"),
}

_ASK = re.compile(
    r"^(?:please )?(?:"
    r"what (?:all )?can you do|what do you do|what are you capable of|"
    r"what are your (?:features|capabilities|abilities)|"
    r"show (?:me )?(?:your )?(?:features|capabilities|abilities)|"
    r"list (?:your )?(?:features|capabilities|abilities)|"
    r"your (?:features|capabilities|abilities)|"
    r"capabilities|features|help|menu|"
    r"what can aanvi do|tell me everything you can do|"
    r"how can you help(?: me)?"
    r")[?.! ]*$", re.I)
_ASK_MODULE = re.compile(
    r"^what can (?:you do (?:in|with)|the )?(.+?)(?: do)?[?.! ]*$", re.I)


def find_module(query):
    """Match a module by id, name or plain alias; None if unknown."""
    if not query:
        return None
    needle = re.sub(r"[^a-z0-9 -]", "", str(query).lower()).strip()
    for module in MODULES:
        names = (module["id"], module["name"].lower()) + \
            _ALIASES.get(module["id"], ())
        if needle in names:
            return module
    return None


def is_capability_question(text):
    """Return the module asked about, '' for everything, None if not."""
    if not isinstance(text, str):
        return None
    stripped = re.sub(r"^(hi|hello|hey)[,!. ]+", "", text.strip(),
                      flags=re.I)
    if _ASK.match(stripped):
        return ""
    match = _ASK_MODULE.match(stripped)
    if match:
        module = find_module(match[1])
        if module:
            return module["id"]
    return None


def _public(module):
    return {key: (list(value) if isinstance(value, list) else value)
            for key, value in module.items()}


def answer(module_id=None, name="", skills=None):
    """The full, honest answer to 'what can you do?'.

    ``reply`` spells everything out in plain words; ``spoken`` is the
    same map in sentences short enough to say aloud; ``modules`` is
    the structured registry for cards. Installed GROW skills are
    listed too, because they are part of what she can do now.
    """
    if module_id:
        module = find_module(module_id)
        if module is None:
            raise ValueError(f"no module {module_id!r}")
        modules = [module]
    else:
        modules = MODULES
    hello = f"{name}, here" if name else "Here"
    if len(modules) == 1:
        module = modules[0]
        intro = (f"{hello} is {module['name']}, {module['tag']}. "
                 f"{module['summary']}")
    else:
        intro = (f"{hello} is everything I can do, in plain words. "
                 "I am yours, I learn how you like things, and "
                 "nothing important happens without your OK.")
    lines = [intro]
    spoken = [intro]
    for module in modules:
        lines.append(f"\n{module['name']}: {module['tag']}")
        lines.extend(f"• {item}" for item in module["can"])
        lines.append("Try: " + " · ".join(
            f"“{example}”" for example in module["examples"]))
        lines.extend(f"Honest limit: {limit}"
                     for limit in module["limits"])
        spoken.append(f"{module['name']}: {module['summary']}")
    skill_lines = []
    for skill in skills or []:
        skill_lines.append(
            f"• {skill.get('title', 'Your skill')}: say "
            f"“{skill.get('trigger', '')} …” (installed by you in GROW)")
    if skill_lines and not module_id:
        lines.append("\nYOUR SKILLS: installed by you")
        lines.extend(skill_lines)
        spoken.append("Plus the skills you installed yourself in GROW.")
    closing = "Ask about one part, or just say an example."
    lines.append("\n" + closing)
    spoken.append(closing)
    return {
        "title": "What Aanvi can do",
        "intro": intro,
        "modules": [_public(module) for module in modules],
        "skills": [dict(skill) for skill in (skills or [])],
        "reply": "\n".join(lines),
        "spoken": " ".join(spoken),
    }


def prompt_index():
    """One compact line per module for a connected brain's prompt."""
    return " ".join(
        f"{module['name']} ({module['tag']}): {module['summary']}"
        for module in MODULES)
