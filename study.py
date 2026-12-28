"""STUDY: student / research / professor mode, integrity-first.

Aanvi helps you plan, understand, practise and cite — she does not
write work to submit as your own, invent citations or data, or help
in a live exam. Everything here is a planning/practice tool with
that line built in, plus an AI-use disclosure helper for when your
institution asks.
"""

import datetime
import re

MODES = ("student", "research", "professor")

ASSIGNMENT_STEPS = {
    "essay": ["Read the question twice; underline command words",
              "Gather sources; log each one with its citation",
              "Outline: claim, evidence, counterpoint, conclusion",
              "Draft in your own words, one section at a time",
              "Add citations as you go, never at the end",
              "Rest a day, then edit for clarity",
              "Check referencing style + word count, submit early"],
    "exam": ["List topics from the syllabus",
             "Make flashcards per topic",
             "Timed practice questions, closed book",
             "Mark honestly; re-study the gaps",
             "Sleep properly the night before"],
    "presentation": ["One message your audience must remember",
                     "Slides: one idea each, big type",
                     "Rehearse aloud, timed, twice",
                     "Prepare answers for likely questions"],
    "lab": ["Hypothesis in one sentence",
            "Method someone else could repeat",
            "Record raw data as it happens, never from memory",
            "Analyse, then discuss limits honestly",
            "Cite methods and sources"],
    "project": ["Define done in one sentence",
                "Break into weekly milestones",
                "Build the smallest working version first",
                "Test with a real user, note what breaks",
                "Write up what you learned, cite sources"],
}

INTEGRITY_NOTE = (
    "Aanvi helps you plan, understand, practise and cite. She will "
    "not write work to submit as your own, invent citations or "
    "data, or help during a live exam. Your institution's rules "
    "win — when in doubt, ask your teacher and disclose AI help.")

DISCLOSURE = (
    "AI-use disclosure (edit to match your institution's policy): "
    "I used Aanvi, a personal assistant, to plan my work, practise "
    "with flashcards and format citations. All analysis, writing "
    "and conclusions are my own, and every source was checked by "
    "me against the original.")


def assignment_steps(kind):
    return list(ASSIGNMENT_STEPS.get(str(kind).lower(),
                                     ASSIGNMENT_STEPS["project"]))


def study_plan(days, minutes_per_day=50):
    """A gentle spaced plan: learn, recall, practise, rest."""
    days = max(1, int(days))
    plan = []
    for day in range(1, days + 1):
        if day == days:
            focus = "Light review + rest. No new material."
        elif day % 3 == 0:
            focus = "Timed practice questions, mark honestly."
        elif day % 2 == 0:
            focus = "Flashcards due today + weak topics."
        else:
            focus = "Learn new material, make flashcards as you go."
        plan.append({"day": day, "minutes": int(minutes_per_day),
                     "focus": focus})
    return plan


def flashcards_from_notes(text):
    """'Question = Answer' lines, or cloze from **bold** terms."""
    cards = []
    for line in str(text).splitlines():
        line = line.strip(" -*")
        if not line:
            continue
        if "=" in line:
            question, answer = [part.strip()
                                for part in line.split("=", 1)]
            if question and answer:
                cards.append({"front": question, "back": answer})
                continue
        match = re.search(r"\*\*(.+?)\*\*", line)
        if match:
            cards.append({
                "front": line.replace(match[0], "_____"),
                "back": match[1]})
    return cards


# Leitner boxes: known -> longer gap, unknown -> back to box 1.
BOX_GAPS_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 14}


def review_card(card, known, today=None):
    today = today or datetime.date.today()
    box = int(card.get("box", 1))
    box = min(5, box + 1) if known else 1
    card = dict(card)
    card["box"] = box
    card["due"] = (today + datetime.timedelta(
        days=BOX_GAPS_DAYS[box])).isoformat()
    card["reviews"] = int(card.get("reviews", 0)) + 1
    return card


def _clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def citation(style, author="", year="", title="", source="",
             url="", accessed=""):
    """Format one reference; missing facts are marked, never invented."""
    author, title, source = _clean(author), _clean(title), _clean(source)
    year = _clean(year) or "n.d."
    missing = [name for name, value in
               (("author", author), ("title", title),
                ("source", source)) if not value]
    surname = author.split()[-1] if author else "[author?]"
    style = str(style).lower()
    if style == "apa":
        text = (f"{author or '[author?]'}. ({year}). "
                f"{title or '[title?]'}. {source or '[source?]'}."
                + (f" {url}" if url else ""))
        in_text = f"({surname}, {year})"
    elif style == "mla":
        text = (f"{author or '[author?]'}. \"{title or '[title?]'}.\" "
                f"{source or '[source?]'}, {year}."
                + (f" {url}." if url else "")
                + (f" Accessed {accessed}." if accessed else ""))
        in_text = f"({surname})"
    elif style == "chicago":
        text = (f"{author or '[author?]'}. {year}. "
                f"\"{title or '[title?]'}.\" {source or '[source?]'}."
                + (f" {url}." if url else ""))
        in_text = f"({surname} {year})"
    else:  # harvard
        text = (f"{author or '[author?]'} ({year}) "
                f"'{title or '[title?]' }', {source or '[source?]'}."
                + (f" Available at: {url}" if url else "")
                + (f" (Accessed: {accessed})." if accessed else ""))
        in_text = f"({surname}, {year})"
    return {"style": style, "reference": text, "in_text": in_text,
            "missing": missing,
            "warning": ("Missing " + ", ".join(missing) +
                        " — check the original; Aanvi never "
                        "invents citation details."
                        if missing else "")}


