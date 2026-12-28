"""STUDY materials: upload notes, get a finish-early plan, papers, quizzes.

Everything is local and deterministic.  Aanvi reads the text layer of
PDF/DOCX/PPTX/TXT/Markdown/CSV files, splits it into sections, and
builds practice only from that material.  Scanned PDFs still need OCR,
which is not bundled, so those uploads fail honestly instead of
producing invented questions.
"""

import datetime
import hashlib
import io
import math
import re
import zipfile
from collections import Counter
from xml.etree import ElementTree

MAX_TEXT_CHARS = 240_000
STOPWORDS = {
    "about", "above", "after", "again", "against", "also", "because",
    "before", "being", "below", "between", "both", "could", "does",
    "doing", "during", "each", "from", "further", "have", "having",
    "here", "into", "itself", "more", "most", "other", "over", "same",
    "should", "some", "such", "than", "that", "their", "them", "then",
    "there", "these", "they", "this", "those", "through", "under",
    "until", "very", "what", "when", "where", "which", "while", "with",
    "would", "your", "chapter", "section", "figure", "table", "example",
    "using", "used", "uses", "will", "within", "without", "basics",
    "introduction", "overview", "summary", "conclusion",
}


def _clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _words(text):
    return re.findall(r"[^\W\d_][\w'-]{2,}", str(text), flags=re.UNICODE)


def _sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])|\n{2,}", str(text))
    out = []
    for part in parts:
        sentence = _clean(part).strip(" -•\t")
        if 35 <= len(sentence) <= 420 and len(_words(sentence)) >= 6:
            out.append(sentence)
    return out


def _xml_text(data):
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError:
        return ""
    chunks = []
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] in ("t", "tab", "br"):
            if node.text:
                chunks.append(node.text)
            if node.tag.rsplit("}", 1)[-1] in ("tab", "br"):
                chunks.append("\n")
    return " ".join(chunks)


def _zip_text(data, prefixes):
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("that Office file could not be opened") from exc
    names = [name for name in archive.namelist()
             if any(name.startswith(prefix) for prefix in prefixes)
             and name.endswith(".xml")]
    names.sort(key=lambda name: [int(x) if x.isdigit() else x
                                 for x in re.split(r"(\d+)", name)])
    pieces = []
    for name in names:
        text = _clean(_xml_text(archive.read(name)))
        if text:
            pieces.append(text)
    return "\n\n".join(pieces)


def extract_upload(filename, data):
    """Return (text, kind) for a supported study-material upload."""
    if not data:
        raise ValueError("uploaded file is empty")
    name = str(filename or "material.txt").strip()
    lower = name.lower()
    if lower.endswith(".pdf"):
        from fintrace.pdf import extract_pdf_text
        text = extract_pdf_text(data)
        if not text.strip():
            raise ValueError(
                "no text layer found in this PDF — it looks scanned; "
                "upload a text PDF, DOCX, PPTX, TXT or Markdown file")
        return text, "pdf"
    if lower.endswith(".docx"):
        return _zip_text(data, ("word/document",)), "docx"
    if lower.endswith(".pptx"):
        return _zip_text(data, ("ppt/slides/slide",)), "pptx"
    if lower.endswith((".txt", ".md", ".markdown", ".csv")):
        for encoding in ("utf-8-sig", "cp1252"):
            try:
                return bytes(data).decode(encoding), lower.rsplit(".", 1)[-1]
            except UnicodeDecodeError:
                continue
        raise ValueError("that text file is not readable")
    raise ValueError(
        "upload PDF, DOCX, PPTX, TXT, Markdown or CSV study material")


