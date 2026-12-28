"""LEARN: any language, basic to expert, talk-and-teach.

Offline, Aanvi teaches from built-in phrase packs for major
languages and a level curriculum for every language. Connect a
brain (PROFILE) and lessons, dialogues and corrections get rich
for any language on earth — labelled, with cost, like everything.
She is a practice partner, not a certified exam: levels map to
CEFR so progress means something.
"""

import datetime
import re
import unicodedata

LANGUAGES = [
    ("es", "Spanish"), ("fr", "French"), ("de", "German"),
    ("it", "Italian"), ("pt", "Portuguese"), ("nl", "Dutch"),
    ("hi", "Hindi"), ("te", "Telugu"), ("ta", "Tamil"),
    ("bn", "Bengali"), ("ur", "Urdu"), ("ne", "Nepali"),
    ("ja", "Japanese"), ("ko", "Korean"), ("zh", "Chinese"),
    ("ar", "Arabic"), ("ru", "Russian"), ("tr", "Turkish"),
    ("pl", "Polish"), ("sv", "Swedish"), ("id", "Indonesian"),
    ("vi", "Vietnamese"), ("th", "Thai"), ("fa", "Persian"),
    ("el", "Greek"), ("he", "Hebrew"), ("sw", "Swahili"),
    ("en", "English"),
]

LEVELS = {
    "basic": ("A1", "Survival: greetings, numbers, food, directions"),
    "elementary": ("A2", "Everyday life: shopping, family, plans"),
    "intermediate": ("B1", "Opinions, stories, travel problems"),
    "upper": ("B2", "Debate, work, nuance and humour"),
    "advanced": ("C1", "Precision, idiom, professional fluency"),
    "expert": ("C2", "Near-native: register, wit, subtlety"),
}

