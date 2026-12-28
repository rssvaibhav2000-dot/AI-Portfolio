"""PDF/CSV upload parsing for FINTRACE, standard library only.

PDF support is honest and bounded: it reads the *text layer* of a PDF
(FlateDecode or plain content streams, literal and hex strings, basic
ToUnicode maps). A scanned/image-only statement has no text layer and
needs OCR, which is not bundled -- that case raises a clear error
instead of returning empty findings.

Ledger rows are recovered from statement lines shaped like
``2026-12-26  Invoice to Acme   10,000.00`` (several date formats).
When a line carries two amounts, the last is treated as the running
balance and the second-last as the transaction amount, matching common
bank-statement layout. Every row cites its PDF text line.
"""

import re
import zlib

from .engine import FinTrace, parse_amount, parse_date

_DATE = (r"(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}"
         r"|\d{1,2}[./-]\d{1,2}[./-]\d{2,4})")
_AMOUNT = (r"[+-]?\(?\s*[€$£¥]?\s*"
           r"(?:\d{1,3}(?:[.,\s]\d{3})+(?:[.,]\d{2})?|\d+(?:[.,]\d{2})?)"
           r"\s*[€$£¥]?\s*\)?")
_LINE_RE = re.compile(
    r"^\s*(" + _DATE + r")\b[\s|]+(.+?)\s+(" + _AMOUNT + r")"
    r"(?:\s+(" + _AMOUNT + r"))?\s*$")


def _unescape(raw):
    out = bytearray()
    i = 0
    escapes = {ord("n"): 10, ord("r"): 13, ord("t"): 9,
               ord("b"): 8, ord("f"): 12,
               ord("("): 40, ord(")"): 41, ord("\\"): 92}
    while i < len(raw):
        byte = raw[i]
        if byte == 0x5C and i + 1 < len(raw):  # backslash
            nxt = raw[i + 1]
            if nxt in escapes:
                out.append(escapes[nxt])
                i += 2
            elif 48 <= nxt <= 55:  # up to 3 octal digits
                j = i + 1
                while j < len(raw) and j < i + 4 and 48 <= raw[j] <= 55:
                    j += 1
                out.append(int(raw[i + 1:j], 8) & 0xFF)
                i = j
            elif nxt in (10, 13):  # line continuation
                i += 2
                if nxt == 13 and i < len(raw) and raw[i] == 10:
                    i += 1
            else:
                out.append(nxt)
                i += 2
        else:
            out.append(byte)
            i += 1
    return bytes(out)


def _decode(raw, cmap):
    """Decode a PDF string's bytes to text."""
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", "replace")
    if cmap and len(raw) >= 2 and len(raw) % 2 == 0:
        codes = [int.from_bytes(raw[i:i + 2], "big")
                 for i in range(0, len(raw), 2)]
        if codes and sum(c in cmap for c in codes) >= len(codes) * 0.6:
            return "".join(cmap.get(c, "") for c in codes)
    if b"\x00" in raw and len(raw) % 2 == 0:
        try:
            return raw.decode("utf-16-be")
        except UnicodeDecodeError:
            pass
    return raw.decode("cp1252", "replace")


def _tounicode_map(streams):
    """Collect bfchar/bfrange mappings from ToUnicode CMaps, if any."""
    cmap = {}
    for stream in streams:
        if b"beginbf" not in stream:
            continue
        for src, dst in re.findall(
                rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", stream):
            try:
                cmap[int(src, 16)] = bytes.fromhex(
                    dst.decode()).decode("utf-16-be", "replace")
            except (ValueError, UnicodeDecodeError):
                continue
        for lo, hi, dst in re.findall(
                rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>",
                stream):
            try:
                start, end = int(lo, 16), int(hi, 16)
                base = int(dst, 16)
            except ValueError:
                continue
            if 0 <= end - start <= 512:
                for code in range(start, end + 1):
                    cmap[code] = chr(base + code - start)
    return cmap


def _streams(data):
    streams = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream",
                             data, re.S):
        raw = match.group(1)
        try:
            streams.append(zlib.decompress(raw))
        except zlib.error:
            streams.append(raw)
    return streams


_TOKEN_RE = re.compile(rb"""
    (?P<string>\((?:\\.|[^\\()])*\))
  | (?P<hex><[0-9A-Fa-f\s]*>)
  | (?P<array>\[(?:[^\[\]]|\((?:\\.|[^\\()])*\))*\])
  | (?P<number>[+-]?\d+(?:\.\d+)?)
  | (?P<op>[A-Za-z'"*]{1,3})
""", re.X)