def _heading(line):
    line = _clean(line).strip("# ")
    if not (3 <= len(line) <= 90):
        return ""
    if re.match(r"^(chapter|unit|module|lesson|section|part)\s+"
                r"[\dIVX]+(?:\s*[:.-]\s*.*)?$", line, re.I):
        return line
    words = line.split()
    if len(words) <= 9 and not line.endswith((".", "?", "!", ";", ",")):
        letters = [c for c in line if c.isalpha()]
        if letters and (line.isupper() or
                        sum(word[:1].isupper() for word in words)
                        >= max(2, len(words) - 1)):
            return line
    return ""


def split_sections(text, fallback_title="Your material"):
    """Split extracted text into readable, weighted sections."""
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    sections = []
    title = fallback_title
    buffer = []

    def flush():
        body = "\n".join(buffer).strip()
        if len(_words(body)) >= 12:
            sections.append({"title": title, "text": body,
                             "words": len(_words(body))})

    for raw in text.splitlines():
        line = raw.strip()
        heading = _heading(line)
        if heading and buffer and len(_words("\n".join(buffer))) >= 25:
            flush()
            title, buffer = heading, []
        elif heading and not buffer:
            title = heading
        elif line:
            buffer.append(line)
    flush()
    if not sections:
        body = _clean(text)
        if len(_words(body)) < 12:
            raise ValueError(
                "I could not read enough study text from that file; "
                "try a text-based PDF/DOCX/TXT or paste the notes")
        sections = [{"title": fallback_title, "text": body,
                     "words": len(_words(body))}]
    # Very long unheaded material still needs a finishable path.
    expanded = []
    for section in sections:
        sentences = _sentences(section["text"]) or [section["text"]]
        if section["words"] <= 900 or len(sentences) < 8:
            expanded.append(section)
            continue
        chunks = []
        current, count = [], 0
        for sentence in sentences:
            current.append(sentence)
            count += len(_words(sentence))
            if count >= 650:
                chunks.append(" ".join(current))
                current, count = [], 0
        if current:
            chunks.append(" ".join(current))
        for index, chunk in enumerate(chunks, 1):
            expanded.append({
                "title": f"{section['title']} · part {index}",
                "text": chunk, "words": len(_words(chunk))})
    return expanded[:80]


def key_terms(text, limit=24):
    counts = Counter(word.lower().strip("'-") for word in _words(text))
    ranked = [(word, count) for word, count in counts.most_common(200)
              if len(word) >= 4 and word not in STOPWORDS]
    return [word for word, _count in ranked[:limit]]


def analyse_material(filename, text, kind="text", subject=""):
    text = str(text or "")[:MAX_TEXT_CHARS]
    title = re.sub(r"\.[^.]+$", "", str(filename or "Study material"))
    title = _clean(title.replace("_", " ").replace("-", " ")) or "Study material"
    sections = split_sections(text, title)
    for index, section in enumerate(sections, 1):
        section["id"] = index
        section["key_terms"] = key_terms(section["text"], 8)
        section["sentences"] = _sentences(section["text"])[:80]
    words = sum(section["words"] for section in sections)
    return {
        "filename": str(filename or "pasted-notes.txt"),
        "title": title.title() if title.islower() else title,
        "subject": _clean(subject),
        "kind": kind,
        "words": words,
        "reading_minutes": max(1, math.ceil(words / 180)),
        "sections": sections,
        "key_terms": key_terms(text),
        "fingerprint": hashlib.sha256(text.encode()).hexdigest()[:16],
        "honest": ("Questions and plans are built only from the text "
                   "Aanvi could read in this material."),
    }


