"""Due payments: spotted in Gmail or told to Aanvi, paid by the user.

Security line, deliberately hard: Aanvi never links a bank, never
stores bank credentials, card numbers or a full IBAN, and never
moves money. A due payment is only a record (who, how much, when,
reference, where she heard it). Approving one prepares a *bank
handoff* -- a plain sheet the user checks against the invoice and
types into their own bank app, confirming there with their own
PIN/biometric, which Aanvi never sees. Then the user marks it paid
here. Anything that would actually pay needs a licensed bank /
payment provider and its own security review; this module is the
safe half: never miss a bill, never hand over the keys.
"""

import datetime
import re

CURRENCIES = {"€": "EUR", "eur": "EUR", "$": "USD", "usd": "USD",
              "₹": "INR", "inr": "INR", "rs": "INR", "£": "GBP",
              "gbp": "GBP"}
SYMBOLS = {"EUR": "€", "USD": "$", "INR": "₹", "GBP": "£"}

_IBAN_RE = re.compile(
    r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b")
_AMOUNT_RE = re.compile(
    r"(€|\$|₹|£|eur|usd|inr|rs\.?|gbp)\s*"
    r"(\d{1,3}(?:[.,\s]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
    r"|(\d{1,3}(?:[.,\s]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
    r"\s*(€|\$|₹|£|eur\b|usd\b|inr\b|rs\.?\b|gbp\b)", re.I)
_MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
_MONTHS.update({m[:3]: n for m, n in list(_MONTHS.items())})
_BILL_WORDS = ("invoice", "bill", "payment due", "amount due", "due date",
               "rechnung", "zahlung", "fälligkeit", "faelligkeit",
               "outstanding", "balance due", "pay by", "reminder")


def redact_secrets(text):
    """Full IBANs / long digit runs never survive into a record."""
    text = _IBAN_RE.sub("[iban hidden]", str(text or ""))
    return re.sub(r"\b\d{12,19}\b", "[number hidden]", text)


def iban_last4(text):
    match = _IBAN_RE.search(str(text or "").upper())
    if not match:
        return ""
    compact = re.sub(r"\s", "", match.group(0))
    return compact[-4:] if len(compact) >= 8 else ""


def _amount_value(raw):
    raw = raw.replace(" ", "").replace("\u00a0", "")
    if "," in raw and "." in raw:
        # 1.234,56 (EU) or 1,234.56 (US): last separator is decimal.
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        head, _, tail = raw.rpartition(",")
        raw = head.replace(",", "") + "." + tail \
            if len(tail) <= 2 else raw.replace(",", "")
    elif raw.count(".") > 1 or ("." in raw
                                and len(raw.rsplit(".", 1)[1]) == 3):
        raw = raw.replace(".", "")
    try:
        return round(float(raw), 2)
    except ValueError:
        return None


def parse_amount(text):
    """First currency amount in text -> (amount, currency) or None."""
    best = None
    for match in _AMOUNT_RE.finditer(str(text or "")):
        cur = (match.group(1) or match.group(4) or "").lower().rstrip(".")
        raw = match.group(2) or match.group(3) or ""
        value = _amount_value(raw)
        if value and value > 0:
            candidate = (value, CURRENCIES.get(cur, "EUR"))
            # Prefer an amount near due/total words.
            window = str(text)[max(0, match.start() - 60):
                               match.end() + 30].lower()
            score = sum(w in window for w in
                        ("due", "total", "amount", "pay", "balance",
                         "rechnung", "betrag"))
            if best is None or score > best[0]:
                best = (score, candidate)
    return best[1] if best else None


def parse_due_date(text, today=None):
    today = today or datetime.date.today()
    low = str(text or "").lower()
    if "day after tomorrow" in low:
        return (today + datetime.timedelta(days=2)).isoformat()
    if "tomorrow" in low:
        return (today + datetime.timedelta(days=1)).isoformat()
    match = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", low)
    if match:
        try:
            return datetime.date(int(match[1]), int(match[2]),
                                 int(match[3])).isoformat()
        except ValueError:
            pass
    match = re.search(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", low)
    if match:
        try:
            return datetime.date(int(match[3]), int(match[2]),
                                 int(match[1])).isoformat()
        except ValueError:
            pass
    match = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+("
        + "|".join(sorted(_MONTHS, key=len, reverse=True))
        + r")(?:\s+(\d{4}))?\b", low)
    if not match:
        match = re.search(
            r"\b(" + "|".join(sorted(_MONTHS, key=len, reverse=True))
            + r")\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b", low)
        if match:
            day, month = int(match[2]), _MONTHS[match[1]]
            year = int(match[3]) if match[3] else today.year
            try:
                due = datetime.date(year, month, day)
            except ValueError:
                return None
            if not match[3] and due < today:
                due = due.replace(year=year + 1)
            return due.isoformat()
        return None
    day, month = int(match[1]), _MONTHS[match[2]]
    year = int(match[3]) if match[3] else today.year
    try:
        due = datetime.date(year, month, day)
    except ValueError:
        return None
    if not match[3] and due < today:
        due = due.replace(year=year + 1)
    return due.isoformat()


def _clean_payee(name):
    name = redact_secrets(name or "")
    name = re.sub(r"\s+", " ", name).strip(" .,:;-–—\"'")
    name = re.sub(r"^(the|a|an)\s+", "", name, flags=re.I)
    return name[:80]


def parse_payee(text, sender=""):
    low = str(text or "")
    patterns = [
        r"\bowe\s+(.+?)\s+(?:€|\$|₹|£|\d)",
        r"\bpay\s+(.+?)\s+(?:€|\$|₹|£|\d)",
        r"\bbill from\s+(.+?)(?:\s+for\b|\s+due\b|[.,]|$)",
        r"\binvoice from\s+(.+?)(?:\s+for\b|\s+due\b|[.,]|$)",
        r"\bpayment to\s+(.+?)(?:\s+for\b|\s+due\b|[.,]|$)",
        r"^(.+?)\s+(?:invoice|bill|rechnung)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, low, re.I | re.M)
        if match:
            payee = _clean_payee(match.group(1))
            if 1 < len(payee) <= 80 and not re.search(
                    r"\b(invoice|bill|payment|amount|due)\b", payee, re.I):
                return payee
    if sender:
        name = re.sub(r"<[^>]*>", "", sender).strip(" \"'")
        if name and "@" not in name:
            return _clean_payee(name)
        domain = re.search(r"@([\w.-]+)", sender)
        if domain:
            return _clean_payee(domain.group(1).split(".")[0].title())
    return ""


def parse_reference(text):
    match = re.search(
        r"\b(?:invoice|bill|ref(?:erence)?|order|account|"
        r"rechnungs?nummer|kundennummer)\s*(?:no\.?|number|#|:)?\s*"
        r"([A-Za-z0-9][A-Za-z0-9\-/]{2,30})", str(text or ""), re.I)
    if match and match.group(1).lower() not in (
            "due", "from", "for", "total", "amount"):
        return match.group(1)[:40]
    return ""


def looks_like_bill(text):
    low = str(text or "").lower()
    return any(word in low for word in _BILL_WORDS)


def parse_payment_text(text, source="told", sender="", subject="",
                       message_id="", today=None):
    """One bill-shaped text -> due-payment fields, or None.

    Needs an amount; a due date is welcome but not required (the
    dashboard shows it as 'no date yet' rather than inventing one).
    """
    combined = " ".join(x for x in (subject, text) if x)
    found = parse_amount(combined)
    if not found:
        return None
    amount, currency = found
    return {
        "payee": parse_payee(combined, sender) or "Unknown payee",
        "amount": amount, "currency": currency,
        "due": parse_due_date(combined, today),
        "reference": parse_reference(combined),
        "iban_last4": iban_last4(combined),
        "source": source if source in ("gmail", "told", "manual")
        else "told",
        "source_detail": redact_secrets(
            (subject or sender or "")[:160]),
        "message_id": str(message_id or "")[:120],
    }


def format_amount(amount, currency="EUR"):
    symbol = SYMBOLS.get(currency, currency + " ")
    return f"{symbol}{float(amount):,.2f}"


def handoff_sheet(payment):
    """The bank handoff: what to check and type in your own bank.

    Plain text, copyable. It is not a payment instruction to any
    system -- no link, no QR, no prefilled transfer. The user opens
    their bank themselves and confirms there.
    """
    lines = [
        "Bank handoff — pay this in your own bank app",
        f"Payee: {payment.get('payee') or 'Unknown payee'}",
        "Amount: " + format_amount(payment.get("amount") or 0,
                                   payment.get("currency") or "EUR"),
    ]
    if payment.get("due"):
        lines.append(f"Due: {payment['due']}")
    if payment.get("reference"):
        lines.append(f"Reference: {payment['reference']}")
    if payment.get("iban_last4"):
        lines.append("Payee IBAN ends: …" + payment["iban_last4"]
                     + " (check the full IBAN on the invoice — "
                       "Aanvi never stores it)")
    lines += [
        "",
        "1. Open your bank app yourself (Aanvi never links your bank).",
        "2. Check payee, amount and reference against the invoice.",
        "3. Confirm in the bank with your PIN / fingerprint — "
        "Aanvi never sees it.",
        "4. Come back and tap Mark paid here.",
    ]
    return "\n".join(lines)
