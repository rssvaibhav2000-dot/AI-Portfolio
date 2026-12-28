"""Prepared presentations & docs from a prompt (STUDY).

Template-built offline, brain-enhanced when a brain connector is
connected. Exports are real .pptx / .docx files built with the
standard library (Office files are zips of XML) plus Markdown.
References only ever come from sources the user logged — a deck
never invents citations.
"""

import html
import io
import json
import re
import zipfile


def build_deck(prompt, mode="student", slides=8, sources=None,
               brain_text=None):
    topic = re.sub(r"\s+", " ", str(prompt or "")).strip()
    if not topic:
        raise ValueError("a topic or prompt is needed")
    count = max(4, min(20, int(slides or 8)))
    sections = _parse_brain_outline(brain_text) if brain_text else []
    source = "brain" if sections else "template"
    if not sections:
        sections = _template_sections(topic, mode, count - 3)
    deck_slides = [{
        "title": topic[:90],
        "bullets": [f"A {mode} presentation, prepared with Aanvi",
                    "Plan, practise, cite — in your own words"],
        "notes": "Open with why this matters to your audience."}]
    deck_slides.append({
        "title": "What we will cover",
        "bullets": [section["title"] for section in sections[:6]],
        "notes": "Set expectations; invite questions at the end."})
    for section in sections[:count - 3]:
        deck_slides.append(section)
    deck_slides.append({
        "title": "Takeaways",
        "bullets": ["The one idea to remember",
                    "What you will do next",
                    "Questions welcome"],
        "notes": "End on your strongest point, not a summary dump."})
    refs = [s.get("reference") or s.get("title", "")
            for s in (sources or []) if isinstance(s, dict)]
    deck_slides.append({
        "title": "References",
        "bullets": refs or ["Add your sources in STUDY — Aanvi "
                             "never invents citations."],
        "notes": "Every claim above should trace to a source here."})
    return {"title": topic[:90], "mode": mode, "source": source,
            "slides": deck_slides}


def _template_sections(topic, mode, count):
    angles = {
        "student": ["Why it matters", "Key ideas", "Example",
                    "Common mistakes", "How to practise",
                    "Summary in your own words"],
        "research": ["Research question", "What is known",
                     "Gap in the literature", "Method",
                     "Findings so far", "Limits and next steps"],
        "professor": ["Learning goals", "Core concept",
                      "Worked example", "Student activity",
                      "Check understanding", "Further reading"],
    }.get(mode, ["Why it matters", "Key ideas", "Example",
                 "Discussion", "Next steps"])
    sections = []
    for angle in angles[:max(1, count)]:
        sections.append({
            "title": f"{angle}: {topic[:50]}",
            "bullets": [f"Your point about {angle.lower()} here",
                        "Evidence or example (cite it)",
                        "So what? One sentence"],
            "notes": f"Talk through {angle.lower()} in your own "
                     "words; replace these prompts with your work."})
    return sections


def _parse_brain_outline(text):
    if not text:
        return []
    match = re.search(r"\[.*\]", str(text), re.S)
    if not match:
        return []
    try:
        data = json.loads(match[0])
    except ValueError:
        return []
    sections = []
    for item in data if isinstance(data, list) else []:
        if isinstance(item, dict) and item.get("title"):
            sections.append({
                "title": str(item["title"])[:90],
                "bullets": [str(b)[:160] for b in
                            (item.get("bullets") or [])[:5]],
                "notes": str(item.get("notes") or "")[:400]})
    return sections


def brain_prompt(prompt, mode, slides):
    return (f"Create a {mode} presentation outline about: {prompt}. "
            f"Return ONLY a JSON array of {max(1, slides - 3)} "
            "objects, each {\"title\": str, \"bullets\": [3 short "
            "strings], \"notes\": str}. No invented citations, "
            "statistics or quotes. Mark anything uncertain as a "
            "question for the presenter to verify.")


def markdown(deck):
    lines = [f"# {deck['title']}", "",
             f"_Prepared with Aanvi ({deck['source']}). "
             "Replace prompts with your own work; cite sources._", ""]
    for index, slide in enumerate(deck["slides"], 1):
        lines.append(f"## {index}. {slide['title']}")
        lines += [f"- {bullet}" for bullet in slide["bullets"]]
        if slide.get("notes"):
            lines += ["", f"> Speaker notes: {slide['notes']}"]
        lines.append("")
    return "\n".join(lines)