def finish_plan(material, days=7, minutes_per_day=50, start=None):
    """A dated plan that finishes learning early, then practises."""
    days = max(1, min(90, int(days or 7)))
    minutes = max(10, min(480, int(minutes_per_day or 50)))
    start = start or datetime.date.today()
    if isinstance(start, str):
        start = datetime.date.fromisoformat(start[:10])
    sections = list(material.get("sections") or [])
    if not sections:
        raise ValueError("upload study material first")
    learn_days = max(1, math.ceil(days * 0.7)) if days > 2 else days
    # Contiguous, roughly balanced chunks: reading order is pedagogy.
    buckets = [[] for _ in range(learn_days)]
    total_words = sum(max(1, s.get("words", 0)) for s in sections)
    target = total_words / learn_days
    index, load = 0, 0
    for section in sections:
        words = max(1, section.get("words", 0))
        if (buckets[index] and index < learn_days - 1
                and load + words > target
                and abs(load + words - target) > abs(load - target)):
            index += 1
            load = 0
        buckets[index].append(section)
        load += words
    sessions = []
    for offset in range(days):
        date = start + datetime.timedelta(days=offset)
        if offset < learn_days:
            bucket = buckets[offset]
            titles = [s["title"] for s in bucket]
            if titles:
                focus = ("Learn: " + "; ".join(titles) +
                         ". Close the material and explain it aloud, "
                         "then answer 5 questions on it.")
                kind = "learn"
            else:
                focus = ("Recall day: explain every section aloud "
                         "without looking, then quiz yourself on "
                         "the gaps.")
                kind = "recall"
            section_ids = [s["id"] for s in bucket]
        elif offset == days - 1:
            focus = ("Light review only: key terms, mistakes from "
                     "quizzes, then rest. No new material.")
            kind, section_ids = "rest", []
        elif offset == learn_days:
            focus = ("Full question paper under time. Mark honestly; "
                     "write every gap in your own words.")
            kind, section_ids = "paper", [s["id"] for s in sections]
        else:
            focus = ("Repair day: re-study only the sections your "
                     "quiz/paper showed as weak, then a short quiz.")
            kind, section_ids = "repair", []
        sessions.append({
            "id": offset + 1, "date": date.isoformat(),
            "day": offset + 1, "minutes": minutes, "kind": kind,
            "focus": focus, "section_ids": section_ids, "done": False,
        })
    return {
        "material_id": material.get("id"),
        "title": f"Finish {material.get('title', 'material')} early",
        "days": days, "minutes_per_day": minutes,
        "finish_learning_by": sessions[learn_days - 1]["date"],
        "exam_ready_by": sessions[-1]["date"],
        "sessions": sessions,
        "note": ("New material ends by day "
                 f"{learn_days}; the remaining time is practice, "
                 "repair and rest — that buffer is the point."),
    }


def _term_sentence(section, term):
    for sentence in section.get("sentences") or _sentences(section["text"]):
        if re.search(r"\b" + re.escape(term) + r"\b", sentence, re.I):
            return sentence
    return ""


def _cloze(sentence, term):
    return re.sub(r"\b" + re.escape(term) + r"\b", "_____",
                  sentence, count=1, flags=re.I)


DONE_STUDYING_PHRASES = {
    "i am done studying", "im done studying", "i m done studying",
    "done studying", "i finished studying", "i have finished studying",
    "ive finished studying", "i ve finished studying",
    "finished studying", "i am done with studying",
    "done with studying", "study done", "studying done",
    "i am finished studying", "test me on my material",
    "test me from my material", "quiz me from my material",
}

RETEST_PHRASES = {
    "retest me", "re test me", "test me again",
    "retest my weak parts", "test my weak parts",
    "quiz my weak parts", "i am done restudying",
    "im done restudying", "done restudying",
    "i studied the weak parts", "i am done studying again",
}


def _spoken_phrase(text):
    phrase = str(text or "").lower().replace("’", "'")
    phrase = phrase.replace("i'm", "im").replace("i've", "ive")
    phrase = re.sub(r"[^a-z0-9 ]+", " ", phrase)
    return _clean(phrase)


def is_done_studying(text):
    """True for the plain words a student says when ready to be tested."""
    return _spoken_phrase(text) in DONE_STUDYING_PHRASES


def is_retest_request(text):
    return _spoken_phrase(text) in RETEST_PHRASES


