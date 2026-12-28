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
        "summary": "Your whole day on one screen, talk-first: tap Talk, "
                   "speak, and reminders, memories, lists and your daily "
                   "brief happen while you talk.",
        "can": [
            "Daily brief: overdue, due today, coming up, reminders, "
            "things waiting for your OK, pinned memories, flashcards due",
            "Timed reminders with snooze, and phone notifications while "
            "Aanvi is open",
            "Tasks with due dates and importance, ticked off or deleted",
            "Search everything: memories, tasks, lists, shared notes, "
            "approvals, your words, background checks",
            "Due-payments dashboard: bills spotted in Gmail or told "
            "to Aanvi, with totals and overdue flags; approve one "
            "and she prepares your bank handoff sheet",
            "Install on your home screen like an app (one tap on "
            "Android; Share, Add to Home Screen on iPhone)",
        ],
        "examples": ["daily brief",
                     "remind me to call mum tomorrow at 5pm",
                     "today"],
        "limits": [
            "A closed phone app cannot wake itself; reminders nudge "
            "while Aanvi is open, or from an always-on free host",
        ],
    },
    {
        "id": "aanvi", "name": "AANVI", "tag": "your assistant",
        "summary": "Talk or type in plain words and she acts: remembers, "
                   "reminds, lists, searches, and learns how you like "
                   "things, warmly, from day one.",
        "can": [
            "Live voice conversation: tap Start talking, speak, she "
            "answers aloud with feeling in her voice and does the "
            "action, then keeps listening until you say stop",
            "Remember and recall anything; tasks, lists and approvals "
            "that wait for your OK before anything important happens",
            "Learns your name, tone, answer length, language mix and "
            "interests; you can see, edit or erase what she learned",
            "Negotiation check: paste a quote and she flags pressure, "
            "vague terms and changed prices",
            "Ask smarter: a fuller answer from a connected brain or a "
            "free local helper, grounded in what she remembers",
            "Works offline: words queue safely and sync when you return",
            "Every module through her, no screen-switching: teach me "
            "Spanish, compare prices, check amounts, share with "
            "Partner, show my mail, quiz me — she does it in that "
            "module and it lands in that module's history",
            "One history per module: what she did there for you and "
            "what you did on its screen, side by side, newest first; "
            "ask history in near (or any module)",
        ],
        "examples": ["what can you do?",
                     "remember Berlin train platform nine",
                     "teach me Spanish",
                     "compare prices: Shop A 100 + 5 shipping, "
                     "Shop B 90 + 20 shipping",
                     "history in near"],
        "limits": [
            "Without a connected brain or local helper her replies are "
            "warm but rule-based, not a large language model",
            "She never sends, pays, books or deletes on her own; those "
            "wait in the approval ledger for your OK",
            "Speech recognition may use your browser maker's servers, "
            "only while you tap Speak or Start talking",
        ],
    },
    {
        "id": "browser", "name": "BROWSER", "tag": "the web, inside Aanvi",
        "summary": "The web without leaving Aanvi, plus background checks: "
                   "she watches a public page alone and tells you when "
                   "something appears.",
        "can": [
            "Open sites and search by voice: open youtube.com, "
            "search web for trains",
            "Back, forward, saved and recent pages; remember a page "
            "into GLANCE",
            "Background checks on a schedule, read-only: findings land "
            "in your daily brief and approval ledger",
        ],
        "examples": ["open youtube.com",
                     "search web for Berlin trains",
                     "watch example.com every 60 minutes for tickets"],
        "limits": [
            "Read-only rails: she never logs in, fills forms, solves "
            "CAPTCHAs, buys or books alone",
            "Pages that need JavaScript or a login may read as empty; "
            "she says so instead of guessing",
            "Checks run where her server runs: a sleeping Mac or closed "
            "phone app means they sleep too, then catch up",
        ],
    },
    {
        "id": "glance", "name": "GLANCE", "tag": "your memory",
        "summary": "Your memory layer: save what matters, find it later "
                   "in your own words, and stay in control of every "
                   "memory.",
        "can": [
            "Capture memories with source and tags; recall by meaning, "
            "not exact wording",
            "Browse, pin and forget memories; download them and bring "
            "them back in",
            "Summarise long text; check for memories that conflict",
            "Per-source switches: switch a source off and its memories "
            "vanish from recall, conflicts and export",
        ],
        "examples": ["remember passport renewal on Friday",
                     "recall passport"],
        "limits": [
            "Recall matches meaning from your saved words; it is not "
            "the open internet and invents nothing",
        ],
    },
    {
        "id": "near", "name": "NEAR", "tag": "share with someone close",
        "summary": "Long-distance, together: plan dates in both cities, "
                   "watch films, play and create games, and answer a "
                   "daily prompt, consent first.",
        "can": [
            "Plan dates with both cities' times, a countdown and a "
            "reminder",
            "Watch together: YouTube plays inside NEAR in sync; "
            "Netflix/Prime/Hotstar and other OTT sync by shared "
            "countdown + room clock in your own apps (they block "
            "embedding, so Aanvi never fakes controlling them)",
            "Watch-together queue: add films, vote, tonight's pick",
            "Daily prompt both answer, would-you-rather, word chain, "
            "and create-your-own quiz games with scores",
            "Shared notes and memories, only after the other person "
            "says yes",
            "Invite your partner with a link: they open it, make "
            "their own profile, tap Join, and you share this NEAR",
        ],
        "examples": ["date idea", "daily prompt", "would you rather",
                     "watch together https://youtu.be/…"],
        "limits": [
            "Nothing is shared until consent is on; no location, no "
            "surveillance, ever",
            "Invite links work once, for 7 days, on this Aanvi "
            "address; either side can end sharing anytime",
            "Some YouTube videos disable embedding; OTT players "
            "cannot be embedded or controlled from Aanvi at all "
            "-- the room clock is the honest workaround, and "
            "each person uses their own account",
        ],
    },
    {
        "id": "fintrace", "name": "FINTRACE", "tag": "check your money",
        "summary": "A second pair of eyes on your money: upload a bank "
                   "statement and she points out entries worth checking; "
                   "bills due from Gmail or your own words wait on "
                   "TODAY for your approval.",
        "can": [
            "Upload a PDF bank statement or CSV ledger, drag-and-drop; "
            "the file never leaves this device",
            "Flags the same payment twice, very large amounts, "
            "suspiciously round numbers and weekend entries",
            "Where the money went, by person and category; totals that "
            "reconcile against the balance you expect",
            "An extra check on whether the numbers look natural, and a "
            "report you can save",
            "Due payments: scan Gmail (read-only, APPS) for bills, "
            "paste a bill, or tell her — I owe City Power €84.20 "
            "due tomorrow — and it lands on the TODAY dashboard",
            "Approve a due payment and she prepares a bank handoff "
            "sheet to check and type into your own bank app; then "
            "you mark it paid here",
        ],
        "examples": ["I owe City Power €84.20 due tomorrow",
                     "due payments", "approve payment 1",
                     "Upload your statement in FINTRACE"],
        "limits": [
            "Scanned paper statements cannot be read yet; use the PDF "
            "your bank app downloads",
            "Flags are prompts to check, not proof of wrongdoing",
            "She never links your bank, stores bank credentials, "
            "cards or a full IBAN, or moves money: approving only "
            "prepares the handoff, you confirm in your bank with "
            "your PIN/fingerprint. Real bank linking needs a "
            "licensed provider and its own security review",
            "A bill spotted in Gmail is a candidate, not proof: "
            "always check it against the invoice before paying",
        ],
    },
    {
        "id": "worldlens", "name": "WORLDLENS",
        "tag": "understand foreign words",
        "summary": "Plain meanings for foreign words, plus your own "
                   "glossary that she remembers for you.",
        "can": [
            "Look up everyday words, starting with German life words",
            "Add your own words and meanings; they are saved and shown "
            "back",
        ],
        "examples": ["translate Bahnhof Ausgang Rechnung"],
        "limits": [
            "A glossary, not full translation; connect DeepL in APPS "
            "or a brain in PROFILE for sentences",
        ],
    },
    {
        "id": "buywise", "name": "BUYWISE", "tag": "compare true prices",
        "summary": "Text what you want to buy; she searches shops, "
                   "lines up links and prices, and ranks by what "
                   "you really pay, delivery included.",
        "can": [
            "Search shops for a product you name and rank real "
            "offers by delivered total, with the shop link for each",
            "Rank offers you already have by delivered total and "
            "per-unit price; see how much the best saves",
        ],
        "examples": ["find best price for wireless earbuds",
                     "compare prices: Shop A 100 + 5 shipping, "
                     "Shop B 90 + 20 shipping"],
        "limits": [
            "Prices come from search results and can change; "
            "delivery counts only when stated, and she never "
            "buys anything for you",
        ],
    },
    {
        "id": "overlay", "name": "OVERLAY",
        "tag": "simple cards, at a glance",
        "summary": "One clear card with only what matters right now, "
                   "ready to copy anywhere.",
        "can": [
            "Build a glanceable card from your real day, or write your "
            "own lines",
            "Copy the card as plain text for any other app",
        ],
        "examples": ["Fill the card from my day in OVERLAY"],
        "limits": [
            "Glasses display is a future plan, not a feature yet; "
            "today the card lives on screen and in your clipboard",
        ],
    },
    {
        "id": "apps", "name": "APPS", "tag": "connect your other apps",
        "summary": "Connect Gmail, Calendar, Drive, Docs, Outlook, "
                   "Notion, GitHub, Canva, Zoom, Instagram, Facebook, "
                   "Tailscale, DeepL, Gumroad, ChatGPT, or any app with "
                   "a key: tap Connect, sign in, done.",
        "can": [
            "Read a little of each connected app for you: recent mail, "
            "what is coming up, your files, designs and meetings",
            "Plain-words setup wizard for every app, with a direct "
            "button to that app's own setup page",
            "Disconnect deletes your key from this device at once",
        ],
        "examples": ["Connect Gmail in APPS, then: show my recent mail"],
        "limits": [
            "Read-only: nothing is sent, posted, paid or deleted "
            "through any connector",
            "Sign-in apps need a one-time, roughly three-minute free "
            "app setup in that service; after that, Connect is one tap",
            "Some apps need their maker's review or a business account "
            "before they work beyond your own account",
        ],
    },
    {
        "id": "learn", "name": "LEARN", "tag": "any language, talk and learn",
        "summary": "Learn any language from basic to expert, taught by "
                   "talking: listen, repeat, answer out loud, and get "
                   "corrected gently.",
        "can": [
            "28 languages, basic to expert (A1 to C2), with placement, "
            "streak and XP",
            "Hear it, repeat it with a microphone check, roleplays for "
            "cafe, work, doctor and debate",
            "New words flow into STUDY flashcards so they stick",
        ],
        "examples": ["teach me German", "practice Spanish"],
        "limits": [
            "Built-in phrase packs cover major languages offline; a "
            "connected brain makes any language rich",
            "A practice partner, not a certified exam",
        ],
    },
    {
        "id": "study", "name": "STUDY",
        "tag": "student, research, professor",
        "summary": "For students, self-learners, research assistants and "
                   "professors: upload your material for a finish-early "
                   "plan, quizzes and question papers, plus assignments, "
                   "flashcards, honest citations and a planner.",
        "can": [
            "Upload PDF/DOCX/PPTX/TXT/Markdown material; get a dated "
            "finish-early plan with practice and repair days",
            "Quizzes and timed question papers built only from your "
            "uploaded material, with weak-section repair",
            "See language-learning progress beside study: level, streak, "
            "XP, words, flashcards due and the next step",
            "Break assignments into steps with due dates; self-prep "
            "plans for exams",
            "Flashcards that return when you need them, and a quiz "
            "mode built from them",
            "Citations in APA, MLA, Chicago and Harvard from a source "
            "log that never invents details",
            "Planner with week agenda, calendar export and Google "
            "Calendar links, Meet join, synced to reminders and brief",
            "Presentations and docs prepared in the background from a "
            "prompt, downloadable as PPTX, DOCX or Markdown",
            "Lesson plans and rubrics for teaching",
        ],
        "examples": ["quiz me on my material", "make a question paper",
                     "how am I learning", "study plan"],
        "limits": [
            "She helps you learn; she will not write work to submit as "
            "your own, invent a source, or help in a live exam",
            "Background decks are brain-enhanced when a brain is "
            "connected, template otherwise, and labelled either way",
            "Material questions use only text Aanvi can read; scanned "
            "PDFs need OCR, which is not bundled",
        ],
    },
    {
        "id": "grow", "name": "GROW", "tag": "she grows with you",
        "summary": "Missing a feature? Ask for it. She drafts it, "
                   "sandbox-tests it without touching your data, and "
                   "installs nothing until you review and approve.",
        "can": [
            "Turn a wish into a proposal for any part of Aanvi, with "
            "permissions in plain words",
            "Installed skills are safe recipes using her existing "
            "engine, never code she wrote and runs alone",
            "Suggestions grow from what she has learned about you; "
            "uninstall any skill anytime",
        ],
        "examples": ["I wish you could track water glasses"],
        "limits": [
            "Anything needing login, payment or sending is blocked for "
            "auto-install and explained, not faked",
        ],
    },
    {
        "id": "profile", "name": "PROFILE", "tag": "your account",
        "summary": "Make her yours: your own private space, smarter "
                   "answers if you want them, and everything portable to "
                   "every device you own.",
        "can": [
            "First open asks you to create your profile (or log in) "
            "before the homepage — your own memory, tasks and NEAR, "
            "separate from everyone else; guest is an explicit choice, "
            "and its space is shared on that Aanvi",
            "Connect a brain behind Aanvi: Claude, ChatGPT, Gemini, "
            "Groq or OpenRouter with your own key, memory-sharing "
            "toggle, cost per ask and a daily cap",
            "Or a free local helper (Ollama or LM Studio) that never "
            "leaves this device",
            "Take your data with you: one file moves your whole Aanvi "
            "to another device, merging without wiping",
            "How Aanvi knows you: see, edit or erase everything she "
            "learned; voice picker; larger text and high contrast",
            "Free always-on route so she works while your Mac sleeps, "
            "with honest free-tier limits",
        ],
        "examples": ["Connect a brain in PROFILE, then Ask smarter"],
        "limits": [
            "Brain API billing is separate from ChatGPT Plus, Claude "
            "Pro or Gemini Advanced; free routes and local stay free",
            "Keys and passwords stay on this device and are never "
            "shown back",
        ],
    },
]