def _esc(text):
    return html.escape(str(text), quote=True)


def pptx_bytes(deck):
    """Minimal valid .pptx: title + bullets per slide."""
    slides = deck["slides"]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        overrides = "".join(
            f'<Override PartName="/ppt/slides/slide{i}.xml" '
            'ContentType="application/vnd.openxmlformats-'
            'officedocument.presentationml.slide+xml"/>'
            for i in range(1, len(slides) + 1))
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/'
                   'vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/'
                   'xml"/>'
                   '<Override PartName="/ppt/presentation.xml" '
                   'ContentType="application/vnd.openxmlformats-'
                   'officedocument.presentationml.presentation.'
                   'main+xml"/>' + overrides + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/'
                   'relationships/officeDocument" '
                   'Target="ppt/presentation.xml"/></Relationships>')
        slide_ids = "".join(
            f'<p:sldId id="{255 + i}" r:id="rId{i}"/>'
            for i in range(1, len(slides) + 1))
        z.writestr("ppt/presentation.xml",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<p:presentation xmlns:p="http://schemas.'
                   'openxmlformats.org/presentationml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/'
                   'officeDocument/2006/relationships">'
                   f"<p:sldIdLst>{slide_ids}</p:sldIdLst>"
                   '<p:sldSz cx="9144000" cy="5143500"/>'
                   "</p:presentation>")
        rels = "".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.'
            'openxmlformats.org/officeDocument/2006/relationships/'
            f'slide" Target="slides/slide{i}.xml"/>'
            for i in range(1, len(slides) + 1))
        z.writestr("ppt/_rels/presentation.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships">'
                   + rels + "</Relationships>")
        for index, slide in enumerate(slides, 1):
            z.writestr(f"ppt/slides/slide{index}.xml",
                       _slide_xml(slide))
    return buffer.getvalue()


def _shape(shape_id, x, y, cx, cy, paragraphs, size):
    runs = "".join(
        f'<a:p><a:r><a:rPr lang="en" sz="{size}"/>'
        f"<a:t>{_esc(text)}</a:t></a:r></a:p>"
        for text in paragraphs)
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" '
            f'name="Text {shape_id}"/><p:cNvSpPr/><p:nvPr/>'
            "</p:nvSpPr><p:spPr><a:xfrm>"
            f'<a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/>'
            "</a:xfrm></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/>"
            f"{runs}</p:txBody></p:sp>")


def _slide_xml(slide):
    title = _shape(2, 457200, 274638, 8229600, 900000,
                   [slide["title"]], 3200)
    bullets = _shape(3, 685800, 1371600, 7772400, 3200000,
                     ["• " + b for b in slide["bullets"]], 2000)
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/'
            'presentationml/2006/main" xmlns:a="http://schemas.'
            'openxmlformats.org/drawingml/2006/main"><p:cSld>'
            f"<p:spTree>{title}{bullets}</p:spTree></p:cSld></p:sld>")


def docx_bytes(deck):
    buffer = io.BytesIO()
    paragraphs = []
    def para(text, style=None):
        style_xml = (f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>'
                     if style else "")
        paragraphs.append(
            f"<w:p>{style_xml}<w:r><w:t xml:space=\"preserve\">"
            f"{_esc(text)}</w:t></w:r></w:p>")
    para(deck["title"], "Title")
    para(f"Prepared with Aanvi ({deck['source']}). Replace prompts "
         "with your own work; cite your sources.")
    for slide in deck["slides"][1:]:
        para(slide["title"], "Heading1")
        for bullet in slide["bullets"]:
            para("• " + bullet)
        if slide.get("notes"):
            para("Speaker notes: " + slide["notes"])
    document = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.'
                'org/wordprocessingml/2006/main"><w:body>'
                + "".join(paragraphs) + "</w:body></w:document>")
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/'
                   'vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/'
                   'xml"/><Override PartName="/word/document.xml" '
                   'ContentType="application/vnd.openxmlformats-'
                   'officedocument.wordprocessingml.document.'
                   'main+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/'
                   'relationships/officeDocument" '
                   'Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", document)
    return buffer.getvalue()