def material_quiz(material, count=8, seed=0, section_ids=None,
                  section_titles=None):
    """Interactive MCQ quiz grounded in sentences from the material.

    Pass section ids or titles for a focused retest. Questions still
    come only from those parts of the uploaded material.
    """
    count = max(1, min(30, int(count or 8)))
    sections = material.get("sections") or []
    if section_ids:
        wanted = {int(value) for value in section_ids}
        sections = [section for section in sections
                    if int(section.get("id") or 0) in wanted]
    if section_titles:
        wanted = {str(value).lower() for value in section_titles}
        sections = [section for section in sections
                    if str(section.get("title") or "").lower() in wanted]
    all_terms = material.get("key_terms") or []
    candidates = []
    for section in sections:
        for term in section.get("key_terms") or []:
            sentence = _term_sentence(section, term)
            if sentence:
                candidates.append((section, term, sentence))
    if len(candidates) < 2 or len(all_terms) < 4:
        raise ValueError(
            "this material is too short for a fair quiz; add more notes")
    # Deterministic spread across sections; seed rotates the start.
    by_section = {}
    for item in candidates:
        by_section.setdefault(item[0]["id"], []).append(item)
    ordered = []
    while any(by_section.values()):
        for section_id in sorted(by_section):
            if by_section[section_id]:
                ordered.append(by_section[section_id].pop(0))
    start = int(seed or 0) % len(ordered)
    ordered = ordered[start:] + ordered[:start]
    picked, seen_terms = [], set()
    for item in ordered:
        if item[1] in seen_terms:
            continue
        picked.append(item)
        seen_terms.add(item[1])
        if len(picked) >= count:
            break
    quiz = []
    for index, (section, term, sentence) in enumerate(picked, 1):
        distractors = [x for x in all_terms if x != term]
        offset = (index * 3 + int(seed or 0)) % max(1, len(distractors))
        choices = [distractors[(offset + j) % len(distractors)]
                   for j in range(min(3, len(distractors)))]
        choices.append(term)
        choices = sorted(set(choices),
                         key=lambda x: hashlib.md5(
                             f"{seed}:{index}:{x}".encode()).hexdigest())
        quiz.append({
            "id": index, "section_id": section["id"],
            "section": section["title"],
            "front": "Fill the missing key term: " + _cloze(sentence, term),
            "choices": choices, "answer": term,
            "explain": sentence,
        })
    return quiz


