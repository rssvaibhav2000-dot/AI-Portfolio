"""STUDY latest web sources, kept apart from uploaded material.

Search uses free public search pages, read only. Snippets are leads,
never proof. Every source keeps its link and date when the result
shows one, and the student is told to open and check it.
"""

import datetime
import html
import ipaddress
import re
import urllib.error
import urllib.parse
import urllib.request

import study_materials

MONTHS = {name: index for index, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
     "oct", "nov", "dec"), 1)}
CHANGE_WORDS = (
    "new", "latest", "update", "updated", "revised", "revision",
    "guideline", "guidelines", "study finds", "researchers found",
    "announced", "launched", "changed", "change", "now shows",
)
GENERIC_TERMS = {
    "ago", "check", "classroom", "classrooms", "connect", "current",
    "day", "days", "found", "guidance", "guide", "helps", "hour",
    "hours", "latest", "plant", "teachers", "view",
    "month", "months", "new", "notes", "research", "researchers",
    "says", "study", "teaching", "today", "update", "updated",
    "week", "weeks", "year", "years", "yesterday",
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
    "oct", "nov", "dec", "january", "february", "march", "april",
    "june", "july", "august", "september", "october", "november",
    "december",
}


def _clean(value, limit=500):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def display_date(value):
    if not value:
        return "Date not shown"
    try:
        day = datetime.date.fromisoformat(str(value)[:10])
    except ValueError:
        return str(value)
    return day.strftime("%d %b %Y").lstrip("0")


def parse_date(text, today=None):
    """Find a result date. Return ISO date or None. Never guess."""
    today = today or datetime.date.today()
    text = _clean(text, 1200)
    match = re.search(r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})\b", text)
    if match:
        try:
            return datetime.date(*map(int, match.groups())).isoformat()
        except ValueError:
            pass
    match = re.search(
        r"\b(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[a-z]*\s+(20\d{2})\b", text, re.I)
    if match:
        try:
            return datetime.date(
                int(match[3]), MONTHS[match[2][:3].lower()],
                int(match[1])).isoformat()
        except ValueError:
            pass
    match = re.search(
        r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
        r"\s+(\d{1,2}),?\s+(20\d{2})\b", text, re.I)
    if match:
        try:
            return datetime.date(
                int(match[3]), MONTHS[match[1][:3].lower()],
                int(match[2])).isoformat()
        except ValueError:
            pass
    match = re.search(
        r"\b(\d+)\s+(hour|day|week|month|year)s?\s+ago\b", text, re.I)
    if match:
        amount = int(match[1])
        unit = match[2].lower()
        days = {"hour": 0, "day": amount, "week": amount * 7,
                "month": amount * 30, "year": amount * 365}[unit]
        return (today - datetime.timedelta(days=days)).isoformat()
    if re.search(r"\b(today|just now)\b", text, re.I):
        return today.isoformat()
    if re.search(r"\byesterday\b", text, re.I):
        return (today - datetime.timedelta(days=1)).isoformat()
    return None


def _public_link(url):
    url = _clean(url, 1000)
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not host:
        return ""
    if parts.username or parts.password:
        return ""
    if host == "localhost" or host.endswith(".local"):
        return ""
    try:
        if parts.port and parts.port not in (80, 443):
            return ""
    except ValueError:
        return ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return url
    if (address.is_private or address.is_loopback
            or address.is_link_local or address.is_reserved
            or address.is_multicast or address.is_unspecified):
        return ""
    return url


