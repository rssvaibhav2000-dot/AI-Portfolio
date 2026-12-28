"""FINTRACE: forensic checks on CSV ledgers, local and evidence-cited.

Real checks only: duplicates, round/large/weekend anomalies, Benford
first-digit distribution, entity totals and reconciliation. Every
anomaly cites its CSV line so a human can verify it in the source file.
"""

import csv
import io
import math
import re
from collections import Counter, defaultdict
from datetime import datetime

RULES = [
    (r"salary|payroll", "income"),
    (r"rent|landlord", "housing"),
    (r"invoice|vendor|supplier", "vendor"),
    (r"tax|gst|vat", "tax"),
    (r"travel|hotel|flight", "travel"),
    (r"software|saas|subscription", "software"),
]

_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y")
_CURRENCY = "€$£¥"


def parse_amount(raw, line=None):
    """Parse a ledger amount, accepting common real-world formats.

    Handles currency symbols, thousands separators in both US
    (1,000.50) and European (1.000,50) styles, decimal commas (12,50)
    and accounting negatives ((1,000)). Raises ValueError on anything
    unparseable or non-finite instead of silently returning zero.
    """
    where = f" on CSV line {line}" if line is not None else ""
    if raw is None or str(raw).strip() == "":
        raise ValueError(f"missing amount{where}")
    text = str(raw).strip().replace("\u00a0", "").replace(" ", "")
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    text = text.strip(_CURRENCY)
    if text.startswith(("+", "-")):
        negative = negative or text[0] == "-"
        text = text[1:].strip(_CURRENCY)
    if not re.fullmatch(r"[0-9.,]+", text or ""):
        raise ValueError(f"unparseable amount {raw!r}{where}")
    if "," in text and "." in text:
        # The last separator is the decimal separator.
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        # 1,000 / 1,000,000 are thousands; 12,50 is a decimal comma.
        text = (text.replace(",", "")
                if re.fullmatch(r"\d{1,3}(,\d{3})+", text)
                else text.replace(",", "."))
    elif text.count(".") > 1:
        # 1.000.000 European thousands grouping.
        if not re.fullmatch(r"\d{1,3}(\.\d{3})+", text):
            raise ValueError(f"unparseable amount {raw!r}{where}")
        text = text.replace(".", "")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"unparseable amount {raw!r}{where}") from None
    if not math.isfinite(value):
        raise ValueError(f"non-finite amount {raw!r}{where}")
    return -value if negative else value


def parse_date(raw):
    """Return a date for common ledger formats, or None if unparseable."""
    text = str(raw or "").strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