# (phrase, meaning, say-it-like) — starter packs, honest scope.
PHRASES = {
    "es": [("Hola, ¿cómo estás?", "Hello, how are you?", "OH-lah KOH-moh es-TAHS"),
           ("Muchas gracias", "Thank you very much", "MOO-chahs GRAH-see-ahs"),
           ("¿Dónde está…?", "Where is…?", "DON-deh es-TAH"),
           ("La cuenta, por favor", "The bill, please", "lah KWEN-tah por fah-VOR"),
           ("No entiendo, más despacio", "I don't understand, slower please", "noh en-tee-EN-doh")],
    "fr": [("Bonjour, comment allez-vous ?", "Hello, how are you?", "bon-ZHOOR"),
           ("Merci beaucoup", "Thank you very much", "mair-SEE boh-KOO"),
           ("Où sont les toilettes ?", "Where are the toilets?", "oo son lay twah-LET"),
           ("L'addition, s'il vous plaît", "The bill, please", "lah-dee-SYON"),
           ("Je ne comprends pas", "I don't understand", "zhuh nuh kom-PRAHN pah")],
    "de": [("Guten Tag, wie geht es Ihnen?", "Hello, how are you?", "GOO-ten tahk"),
           ("Vielen Dank", "Thank you very much", "FEE-len dahnk"),
           ("Wo ist der Bahnhof?", "Where is the station?", "voh ist dair BAHN-hohf"),
           ("Die Rechnung, bitte", "The bill, please", "dee REKH-nung BIT-teh"),
           ("Ich verstehe nicht", "I don't understand", "ikh fer-SHTAY-eh nikht")],
    "hi": [("Namaste, aap kaise hain?", "Hello, how are you?", "nah-mah-STAY"),
           ("Dhanyavaad", "Thank you", "dhun-yuh-VAAD"),
           ("Yeh kitne ka hai?", "How much is this?", "yeh KIT-nay kah hai"),
           ("Mujhe samajh nahi aaya", "I didn't understand", "moo-JHAY sah-MAJH nah-HEE"),
           ("Phir milenge", "See you again", "phir mi-LEN-gay")],
    "te": [("Namaskaram, meeru ela unnaru?", "Hello, how are you?", "nah-mah-SKAH-ram"),
           ("Dhanyavadalu", "Thank you", "dhun-yuh-VAH-dah-loo"),
           ("Idi entha?", "How much is this?", "ee-dee EN-thah"),
           ("Naaku artham kaaledu", "I didn't understand", "NAA-koo AR-tham KAA-lay-doo"),
           ("Malli kaluddam", "See you again", "MUL-lee kah-LOOD-dahm")],
    "ne": [("Namaste, tapai kasto hunuhunchha?", "Hello, how are you?", "nah-mah-STAY"),
           ("Dhanyabad", "Thank you", "dhun-yuh-BAAD"),
           ("Yo kati ho?", "How much is this?", "yo KAH-tee ho"),
           ("Malai bujhina", "I didn't understand", "mah-LAI boo-JHEE-nah"),
           ("Pheri bhetaula", "See you again", "PHAY-ree bhay-TAU-lah")],
    "ja": [("Konnichiwa, ogenki desu ka?", "Hello, how are you?", "kon-nee-chee-wah"),
           ("Arigatou gozaimasu", "Thank you very much", "ah-ree-gah-toh"),
           ("Eki wa doko desu ka?", "Where is the station?", "EH-kee wah DOH-koh"),
           ("Wakarimasen", "I don't understand", "wah-kah-ree-mah-sen"),
           ("Mata ne", "See you", "MAH-tah neh")],
    "ko": [("Annyeonghaseyo, eotteoke jinaeseyo?", "Hello, how are you?", "ahn-nyong-hah-seh-yo"),
           ("Gamsahamnida", "Thank you", "gahm-sah-hahm-nee-dah"),
           ("Eolmayeyo?", "How much is it?", "ol-mah-yeh-yo"),
           ("Moreugesseoyo", "I don't understand", "mo-reu-get-sso-yo"),
           ("Tto bwayo", "See you again", "tto bwah-yo")],
    "it": [("Buongiorno, come sta?", "Hello, how are you?", "bwon-JOR-noh"),
           ("Grazie mille", "Thank you very much", "GRAH-tsyeh MEE-leh"),
           ("Dov'è la stazione?", "Where is the station?", "doh-VEH lah stah-TSYOH-neh"),
           ("Il conto, per favore", "The bill, please", "eel KON-toh"),
           ("Non capisco", "I don't understand", "non kah-PEE-skoh")],
    "pt": [("Olá, como está?", "Hello, how are you?", "oh-LAH KOH-moo es-TAH"),
           ("Muito obrigado", "Thank you very much", "MOOY-too oh-bree-GAH-doo"),
           ("Onde fica…?", "Where is…?", "ON-jee FEE-kah"),
           ("A conta, por favor", "The bill, please", "ah KON-tah"),
           ("Não entendo", "I don't understand", "now en-TEN-doo")],
    "ar": [("Marhaban, kayfa haluk?", "Hello, how are you?", "MAR-ha-ban"),
           ("Shukran jazeelan", "Thank you very much", "SHOOK-ran ja-ZEE-lan"),
           ("Ayna…?", "Where is…?", "AY-na"),
           ("La afham", "I don't understand", "la AF-ham"),
           ("Ila al-liqa", "See you again", "EE-la al-lee-KAH")],
    "zh": [("Ni hao, ni zenme yang?", "Hello, how are you?", "nee how"),
           ("Xiexie", "Thank you", "shyeh-shyeh"),
           ("Duoshao qian?", "How much is it?", "dwoh-shao chyen"),
           ("Wo ting bu dong", "I don't understand", "woh ting boo dong"),
           ("Zaijian", "Goodbye / see you", "dzai-jyen")],
    "ru": [("Zdravstvuyte, kak dela?", "Hello, how are you?", "ZDRAH-stvooy-tyeh"),
           ("Bolshoe spasibo", "Thank you very much", "bal-SHO-yeh spa-SEE-ba"),
           ("Gde vokzal?", "Where is the station?", "gdyeh vak-ZAHL"),
           ("Ya ne ponimayu", "I don't understand", "ya nyeh pa-nee-MAH-yu"),
           ("Do svidaniya", "Goodbye", "da svee-DAH-nee-ya")],
    "en": [("Hello, how are you?", "Greeting", "hel-OH"),
           ("Thank you very much", "Gratitude", "THANK yoo"),
           ("Where is the station?", "Directions", "wair iz"),
           ("I don't understand, slower please", "Repair", "slow-er pleez"),
           ("See you again", "Farewell", "see yoo")],
}

ROLEPLAYS = {
    "cafe": "Order a coffee and something to eat; ask the price; pay politely.",
    "directions": "Ask the way to the station; confirm left/right and distance.",
    "hotel": "Check in, ask about breakfast and wifi, report a small problem.",
    "work": "Introduce yourself, your role, and one thing you are working on.",
    "doctor": "Explain a symptom, understand the advice, ask about medicine.",
    "friends": "Talk about your weekend, invite them somewhere, agree a time.",
    "interview": "Answer: tell me about yourself, a strength, a hard problem you solved.",
    "debate": "Defend an opinion politely; concede one point; conclude.",
}