def normalise_sources(results, today=None, limit=8):
    today = today or datetime.date.today()
    sources, seen = [], set()
    for result in results or []:
        url = _public_link(result.get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        title = _clean(result.get("title"), 180) or "Web source"
        snippet = _clean(result.get("snippet"), 420)
        date = result.get("date") or parse_date(
            title + " " + snippet, today=today)
        if date:
            try:
                date = datetime.date.fromisoformat(str(date)[:10]).isoformat()
            except ValueError:
                date = None
        snippet = re.sub(
            r"^(?:\d{1,2}\s+[A-Za-z]{3,9}\s+20\d{2}|"
            r"[A-Za-z]{3,9}\s+\d{1,2},?\s+20\d{2}|"
            r"20\d{2}[-/]\d{1,2}[-/]\d{1,2}|"
            r"\d+\s+(?:hour|day|week|month|year)s?\s+ago|"
            r"today|yesterday)[.:]?\s+", "", snippet, flags=re.I)
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        site = host[4:] if host.startswith("www.") else host
        sources.append({
            "title": title,
            "url": url,
            "site": site,
            "snippet": snippet,
            "date": date,
            "date_label": display_date(date),
            "checked_on": today.isoformat(),
            "checked_label": display_date(today.isoformat()),
            "source_kind": "latest_web",
        })
    sources.sort(key=lambda item: (item["date"] is None,
                                   -(datetime.date.fromisoformat(
                                       item["date"]).toordinal()
                                     if item["date"] else 0)))
    return sources[:limit]


def search_latest(query, opener=None):
    """Search public pages. Return raw result rows for normalising."""
    from aanvi import buywise_search

    query = _clean(query, 180)
    if len(query) < 2:
        raise ValueError("Tell me the topic first.")
    asked = query
    if not re.search(r"\b(latest|new|update|current|today|202\d)\b",
                     query, re.I):
        asked += " latest update"
    last_error = None
    for template in buywise_search._SEARCH_PAGES:
        url = template.format(q=urllib.parse.quote_plus(asked))
        try:
            markup = buywise_search._fetch(url, opener=opener)
        except ValueError as exc:
            last_error = exc
            continue
        results = buywise_search.parse_results(markup)
        if results:
            return results
    if last_error is not None:
        raise last_error
    return []


def fetch_source_date(url, opener=None, today=None):
    """Read a public source page for its published date, if shown."""
    from aanvi.browser_checks import validate_public_url, _ValidatingRedirect

    today = today or datetime.date.today()
    url = validate_public_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (compatible; "
                      "AanviStudy/1.0; personal study check; read only)",
                      "Accept": "text/html"})
    open_url = opener or urllib.request.build_opener(
        _ValidatingRedirect()).open
    with open_url(request, timeout=8) as response:
        final = response.geturl()
        validate_public_url(final)
        raw = response.read(256 * 1024 + 1)[:256 * 1024]
    markup = raw.decode("utf-8", "replace")
    patterns = (
        r"<meta[^>]+(?:property|name)=[\"'](?:article:published_time|"
        r"date|dc\.date|publishdate|pubdate)[\"'][^>]+content=[\"']"
        r"([^\"']+)[\"']",
        r"<meta[^>]+content=[\"']([^\"']+)[\"'][^>]+(?:property|name)="
        r"[\"'](?:article:published_time|date|dc\.date|publishdate|"
        r"pubdate)[\"']",
        r"[\"']datePublished[\"']\s*:\s*[\"']([^\"']+)[\"']",
        r"<time[^>]+datetime=[\"']([^\"']+)[\"']",
    )
    for pattern in patterns:
        match = re.search(pattern, markup, re.I)
        if not match:
            continue
        value = html.unescape(match[1]).strip()
        date = None
        iso = re.search(r"(20\d{2})-(\d{1,2})-(\d{1,2})", value)
        if iso:
            try:
                date = datetime.date(*map(int, iso.groups()))
            except ValueError:
                date = None
        if date is None:
            parsed = parse_date(value, today=today)
            date = (datetime.date.fromisoformat(parsed)
                    if parsed else None)
        if date and date <= today + datetime.timedelta(days=1):
            return date.isoformat()
    return None


def enrich_source_dates(sources, fetch_fn=None, today=None):
    """Fill missing dates from source pages. Failures stay undated."""
    today = today or datetime.date.today()
    finder = fetch_fn or fetch_source_date
    for source in sources[:6]:
        if source.get("date"):
            continue
        try:
            date = finder(source["url"], today=today)
        except Exception:
            date = None
        if date:
            source["date"] = date
            source["date_label"] = display_date(date)
    sources.sort(key=lambda item: (item["date"] is None,
                                   -(datetime.date.fromisoformat(
                                       item["date"]).toordinal()
                                     if item["date"] else 0)))
    return sources


def material_side(material):
    if not material:
        return {
            "title": "No material uploaded",
            "sections": [],
            "key_terms": [],
            "points": [],
            "note": "Add notes if you want a side by side check.",
        }
    points = []
    for section in material.get("sections") or []:
        sentences = section.get("sentences") or []
        if sentences:
            points.append({
                "section": section.get("title") or "Your material",
                "text": _clean(sentences[0], 320),
            })
        if len(points) >= 4:
            break
    return {
        "title": material.get("title") or "Your material",
        "uploaded": material.get("uploaded"),
        "uploaded_label": display_date(material.get("uploaded"))
        if material.get("uploaded") else "",
        "sections": [section.get("title") for section in
                     material.get("sections") or []],
        "key_terms": list(material.get("key_terms") or [])[:14],
        "points": points,
        "note": "Only your uploaded material sits here.",
    }


def topic_for(material=None, typed="", assignment=None):
    typed = _clean(typed, 180)
    if typed:
        return typed
    if assignment:
        bits = [assignment.get("subject"), assignment.get("title")]
        topic = _clean(" ".join(str(bit) for bit in bits if bit), 180)
        if topic:
            return topic
    if material:
        subject = _clean(material.get("subject"), 80)
        title = _clean(material.get("title"), 140)
        bits = [title] if subject and subject.lower() in title.lower() \
            else [subject, title]
        topic = _clean(" ".join(str(bit) for bit in bits if bit), 180)
        if topic:
            return topic
        terms = list(material.get("key_terms") or [])[:4]
        if terms:
            return " ".join(terms)
    return ""


