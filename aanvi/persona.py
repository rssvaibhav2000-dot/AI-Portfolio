"""Personal, warm learning layer for AANVI.

Not a generic chatbot skin: Aanvi keeps a transparent, per-user
profile of what she has learned (name, tone, answer length, language
mix, interests, how often you talk), adapts every reply to it, and
lets the user see, change or erase it at any time. Learning is
explicit-first ("call me…", "keep answers short", "be playful") plus
gentle topic counting from what the user already saved. Nothing is
inferred about sensitive traits, nothing leaves the device, and the
profile travels inside the sync bundle.

Emotion: a small lexicon maps the user's words and Aanvi's reply to
a feeling (joyful, calm, tired, sad, stressed, excited, grateful,
warm) and to voice delivery (rate, pitch, pauses) so browser speech
sounds human instead of flat. It is a delivery aid, not a claim that
the software feels anything.
"""

import datetime
import re

from . import capabilities as _capabilities

TONES = ("warm", "playful", "calm", "direct")
LENGTHS = ("short", "normal", "detailed")

_EMOTIONS = {
    "joyful": (r"\b(happy|great|awesome|amazing|wonderful|love it|yay|"
               r"fantastic|brilliant)\b|😄|😊|🥳"),
    "excited": (r"\b(excited|can't wait|cant wait|finally|let's go|"
                r"lets go|wow)\b|!{2,}|🚀|🎉"),
    "grateful": r"\b(thank|thanks|grateful|appreciate)\b|🙏|❤️",
    "tired": r"\b(tired|exhausted|sleepy|no energy|drained|long day)\b|😴",
    "sad": (r"\b(sad|down|lonely|miss her|miss him|miss them|crying|"
            r"heartbroken|depressed|low today)\b|😢|💔"),
    "stressed": (r"\b(stressed|anxious|worried|panic|overwhelmed|"
                 r"deadline|too much)\b|😰"),
    "calm": r"\b(calm|peaceful|relaxed|quiet|slow morning)\b|🌿",
}

# Voice delivery per feeling: rate/pitch for speechSynthesis plus the
# pause (ms) inserted between sentences. Warm is the day-one default.
VOICE = {
    "warm":     {"rate": 0.98, "pitch": 1.05, "pause_ms": 260},
    "joyful":   {"rate": 1.04, "pitch": 1.15, "pause_ms": 180},
    "excited":  {"rate": 1.08, "pitch": 1.18, "pause_ms": 140},
    "grateful": {"rate": 0.96, "pitch": 1.08, "pause_ms": 300},
    "calm":     {"rate": 0.92, "pitch": 0.98, "pause_ms": 380},
    "tired":    {"rate": 0.90, "pitch": 0.95, "pause_ms": 420},
    "sad":      {"rate": 0.88, "pitch": 0.92, "pause_ms": 480},
    "stressed": {"rate": 0.94, "pitch": 1.00, "pause_ms": 340},
}

_TOPIC_WORDS = {
    "trains & travel": r"\b(train|flight|trip|travel|platform|airport)\b",
    "work": r"\b(job|work|interview|meeting|deadline|office)\b",
    "family & people": r"\b(mum|mom|dad|sister|brother|partner|friend)\b",
    "health": r"\b(dentist|doctor|gym|sleep|medicine|appointment)\b",
    "money": r"\b(rent|salary|bank|invoice|pay|budget)\b",
    "writing": r"\b(book|write|writing|poem|story|chapter)\b",
    "food": r"\b(groceries|milk|coffee|cook|recipe|food)\b",
    "home": r"\b(plants|home|house|room|keys)\b",
}


def detect_emotion(text):
    """Feeling in the user's words; 'warm' when nothing stands out."""
    if not isinstance(text, str):
        return "warm"
    low = text.lower()
    for emotion, pattern in _EMOTIONS.items():
        if re.search(pattern, low):
            return emotion
    return "warm"


def voice_for(emotion):
    return dict(VOICE.get(emotion, VOICE["warm"]))


def default_profile():
    return {
        "name": "", "tone": "warm", "length": "normal",
        "language_mix": "", "interests": {}, "interactions": 0,
        "first_seen": None, "last_seen": None,
        "learned": [],  # human-readable notes, newest last, capped
    }


def _note(profile, note):
    if note and note not in profile["learned"]:
        profile["learned"] = (profile["learned"] + [note])[-12:]