def _array_text(raw, cmap):
    parts = []
    for match in re.finditer(rb"\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]*>",
                             raw):
        token = match.group(0)
        if token.startswith(b"("):
            parts.append(_decode(_unescape(token[1:-1]), cmap))
        else:
            hexed = re.sub(rb"\s", b"", token[1:-1])
            if len(hexed) % 2:
                hexed += b"0"
            parts.append(_decode(bytes.fromhex(hexed.decode()), cmap))
    return "".join(parts)


def extract_pdf_text(data):
    """Return the PDF's text layer as lines of text (may be empty)."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("PDF input must be bytes")
    if not bytes(data[:1024]).lstrip().startswith(b"%PDF-"):
        raise ValueError("not a PDF file (missing %PDF- header)")
    streams = _streams(bytes(data))
    cmap = _tounicode_map(streams)
    lines = []
    for stream in streams:
        if b"beginbf" in stream or b"Tj" not in stream and b"TJ" not in stream:
            continue
        current = ""
        operands = []

        def flush():
            nonlocal current
            if current.strip():
                lines.append(current.strip())
            current = ""

        for match in _TOKEN_RE.finditer(stream):
            kind = match.lastgroup
            token = match.group(0)
            if kind in ("string", "hex", "array", "number"):
                operands.append((kind, token))
                continue
            op = token.decode("latin-1")
            if op in ("Tj", "'", '"'):
                for okind, otoken in operands:
                    if okind == "string":
                        current += _decode(_unescape(otoken[1:-1]), cmap)
                    elif okind == "hex":
                        hexed = re.sub(rb"\s", b"", otoken[1:-1])
                        if len(hexed) % 2:
                            hexed += b"0"
                        current += _decode(
                            bytes.fromhex(hexed.decode()), cmap)
                if op in ("'", '"'):
                    flush()
            elif op == "TJ":
                for okind, otoken in operands:
                    if okind == "array":
                        current += _array_text(otoken, cmap)
            elif op in ("Td", "TD"):
                nums = [float(t) for k, t in operands if k == "number"]
                if len(nums) >= 2 and abs(nums[-1]) > 0.5:
                    flush()
                elif current and not current.endswith(" "):
                    current += " "
            elif op in ("T*", "ET"):
                flush()
            operands = []
        flush()
    return "\n".join(lines)


def rows_from_text(text, source="PDF"):
    """Recover ledger rows from statement text lines."""
    rows = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = _LINE_RE.match(line)
        if not match:
            continue
        date, description, first, second = match.groups()
        if parse_date(date) is None:
            continue
        # Two amounts: transaction + running balance (balance last).
        amount_raw = first
        try:
            amount = parse_amount(amount_raw, line=number)
        except ValueError:
            continue
        description = re.sub(r"\s+", " ", description).strip(" |-")
        if not description:
            continue
        rows.append({
            "line": number,
            "date": date,
            "description": description,
            "amount": amount,
            "entity": FinTrace._entity(description),
            "source": source,
        })
    return rows


def from_pdf(data):
    """Build a FinTrace from PDF bytes, or raise with the real reason."""
    text = extract_pdf_text(data)
    if not text.strip():
        raise ValueError(
            "no text layer found in this PDF — it looks scanned or "
            "image-only, and OCR is not bundled; upload a text-based "
            "statement PDF or a CSV instead")
    # Some generators embed a CSV table as text; prefer exact parsing.
    if any("amount" in line.lower() for line in text.splitlines()[:5]):
        try:
            trace = FinTrace.from_csv(text)
            if trace.rows:
                for row in trace.rows:
                    row["source"] = "PDF"
                return trace
        except ValueError:
            pass
    rows = rows_from_text(text)
    if not rows:
        raise ValueError(
            "PDF text was read but no ledger lines matched "
            "(expected lines like '2026-12-26 Description 1,000.00'); "
            "try the CSV export from your bank instead")
    return FinTrace(rows)


def from_upload(filename, data):
    """Build a FinTrace from an uploaded .pdf or .csv file."""
    name = str(filename or "").strip()
    lower = name.lower()
    if lower.endswith(".pdf"):
        return from_pdf(data), "pdf"
    if lower.endswith(".csv"):
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("CSV upload must be bytes")
        for encoding in ("utf-8-sig", "cp1252"):
            try:
                text = bytes(data).decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("CSV file is not readable text")
        trace = FinTrace.from_csv(text)
        if not trace.rows:
            raise ValueError("CSV contained a header but no data rows")
        return trace, "csv"
    raise ValueError(
        f"unsupported file {name!r}: upload a .pdf or .csv ledger")