def _terms(text):
    return set(study_materials.key_terms(text, 80))


def compare(material, sources, today=None):
    today = today or datetime.date.today()
    material_text = ""
    if material:
        material_text = " ".join(
            [material.get("title") or ""]
            + list(material.get("key_terms") or [])
            + [section.get("title") or "" for section in
               material.get("sections") or []]
            + [sentence for section in material.get("sections") or []
               for sentence in (section.get("sentences") or [])[:8]])
    known = _terms(material_text)
    web_text = " ".join(source["title"] + " " + source["snippet"]
                        for source in sources)
    web_terms = [term for term in study_materials.key_terms(web_text, 40)
                 if term not in known and term not in GENERIC_TERMS]
    uploaded = (material or {}).get("uploaded")
    changed = []
    for source in sources:
        reasons = []
        if uploaded and source.get("date") and source["date"] > uploaded:
            reasons.append("Dated after your material")
        lower = (source["title"] + " " + source["snippet"]).lower()
        if any(word in lower for word in CHANGE_WORDS):
            reasons.append("Words point to an update")
        fresh = [term for term in study_materials.key_terms(lower, 20)
                 if term not in known
                 and term not in GENERIC_TERMS][:4]
        if fresh:
            reasons.append("New words to check: " + ", ".join(fresh))
        if reasons:
            changed.append({
                "title": source["title"],
                "date": source.get("date"),
                "date_label": source["date_label"],
                "url": source["url"],
                "reasons": reasons,
                "note": "Open it before you trust or cite it.",
            })
    focus = []
    for term in web_terms[:5]:
        focus.append("Check " + term + " in the newest source.")
    for item in changed[:3]:
        focus.append("Compare your notes with " + item["title"] + ".")
    if sources and not focus:
        focus.append("Read the newest source. Mark what differs.")
    if not sources:
        focus.append("Keep studying your material. Try the web later.")
    return {
        "changed": changed[:6],
        "new_terms": web_terms[:12],
        "focus": list(dict.fromkeys(focus))[:6],
        "note": ("This is a check list from snippets. "
                 "It is not proof that your material is wrong."),
    }


def _web_quiz(sources, count=3):
    quiz = []
    all_terms = []
    for source in sources:
        all_terms.extend(study_materials.key_terms(
            source["title"] + " " + source["snippet"], 12))
    all_terms = list(dict.fromkeys(all_terms))
    for source in sources:
        if len(quiz) >= count:
            break
        text = source["snippet"] or source["title"]
        terms = [term for term in study_materials.key_terms(text, 10)
                 if re.search(r"\b" + re.escape(term) + r"\b", text, re.I)]
        if not terms or len(all_terms) < 4:
            continue
        term = terms[0]
        choices = [item for item in all_terms if item != term][:3] + [term]
        front = re.sub(r"\b" + re.escape(term) + r"\b", "_____",
                       text, count=1, flags=re.I)
        quiz.append({
            "id": "web" + str(len(quiz) + 1),
            "source_kind": "latest_web",
            "source_label": "Latest from the web",
            "section": source["title"],
            "front": "Fill the missing word: " + _clean(front, 360),
            "choices": sorted(set(choices)),
            "answer": term,
            "explain": "Check the source before you rely on this.",
            "url": source["url"],
            "date": source.get("date"),
            "date_label": source["date_label"],
        })
    return quiz


def mixed_quiz(material, sources):
    quiz = []
    if material:
        try:
            for item in study_materials.material_quiz(material, 4):
                quiz.append({
                    **item,
                    "id": "material" + str(item["id"]),
                    "source_kind": "material",
                    "source_label": "From your material",
                })
        except ValueError:
            pass
    quiz.extend(_web_quiz(sources, 3))
    return quiz


def citation_line(source, checked_on):
    date = source.get("date_label") or "Date not shown"
    return (
        source["title"] + ". " + source["site"] + ". " + date
        + ". Checked " + display_date(checked_on) + ". " + source["url"])


def record_sources(study, result, next_id):
    """Add web leads to the STUDY source log once each."""
    import study as study_mod

    known = {item.get("url") for item in study.get("sources", [])}
    added = []
    for source in result.get("latest_web") or []:
        if source.get("url") in known:
            continue
        entry = {
            "id": next_id(),
            "author": "",
            "year": str(source.get("date") or "")[:4],
            "title": source.get("title") or "Web source",
            "source": source.get("site") or "",
            "url": source.get("url") or "",
            "date": source.get("date"),
            "date_label": source.get("date_label"),
            "checked_on": result.get("checked_on"),
            "notes": "Latest web source. Open and check it yourself.",
            "reference": citation_line(source, result.get("checked_on")),
        }
        entry["check"] = study_mod.source_check(entry)
        study.setdefault("sources", []).append(entry)
        known.add(source.get("url"))
        added.append(entry)
    return added