def language_name(code):
    return dict(LANGUAGES).get(code, str(code).title())


def curriculum(code, level="basic"):
    cefr, focus = LEVELS.get(level, LEVELS["basic"])
    name = language_name(code)
    units = {
        "basic": ["Greetings & introductions", "Numbers, time, money",
                  "Food & café", "Directions & transport",
                  "Family & daily routine", "Help! Repair phrases"],
        "elementary": ["Shopping & prices", "Home & neighbourhood",
                       "Past weekend stories", "Plans & invitations",
                       "Health basics", "Phone & messages"],
        "intermediate": ["Opinions with reasons", "Travel problems",
                         "Work & study talk", "Stories in past/future",
                         "Feelings & relationships", "News in simple words"],
        "upper": ["Debate & persuasion", "Professional meetings",
                  "Humour & idiom", "Hypotheticals: if only…",
                  "Formal vs informal register", "Long-form storytelling"],
        "advanced": ["Precision vocabulary", "Argument structure",
                     "Cultural nuance", "Negotiation language",
                     "Academic presentation", "Writing with style"],
        "expert": ["Register switching", "Wit & wordplay",
                   "Subtle disagreement", "Literary reading",
                   "Interpreting others", "Teaching it back"],
    }.get(level, [])
    return {"language": name, "code": code, "level": level,
            "cefr": cefr, "focus": focus,
            "units": [{"title": unit,
                       "talk": f"Talk: {unit.lower()} in {name}",
                       "drill": "Listen, repeat, answer, get corrected"}
                      for unit in units]}


def lesson(code, level="basic", unit_index=0, day=None):
    plan = curriculum(code, level)
    units = plan["units"]
    unit = units[int(unit_index) % len(units)] if units else {}
    phrases = PHRASES.get(code, [])
    return {
        "language": plan["language"], "code": code, "level": level,
        "cefr": plan["cefr"], "unit": unit.get("title", ""),
        "phrases": [{"phrase": p, "meaning": m, "say": s}
                    for p, m, s in phrases],
        "has_phrase_pack": bool(phrases),
        "talk_prompt": (
            f"Let's talk in {plan['language']}. I will ask simple "
            f"questions about {unit.get('title', 'daily life').lower()}; "
            "answer out loud, and I will correct you gently."),
        "grammar_bite": {
            "basic": "Word order first: who + does what. Short, correct sentences beat long, broken ones.",
            "elementary": "Past tense tells stories; learn the 20 verbs you use daily.",
            "intermediate": "Connectors (because, although, however) make you sound fluent fast.",
            "upper": "Register: the same sentence, polite and casual — know both.",
            "advanced": "Collocations: words that travel together. Collect them, don't translate word by word.",
            "expert": "Subtext: what is implied, not said. Listen for it, then use it.",
        }.get(level, ""),
        "honest": ("Built-in phrases for this language."
                   if phrases else
                   "No built-in phrase pack for this language yet — "
                   "connect a brain in PROFILE for rich lessons, or "
                   "use the curriculum + talk prompts meanwhile."),
    }


def _normalise(text):
    text = unicodedata.normalize("NFKD", str(text).lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", text).split()


def check_answer(expected, said):
    """Gentle correction: word overlap, never a harsh fail."""
    want, got = _normalise(expected), _normalise(said)
    if not want:
        return {"score": 0, "verdict": "Nothing to check."}
    hits = sum(1 for word in want if word in got)
    score = round(hits / len(want), 2)
    if score >= 0.85:
        verdict = "Beautiful — that lands."
    elif score >= 0.5:
        verdict = "Close! Listen once more and shadow it."
    elif score > 0:
        verdict = "Good try — slow it down, word by word."
    else:
        verdict = "Not yet. Hear it, repeat it, then try again."
    return {"score": score, "verdict": verdict,
            "expected": expected, "heard": said}


def placement(answers):
    """Self-assessment -> starting level (honest: a guide, not a test)."""
    yes = sum(1 for a in (answers or []) if a)
    levels = list(LEVELS)
    level = levels[min(len(levels) - 1, yes)]
    return {"level": level, "cefr": LEVELS[level][0],
            "note": "A starting guess from your answers — "
                    "lessons adjust as you talk."}


PLACEMENT_QUESTIONS = [
    "I can introduce myself and order food",
    "I can talk about yesterday and tomorrow",
    "I can explain a problem while travelling",
    "I can argue an opinion politely",
    "I can work/study in this language comfortably",
    "Native speakers rarely notice my mistakes",
]