def question_paper(material, minutes=60, seed=0):
    """A printable practice paper plus a separate answer key."""
    minutes = max(15, min(240, int(minutes or 60)))
    quiz = material_quiz(material, count=min(12, max(5, minutes // 6)),
                         seed=seed)
    sections = material.get("sections") or []
    short = []
    for section in sections[:6]:
        terms = ", ".join((section.get("key_terms") or [])[:3])
        short.append({
            "section": section["title"], "marks": 5,
            "question": (f"Explain the main idea of “{section['title']}” "
                         f"in your own words. Use these terms accurately: "
                         f"{terms}."),
            "answer_guide": (section.get("sentences") or [""])[0],
        })
    long_questions = []
    if len(sections) >= 2:
        long_questions.append({
            "marks": 10,
            "question": (f"Compare “{sections[0]['title']}” with "
                         f"“{sections[-1]['title']}”. What changes, what "
                         "stays the same, and why does it matter?"),
            "answer_guide": ("Use one accurate example from each section; "
                             "name the relationship, do not just summarise "
                             "both sides."),
        })
    long_questions.append({
        "marks": 10,
        "question": ("Apply the material to a new example of your own. "
                     "State the example, use at least three key terms, "
                     "and explain where the idea could fail."),
        "answer_guide": ("A strong answer is specific, uses the terms "
                         "correctly, and names a real limit."),
    })
    total = len(quiz) + sum(x["marks"] for x in short) + \
        sum(x["marks"] for x in long_questions)
    return {
        "material_id": material.get("id"),
        "title": f"Practice paper · {material.get('title', 'Material')}",
        "minutes": minutes, "total_marks": total,
        "instructions": [
            "Closed book. Answer in your own words.",
            "Section A: choose one answer each.",
            "Sections B and C: evidence from the material beats length.",
            "Mark only after the timer ends; then repair the gaps.",
        ],
        "section_a": quiz, "section_b": short,
        "section_c": long_questions,
        "honest": ("Generated from your uploaded material only; check "
                   "anything surprising against the original."),
    }


def paper_markdown(paper, include_answers=False):
    lines = [f"# {paper['title']}", "",
             f"Time: {paper['minutes']} minutes · "
             f"Total: {paper['total_marks']} marks", ""]
    lines += [f"- {item}" for item in paper["instructions"]]
    lines += ["", "## Section A · Choose one (1 mark each)", ""]
    for index, question in enumerate(paper["section_a"], 1):
        lines.append(f"{index}. {question['front']}")
        for letter, choice in zip("ABCD", question["choices"]):
            lines.append(f"   - {letter}. {choice}")
    lines += ["", "## Section B · Short answers", ""]
    for index, question in enumerate(paper["section_b"], 1):
        lines.append(f"{index}. ({question['marks']} marks) "
                     f"{question['question']}")
    lines += ["", "## Section C · Long answers", ""]
    for index, question in enumerate(paper["section_c"], 1):
        lines.append(f"{index}. ({question['marks']} marks) "
                     f"{question['question']}")
    if include_answers:
        lines += ["", "## Answer key", ""]
        for index, question in enumerate(paper["section_a"], 1):
            lines.append(f"A{index}. {question['answer']} — "
                         f"{question['explain']}")
        for index, question in enumerate(paper["section_b"], 1):
            lines.append(f"B{index}. Guide: {question['answer_guide']}")
        for index, question in enumerate(paper["section_c"], 1):
            lines.append(f"C{index}. Guide: {question['answer_guide']}")
    return "\n".join(lines) + "\n"


def score_attempt(quiz, answers, material=None):
    """Score answers and name the exact parts to study again."""
    answers = answers or {}
    rows = []
    by_section = {}
    score = 0
    for question in quiz:
        given = str(answers.get(str(question["id"]),
                                answers.get(question["id"], "")))
        right = given.lower() == str(question["answer"]).lower()
        score += bool(right)
        title = question.get("section") or "Your material"
        stats = by_section.setdefault(title, {
            "section": title,
            "section_id": question.get("section_id"),
            "correct": 0, "total": 0, "missed_terms": [],
        })
        stats["total"] += 1
        stats["correct"] += bool(right)
        if not right:
            stats["missed_terms"].append(str(question["answer"]))
        rows.append({"id": question["id"], "given": given,
                     "answer": question["answer"], "right": right,
                     "section": title,
                     "section_id": question.get("section_id"),
                     "explain": question.get("explain", "")})
    percent = round(100 * score / len(quiz)) if quiz else 0
    topics = []
    for stats in by_section.values():
        stats["percent"] = round(
            100 * stats["correct"] / stats["total"]) if stats["total"] else 0
        stats["strong"] = stats["correct"] == stats["total"]
        topics.append(stats)
    topics.sort(key=lambda item: (item["percent"], item["section"]))
    weak_topics = [item for item in topics if not item["strong"]]
    strong_topics = [item for item in topics if item["strong"]]
    plan = restudy_plan(material, weak_topics) if material else []
    strong = bool(quiz) and not weak_topics
    return {
        "score": score, "of": len(quiz), "percent": percent,
        "strong": strong,
        "weak_sections": [item["section"] for item in weak_topics],
        "weak_section_ids": [item["section_id"] for item in weak_topics
                             if item["section_id"] is not None],
        "strong_sections": [item["section"] for item in strong_topics],
        "topics": topics, "weak_topics": weak_topics,
        "restudy_plan": plan, "rows": rows,
        "next_step": ("Strong. Try a timed paper when ready."
                      if strong else
                      "Study the weak parts below. Then retest only those."),
    }


def restudy_plan(material, weak_topics):
    """A short plan for weak parts only. Nothing else is added."""
    sections = {section.get("title"): section
                for section in (material or {}).get("sections", [])}
    by_id = {section.get("id"): section
             for section in (material or {}).get("sections", [])}
    plan = []
    for topic in weak_topics or []:
        section = by_id.get(topic.get("section_id")) or sections.get(
            topic.get("section"), {})
        missed = list(dict.fromkeys(topic.get("missed_terms") or []))
        terms = missed or list(section.get("key_terms") or [])[:4]
        minutes = min(30, max(10, 8 + 6 * len(missed)))
        steps = [
            f"Read {topic['section']} again.",
            "Close it. Say the main idea aloud.",
        ]
        if terms:
            steps.append("Learn these words: " + ", ".join(terms) + ".")
        plan.append({
            "section": topic["section"],
            "section_id": topic.get("section_id"),
            "minutes": minutes,
            "missed_terms": missed,
            "key_terms": list(section.get("key_terms") or [])[:6],
            "steps": steps,
        })
    return plan


def done_studying_quiz(material, seed=0):
    """A test across the uploaded material after study time."""
    sections = material.get("sections") or []
    count = min(16, max(8, len(sections) * 2))
    return material_quiz(material, count=count, seed=seed)


def retest_quiz(material, weak_section_ids=None, weak_sections=None,
                seed=0):
    """A fresh test on weak parts only, until they are strong."""
    ids = list(weak_section_ids or [])
    titles = list(weak_sections or [])
    count = min(12, max(4, 3 * max(1, len(ids or titles))))
    return material_quiz(material, count=count, seed=seed,
                         section_ids=ids or None,
                         section_titles=titles if not ids else None)


def language_progress(learn_state, flashcards=None, attempts=None):
    """One honest STUDY view of how language learning is going."""
    import learn as learn_mod
    state = dict(learn_state or {})
    code = state.get("language", "es")
    level = state.get("level", "basic")
    cefr, focus = learn_mod.LEVELS.get(level, learn_mod.LEVELS["basic"])
    cards = [c for c in (flashcards or [])
             if " — in " in str(c.get("front", ""))]
    today = datetime.date.today().isoformat()
    due = sum(1 for c in cards if c.get("due", today) <= today)
    mastered = sum(1 for c in cards if int(c.get("box", 1)) >= 4)
    recent = list(attempts or [])[-5:]
    xp = int(state.get("xp") or 0)
    lessons = int(state.get("lessons_done") or 0)
    if lessons == 0:
        verdict = "Not started yet — one short talk lesson begins it."
        next_step = "Open LEARN and do today's phrases out loud."
    elif due:
        verdict = "Learning is moving; recall needs attention today."
        next_step = f"Review {due} language flashcard(s), then talk for 5 minutes."
    elif int(state.get("streak") or 0) >= 3:
        verdict = "Consistent — the streak is doing real work."
        next_step = "Try a roleplay one level harder than comfortable."
    else:
        verdict = "Started well; consistency is the next win."
        next_step = "One lesson tomorrow keeps the chain alive."
    return {
        "language": learn_mod.language_name(code), "code": code,
        "level": level, "cefr": cefr, "focus": focus,
        "goal": state.get("goal", "travel"),
        "streak": int(state.get("streak") or 0), "xp": xp,
        "lessons_done": lessons, "words": int(state.get("words") or 0),
        "flashcards": len(cards), "cards_due": due,
        "cards_mastered": mastered,
        "recent_quiz_percents": [a.get("percent") for a in recent
                                 if isinstance(a, dict)],
        "verdict": verdict, "next_step": next_step,
        "honest": ("Progress is practice evidence, not a certified "
                   "language exam result."),
    }
