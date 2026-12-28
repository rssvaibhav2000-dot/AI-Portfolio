"""NEAR / WORLDLENS / BUYWISE / OVERLAY as honest local features in AANVI.

Small, real, local implementations. None of them sends, pays, locates
or records anything; NEAR sharing is consent-gated by design.
"""

import math
import re


class Near:
    """Shared-life space for two people: consent-gated, no surveillance."""

    def __init__(self):
        self.items = []
        self.consent = {}

    def set_consent(self, person, ok):
        if not isinstance(person, str) or not person.strip():
            raise ValueError("person must be a non-empty string")
        self.consent[person] = bool(ok)

    def share(self, person, kind, text):
        if not isinstance(person, str) or not person.strip():
            raise ValueError("person must be a non-empty string")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if not self.consent.get(person):
            return {"shared": False, "reason": "consent_required"}
        self.items.append({"person": person, "kind": str(kind),
                           "text": text})
        return {"shared": True}

    def timeline(self):
        return [dict(item) for item in self.items]


GLOSSARY = {
    "ausgang": "exit",
    "bahnhof": "station",
    "rechnung": "bill",
    "danke": "thank you",
    "panik": "panic",
    "dhanyavadalu": "thank you (Telugu roman)",
    "shukriya": "thank you (Hindi roman)",
}


def worldlens(text):
    """Glossary lookup for known words in text; unknown words are skipped."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    found = {}
    for raw in text.lower().split():
        word = raw.strip(".,!?;:\"'()[]")
        if word in GLOSSARY:
            found[word] = GLOSSARY[word]
    return found


def buywise(offers):
    """Rank offers by delivered total (price + shipping), best first.

    Each offer is a dict with numeric ``price`` and optional
    ``shipping`` and ``rating``. Ties on total break toward the higher
    rating. Inputs are not mutated; results carry a rounded ``total``.
    """
    ranked = []
    for index, offer in enumerate(offers):
        if not isinstance(offer, dict) or "price" not in offer:
            raise ValueError(f"offer {index} must be a dict with a price")
        price = offer["price"]
        shipping = offer.get("shipping", 0)
        for label, value in (("price", price), ("shipping", shipping)):
            if (isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value) or value < 0):
                raise ValueError(
                    f"offer {index} {label} must be a non-negative number")
        rating = offer.get("rating")
        if rating is not None and (isinstance(rating, bool)
                                   or not isinstance(rating, (int, float))
                                   or not math.isfinite(rating)):
            raise ValueError(f"offer {index} rating must be a number")
        ranked.append({**offer, "total": round(price + shipping, 2)})
    return sorted(
        ranked,
        key=lambda offer: (offer["total"], -(offer.get("rating") or 0)),
    )


def overlay_card(title, lines, width=42):
    """Render a fixed-width text card, e.g. for a glasses-style overlay."""
    if isinstance(width, bool) or not isinstance(width, int) or width < 8:
        raise ValueError("width must be an integer of at least 8")
    body = [str(title).upper(), ""] + [str(line) for line in lines]
    inner = width - 4
    return "\n".join(
        "│ " + re.sub(r"\s+", " ", line).ljust(inner)[:inner] + " │"
        for line in body
    )