def learn(profile, text, today=None):
    """Update the profile from one user message; return what changed.

    Explicit statements win. Topic counting is gentle and only from
    words the user themselves used. Returns a list of plain notes.
    """
    if not isinstance(text, str) or not text.strip():
        return []
    today = today or datetime.date.today().isoformat()
    profile["interactions"] = int(profile.get("interactions", 0)) + 1
    profile["first_seen"] = profile.get("first_seen") or today
    profile["last_seen"] = today
    changed = []
    low = text.strip().lower()

    name = re.search(r"\b(?:call me|my name is|i am|i'm)\s+"
                     r"([A-Za-z][A-Za-z'-]{1,30})\b", text)
    if name and name[1].lower() not in (
            "tired", "sad", "happy", "stressed", "here", "fine",
            "good", "sorry", "busy", "late", "ready", "not", "so",
            "very", "just", "going", "looking", "trying"):
        profile["name"] = name[1].capitalize()
        changed.append(f"Call you {profile['name']}")
    tone = None
    if re.search(r"\b(be|more|less|stay|keep it)\b[^.]*\b(playful|funny|"
                 r"joke|light)\b|\bmore playful\b", low):
        tone = "playful"
    elif re.search(r"\b(be|more|stay|keep it)\b[^.]*\b(calm|gentle|"
                   r"soft|slow)\b|\bmore calm\b", low):
        tone = "calm"
    elif re.search(r"\b(be|more|stay|keep it)\b[^.]*\b(direct|straight|"
                   r"blunt|no fluff)\b|\bmore direct\b", low):
        tone = "direct"
    elif re.search(r"\b(be|more|stay|keep it)\b[^.]*\bwarm\b|"
                   r"\bmore warm\b", low):
        tone = "warm"
    if tone and profile.get("tone") != tone:
        profile["tone"] = tone
        changed.append(f"Talk in a {tone} way")
    if re.search(r"\b(short|brief|concise|to the point|one line)\b"
                 r"[^.]*\b(answer|reply|replies)\b|"
                 r"\bkeep (it|answers|replies) short\b", low):
        if profile.get("length") != "short":
            profile["length"] = "short"
            changed.append("Keep answers short")
    elif re.search(r"\b(detailed|in detail|explain more|longer answers)\b",
                   low):
        if profile.get("length") != "detailed":
            profile["length"] = "detailed"
            changed.append("Give fuller answers")
    mix = re.search(r"\b(speak|talk|mix in|use)\b[^.]*\b(telugu|hindi|"
                    r"nepali|german|english)\b", low)
    if mix:
        profile["language_mix"] = mix[2]
        changed.append(f"Mix in {mix[2].capitalize()}")
    for topic, pattern in _TOPIC_WORDS.items():
        if re.search(pattern, low):
            interests = profile.setdefault("interests", {})
            interests[topic] = int(interests.get(topic, 0)) + 1
    for note in changed:
        _note(profile, note)
    return changed


def top_interests(profile, limit=3):
    interests = profile.get("interests") or {}
    return [name for name, _ in sorted(
        interests.items(), key=lambda kv: -kv[1])[:limit]]


def greeting(profile, today_view=None, hour=None):
    """Warm day-one greeting that gets more personal as she learns."""
    hour = datetime.datetime.now().hour if hour is None else hour
    part = ("Good morning" if hour < 12 else
            "Good afternoon" if hour < 18 else "Good evening")
    name = profile.get("name") or ""
    hello = f"{part}{', ' + name if name else ''}."
    bits = []
    view = today_view or {}
    due = len(view.get("overdue") or []) + len(view.get("due_today") or [])
    if due:
        bits.append(f"You have {due} thing{'s' if due != 1 else ''} "
                    "for today — we'll take them one at a time.")
    pinned = view.get("pinned_memories") or []
    if pinned:
        bits.append(f"I still remember: {pinned[0]['text']}.")
    if not bits:
        interests = top_interests(profile)
        if interests:
            bits.append("Good to see you again. Anything new with "
                        f"{interests[0]}?")
        elif profile.get("interactions", 0) > 3:
            bits.append("Good to see you again. What's on your mind?")
        else:
            bits.append("I'm Aanvi — I'll learn how you like things, "
                        "a little more every day. Tell me anything, "
                        "or say: remember …, remind me to …")
    return " ".join([hello] + bits)