def assignment_support(assignment, material, sources, comparison,
                       checked_on):
    title = _clean((assignment or {}).get("title"), 180) or "Assignment"
    subject = _clean((assignment or {}).get("subject"), 120)
    outline = [
        "State your question and your claim in your own words.",
        "Use your material first. Name each section you rely on.",
    ]
    if sources:
        outline.append(
            "Add the newest checked source where it changes or "
            "supports your claim. Cite it at that point.")
        outline.append(
            "Say what is newer, what still agrees, and what you "
            "could not verify.")
    else:
        outline.append(
            "No web source was found this time. Do not invent one.")
    outline.extend([
        "Add a counterpoint and answer it with evidence.",
        "Close with your own judgement. Check every citation.",
    ])
    flags = []
    for item in comparison.get("changed") or []:
        flags.append({
            "title": item["title"],
            "date_label": item["date_label"],
            "url": item["url"],
            "note": "Newer point to check before you finalise.",
        })
    return {
        "title": title,
        "subject": subject,
        "outline": outline,
        "plan": [
            "Plan the answer.",
            "Check latest sources.",
            "Outline with citations.",
            "Draft in your own words.",
            "Check facts, dates and links.",
        ],
        "flags": flags,
        "citations": [citation_line(source, checked_on)
                      for source in sources],
        "material_title": (material or {}).get("title") or "",
        "honesty": ("Use this to plan, outline, explain and cite. "
                    "Do not copy web text as your work."),
    }


def bring_up_to_date(topic="", material=None, assignment=None,
                     search_fn=None, fetch_fn=None, today=None):
    today = today or datetime.date.today()
    topic = topic_for(material, topic, assignment)
    if not topic:
        raise ValueError("Upload material or type a topic first.")
    side = material_side(material)
    status = "ok"
    message = "Latest sources found. Open each one before you cite it."
    try:
        finder = search_fn or search_latest
        sources = normalise_sources(finder(topic), today=today)
        if search_fn is None or fetch_fn is not None:
            sources = enrich_source_dates(
                sources, fetch_fn=fetch_fn, today=today)
    except Exception as exc:
        sources = []
        status = "offline"
        message = ("I could not reach the web just now. "
                   "Your material still works. Try again when online.")
        detail = _clean(exc, 180)
        if detail:
            message += " " + detail
    if status == "ok" and not sources:
        status = "no_results"
        message = ("No clear web source came back. "
                   "Your material still works. Try simpler words.")
    comparison = compare(material, sources, today=today)
    result = {
        "topic": topic,
        "status": status,
        "message": message,
        "checked_on": today.isoformat(),
        "checked_label": display_date(today.isoformat()),
        "from_material": side,
        "latest_web": sources,
        "changed": comparison["changed"],
        "new_terms": comparison["new_terms"],
        "focus": comparison["focus"],
        "comparison_note": comparison["note"],
        "quiz": mixed_quiz(material, sources),
        "note": ("Search snippets can be old or wrong. "
                 "Check the source and date yourself."),
    }
    if assignment is not None:
        result["assignment_support"] = assignment_support(
            assignment, material, sources, comparison, today.isoformat())
    return result


def latest_request(text):
    """Return topic text, empty for material, or None if not this ask."""
    raw = _clean(text, 300).strip(" .?!")
    low = raw.lower()
    patterns = (
        r"^(?:please )?(?:bring me up to date|get me up to date|"
        r"update me)(?: on| about)?\s*(.*)$",
        r"^(?:latest|newest|current)(?: information| info| sources?|"
        r" updates?)? (?:on|about|for) (.+)$",
        r"^(?:what is|what's|whats) new (?:in|on|about) (.+)$",
        r"^(?:what changed|any updates?) (?:in|on|about) (.+)$",
        r"^(?:latest sources?|up to date sources?) for (?:my )?"
        r"assignment(?: on| about)?\s*(.*)$",
        r"^(?:help (?:me )?with (?:my )?assignment)(?: on| about)?"
        r"\s*(.*)$",
    )
    for pattern in patterns:
        match = re.match(pattern, raw, re.I)
        if match:
            topic = _clean(match[1], 180).strip(" .?!")
            if topic.lower() in ("my material", "this material",
                                 "my notes", "this topic", "it",
                                 "my assignment", "the assignment"):
                return ""
            return topic
    if low in ("bring me up to date", "latest on my material",
               "latest from the web", "up to date",
               "what is new in this topic"):
        return ""
    return None