class FinTrace:
    """Forensic checks over parsed ledger rows."""

    def __init__(self, rows):
        self.rows = list(rows)

    @classmethod
    def from_csv(cls, text):
        if not isinstance(text, str):
            raise TypeError("CSV input must be text")
        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
        if reader.fieldnames is None:
            raise ValueError("CSV has no header row")
        headers = {(name or "").strip().lower() for name in reader.fieldnames}
        if "amount" not in headers:
            raise ValueError(
                "CSV needs an 'amount' column; found: "
                + ", ".join(sorted(h for h in headers if h)))
        rows = []
        for raw in reader:
            # Physical start line, correct even when a quoted field
            # contains embedded newlines.
            embedded = sum(str(value).count("\n")
                           for value in raw.values() if value)
            line = reader.line_num - embedded
            row = {(key or "").strip().lower(): value
                   for key, value in raw.items() if key is not None}
            if all(value is None or str(value).strip() == ""
                   for value in row.values()):
                continue  # blank line, not a transaction
            description = str(row.get("description") or "").strip()
            entity = str(row.get("entity") or "").strip()
            rows.append({
                "line": line,
                "date": str(row.get("date") or "").strip(),
                "description": description,
                "amount": parse_amount(row.get("amount"), line=line),
                "entity": entity or cls._entity(description),
            })
        return cls(rows)

    @staticmethod
    def _entity(description):
        match = re.search(r"\b(?:to|from|payee)[: ]+([A-Z][A-Za-z& ]{2,30})",
                          description or "")
        return match.group(1).strip() if match else "unknown"

    def categorize(self):
        for row in self.rows:
            row["category"] = next(
                (category for pattern, category in RULES
                 if re.search(pattern, row["description"], re.I)),
                "other",
            )
        return self.rows

    def anomalies(self, threshold=10000):
        if (isinstance(threshold, bool)
                or not isinstance(threshold, (int, float))
                or not math.isfinite(threshold) or threshold < 0):
            raise ValueError("threshold must be a non-negative number")
        self.categorize()

        def duplicate_key(row):
            return (row["date"], round(row["amount"], 2),
                    re.sub(r"\s+", " ", row["description"].lower()).strip())

        seen = Counter(duplicate_key(row) for row in self.rows)
        out = []
        for row in self.rows:
            flags = []
            if abs(row["amount"]) >= threshold:
                flags.append("large_amount")
            if row["amount"] != 0 and row["amount"] % 1000 == 0:
                flags.append("round_amount")
            if seen[duplicate_key(row)] > 1:
                flags.append("duplicate")
            parsed = parse_date(row["date"])
            if parsed is None:
                flags.append("bad_date")
            elif parsed.weekday() >= 5:
                flags.append("weekend")
            if flags:
                out.append({**row, "flags": flags,
                            "citation": (f"{row.get('source', 'CSV')} "
                                         f"line {row['line']}")})
        return out

    def benford(self):
        """Observed vs expected first-digit frequencies (Benford's law)."""
        digits = Counter()
        for row in self.rows:
            amount = abs(row["amount"])
            if amount == 0 or not math.isfinite(amount):
                continue
            mantissa = amount / 10 ** math.floor(math.log10(amount))
            digits[str(min(9, max(1, int(mantissa))))] += 1
        total = sum(digits.values()) or 1
        return {
            digit: {
                "observed": round(digits.get(digit, 0) / total, 3),
                "expected": round(math.log10(1 + 1 / int(digit)), 3),
            }
            for digit in "123456789"
        }

    def categories(self):
        """Money in/out per category -- where did it actually go?"""
        self.categorize()
        grouped = defaultdict(lambda: {"total": 0.0, "count": 0})
        for row in self.rows:
            grouped[row["category"]]["total"] += row["amount"]
            grouped[row["category"]]["count"] += 1
        return {name: {"total": round(v["total"], 2), "count": v["count"]}
                for name, v in sorted(grouped.items(),
                                      key=lambda kv: kv[1]["total"])}

    def flag_counts(self, threshold=10000):
        counts = Counter()
        for anomaly in self.anomalies(threshold):
            counts.update(anomaly["flags"])
        return dict(counts)

    def entities(self):
        grouped = defaultdict(lambda: {"total": 0.0, "count": 0})
        for row in self.rows:
            grouped[row["entity"]]["total"] += row["amount"]
            grouped[row["entity"]]["count"] += 1
        return {
            entity: {"total": round(values["total"], 2),
                     "count": values["count"]}
            for entity, values in grouped.items()
        }

    def reconcile(self, expected_total):
        if (isinstance(expected_total, bool)
                or not isinstance(expected_total, (int, float))
                or not math.isfinite(expected_total)):
            raise ValueError("expected_total must be a finite number")
        total = round(sum(row["amount"] for row in self.rows), 2)
        difference = round(total - expected_total, 2)
        return {"total": total, "expected": expected_total,
                "difference": difference,
                "reconciled": abs(difference) < 0.01}

    def evidence_bundle(self):
        self.categorize()

        def timeline_key(row):
            parsed = parse_date(row["date"])
            return (parsed is None,
                    parsed.isoformat() if parsed else row["date"])

        return {"anomalies": self.anomalies(), "entities": self.entities(),
                "benford": self.benford(),
                "timeline": sorted(self.rows, key=timeline_key)}

    def report_md(self):
        bundle = self.evidence_bundle()
        lines = ["# FINTRACE evidence report", "",
                 f"Rows: {len(self.rows)}  "
                 f"Anomalies: {len(bundle['anomalies'])}", ""]
        for anomaly in bundle["anomalies"]:
            description = (anomaly["description"]
                           .replace("|", "\\|").replace("\n", " "))
            lines.append(
                f"- {anomaly['citation']}: {anomaly['date']} "
                f"{description} {anomaly['amount']} "
                f"[{', '.join(anomaly['flags'])}]"
            )
        lines += ["", "## Categories", ""]
        for name, values in self.categories().items():
            lines.append(f"- {name}: {values['total']} "
                         f"({values['count']} entries)")
        lines += ["", "## Entity totals", ""]
        for name, values in self.entities().items():
            lines.append(f"- {name}: {values['total']} "
                         f"({values['count']} entries)")
        return "\n".join(lines) + "\n"