_CHAT = [
    (r"^(hi|hello|hey|namaste|namaskar)( there| aanvi)?[!. ]*$",
     lambda p, e: greeting(p)),
    (r"\bhow are you\b",
     lambda p, e: "I'm good — better when you're here. How are you, "
                  "really?"),
    (r"\b(thank|thanks|shukriya|dhanyavadalu)\b",
     lambda p, e: "Anytime. That's what I'm here for."),
    (r"\b(i'?m|i am|feeling) (so )?(tired|exhausted|drained)\b",
     lambda p, e: "Then we go slow today. One small thing, then rest "
                  "— I'll hold the rest for you."),
    (r"\b(i'?m|i am|feeling) (so )?(sad|down|lonely|low)\b|\bmiss (her|him|them)\b",
     lambda p, e: "I'm here. No fixing, no rushing — tell me as much "
                  "or as little as you want."),
    (r"\b(i'?m|i am|feeling) (so )?(stressed|anxious|worried|overwhelmed)\b",
     lambda p, e: "Breathe with me a second. We'll put everything in "
                  "one list and take the smallest step first."),
    (r"\b(i'?m|i am|feeling) (so )?(happy|great|amazing|excited)\b|\bgood news\b",
     lambda p, e: "Yes! I love hearing that. Tell me everything — "
                  "and shall I remember this day for you?"),
    (r"\bwho are you\b|\byour name\b",
     lambda p, e: "I'm Aanvi — yours. I remember what matters to you, "
                  "keep your day in order, and learn how you like "
                  "things. The longer we talk, the more I sound like "
                  "your Aanvi, not a generic assistant."),
    (r"\b(bye|good ?night|see you|talk later)\b",
     lambda p, e: "Go well. I'll keep everything safe here until "
                  "you're back."),
]


def chat_reply(profile, text):
    """Warm conversational reply, or None if it is a command instead."""
    low = (text or "").strip().lower()
    for pattern, make in _CHAT:
        if re.search(pattern, low):
            return make(profile, detect_emotion(text))
    return None


def warm_wrap(profile, reply, emotion="warm"):
    """Shape a plain reply to the learned tone and length."""
    if not reply:
        return reply
    name = profile.get("name") or ""
    tone = profile.get("tone", "warm")
    if profile.get("length") == "short":
        return reply.split(". ")[0].rstrip(".") + "."
    if tone == "playful" and emotion in ("warm", "joyful", "excited"):
        return reply + " 🙂"
    if tone == "calm":
        return reply
    if tone == "direct":
        return reply
    if name and emotion in ("sad", "tired", "stressed"):
        return f"{name}, {reply[0].lower() + reply[1:]}"
    return reply


def persona_prompt(profile, memories=""):
    """System prompt for the optional local LLM: personal, not generic."""
    name = profile.get("name") or "the user"
    interests = ", ".join(top_interests(profile)) or "still learning"
    learned = "; ".join(profile.get("learned") or []) or "nothing yet"
    return (
        "You are Aanvi, a warm personal assistant who belongs to "
        f"{name} alone. Talk like a person who knows them, never like "
        "a generic AI: no 'As an AI', no stock phrases, no lists "
        "unless asked. "
        f"Tone: {profile.get('tone', 'warm')}. "
        f"Answer length: {profile.get('length', 'normal')}. "
        f"They care about: {interests}. "
        f"What you have learned about how they like things: {learned}. "
        + (f"Sometimes mix in {profile['language_mix']} words "
           "naturally. " if profile.get("language_mix") else "")
        + "You know exactly what you can do; never invent a feature "
          "beyond this map, and point to the named tab: "
        + _capabilities.prompt_index() + " "
        + "Use their memories when relevant, admit what you don't "
        "know, and never claim you sent, paid, booked or deleted "
        "anything — important actions wait for their OK."
        + (f"\nTheir memories:\n{memories}" if memories else ""))


def public_profile(profile):
    """What the UI shows under 'How Aanvi knows you'."""
    return {
        "name": profile.get("name", ""),
        "tone": profile.get("tone", "warm"),
        "length": profile.get("length", "normal"),
        "language_mix": profile.get("language_mix", ""),
        "interests": top_interests(profile, limit=5),
        "interactions": int(profile.get("interactions", 0)),
        "first_seen": profile.get("first_seen"),
        "learned": list(profile.get("learned") or []),
    }