_ALIASES = {
    "today": ("today", "home", "daily brief", "reminders"),
    "aanvi": ("aanvi", "assistant", "voice", "talk"),
    "browser": ("browser", "web", "internet", "background checks"),
    "glance": ("glance", "memory", "memories"),
    "near": ("near", "long distance", "long-distance", "partner",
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
        lines.append(f"\n{module['name']} — {module['tag']}")
        lines.extend(f"• {item}" for item in module["can"])
        lines.append("Try: " + " · ".join(
            f"“{example}”" for example in module["examples"]))
        lines.extend(f"Honest limit: {limit}"
                     for limit in module["limits"])
        spoken.append(f"{module['name']}: {module['summary']}")
    skill_lines = []
    for skill in skills or []:
        skill_lines.append(
            f"• {skill.get('title', 'Your skill')} — say "
            f"“{skill.get('trigger', '')} …” (installed by you in GROW)")
    if skill_lines and not module_id:
        lines.append("\nYOUR SKILLS — installed by you")
        lines.extend(skill_lines)
        spoken.append("Plus the skills you installed yourself in GROW.")
    closing = ("Ask me about any one of them, like “what can STUDY "
               "do?”, or just say the example and I will do it — "
               "no need to switch screens. Whatever I do lands in "
               "that module's history, next to what you did there "
               "yourself.")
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