def source_check(source):
    """Credibility checklist for a logged source (research mode)."""
    checks = {
        "author_named": bool(_clean(source.get("author"))),
        "year_given": bool(_clean(source.get("year"))),
        "publisher_named": bool(_clean(source.get("source"))),
        "link_saved": bool(_clean(source.get("url"))),
        "notes_in_own_words": len(_clean(source.get("notes"))) >= 20,
    }
    score = sum(checks.values())
    return {"checks": checks, "score": score, "of": len(checks),
            "verdict": ("Looks citable — still read it yourself."
                        if score >= 4 else
                        "Thin record — fill the gaps before citing.")}


def lesson_plan(topic, minutes=60, level=""):
    topic = _clean(topic) or "the topic"
    return {"topic": topic, "minutes": int(minutes), "level": level,
            "steps": [
                f"Hook (5m): a question about {topic} students "
                "can argue about",
                f"Teach (20m): {topic} in three chunks, check "
                "understanding after each",
                "Practise (20m): pairs apply it to a new example",
                "Discuss (10m): common mistakes, honestly",
                "Exit ticket (5m): one thing learned, one question"]}


def rubric(criteria, levels=("Excellent", "Good", "Developing",
                             "Beginning")):
    rows = []
    for criterion in criteria or []:
        name = _clean(criterion)
        if name:
            rows.append({"criterion": name,
                         "levels": {level: "" for level in levels}})
    return {"levels": list(levels), "rows": rows}


def integrity_reply(request):
    """The line, warmly, with a useful alternative."""
    return ("I won't write that to submit as your own — that "
            "would put your degree at risk, and you deserve the "
            "learning. What I can do right now: break it into "
            "steps, outline it with you, quiz you on the topic, "
            "and format your citations. " + INTEGRITY_NOTE)


def planner(study, today=None, days=7):
    """One agenda: assignments, cards due, sessions — next N days."""
    today = today or datetime.date.today()
    agenda = []
    for offset in range(days):
        day = today + datetime.timedelta(days=offset)
        iso = day.isoformat()
        agenda.append({
            "date": iso,
            "assignments": [a["title"] for a in study["assignments"]
                            if a.get("due") == iso],
            "cards_due": sum(1 for c in study["flashcards"]
                             if c.get("due", iso) <= iso
                             and offset == 0) if offset == 0 else
                         sum(1 for c in study["flashcards"]
                             if c.get("due") == iso),
            "sessions": [s for s in study.get("sessions", [])
                         if str(s.get("when", ""))[:10] == iso],
        })
    overdue = [a["title"] for a in study["assignments"]
               if a.get("due") and a["due"] < today.isoformat()
               and len(a.get("done_steps") or [])
               < len(a.get("steps") or [1])]
    return {"agenda": agenda, "overdue": overdue,
            "cards_due_today": agenda[0]["cards_due"] if agenda else 0}


def make_quiz(cards, count=5, seed=0):
    """Multiple-choice quiz from flashcards; distractors are other backs."""
    pool = [c for c in cards if c.get("front") and c.get("back")]
    if len(pool) < 2:
        return []
    import random
    rng = random.Random(seed)
    chosen = pool[:]
    rng.shuffle(chosen)
    quiz = []
    for card in chosen[:count]:
        others = [c["back"] for c in pool
                  if c["back"] != card["back"]]
        rng.shuffle(others)
        choices = others[:3] + [card["back"]]
        rng.shuffle(choices)
        quiz.append({"id": card.get("id"), "front": card["front"],
                     "choices": choices, "answer": card["back"]})
    return quiz


def ics_bytes(events):
    """Calendar file (.ics) for assignments/sessions — import anywhere."""
    def stamp(value):
        text = str(value).replace("-", "").replace(":", "")
        return text.replace("T", "T")[:15] if "T" in text else text
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//Aanvi STUDY//EN"]
    for index, event in enumerate(events):
        start = stamp(event.get("when") or event.get("due") or "")
        if not start:
            continue
        if "T" not in start:
            start += "T090000"
        lines += ["BEGIN:VEVENT",
                  f"UID:aanvi-study-{index}@local",
                  f"DTSTART:{start}",
                  "SUMMARY:" + _clean(event.get("title")
                                       or "Study").replace(",", " ")]
        if event.get("meet"):
            lines.append("LOCATION:" + _clean(event["meet"]))
            lines.append("DESCRIPTION:Join: "
                         + _clean(event["meet"]))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return ("\r\n".join(lines) + "\r\n").encode()


def google_calendar_link(title, when, details=""):
    import urllib.parse
    start = str(when or "").replace("-", "").replace(":", "")
    if "T" not in start:
        start += "T090000"
    params = {"action": "TEMPLATE", "text": title,
              "dates": f"{start}/{start}", "details": details}
    return ("https://calendar.google.com/calendar/render?"
            + urllib.parse.urlencode(params))
