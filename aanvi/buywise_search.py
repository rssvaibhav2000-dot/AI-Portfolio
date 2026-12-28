"""BUYWISE live product search: text what you want, get real offers.

The user types a product ("wireless earbuds under 50"). Aanvi asks a
free, no-key public search page (DuckDuckGo's HTML results) for shops
selling it, reads the result links and snippets, pulls the price (and
delivery cost when the snippet states it) out of each result, and
ranks everything by delivered total -- price plus delivery -- so the
cheapest sticker price does not win by hiding expensive shipping.

Honest rails, same as the background browser:

* read-only GET of a public search page; no login, no cookies, no
  form filling, no CAPTCHA solving, no buying -- the user opens the
  shop link and decides;
* prices come from search snippets, so they can be stale: every offer
  carries its shop URL and the reply says to check the price there;
* delivery is only counted when the snippet states it (free delivery,
  or an amount). When it does not, the offer is marked
  ``shipping_known: False`` and its total is the price alone -- never
  an invented delivery cost;
* no result with a readable price means no ranking is faked: the
  links found are returned unpriced so the user can look themselves.
"""

import html
import re
import urllib.error
import urllib.parse
import urllib.request

from .browser_checks import validate_public_url, _ValidatingRedirect

MAX_BYTES = 512 * 1024
TIMEOUT_SECONDS = 12
MAX_OFFERS = 12
USER_AGENT = ("Mozilla/5.0 (compatible; AanviBuywise/1.0; "
              "personal price search; read-only)")

_SEARCH_PAGES = (
    "https://search.brave.com/search?q={q}&country=de",
    "https://html.duckduckgo.com/html/?q={q}",
    "https://www.bing.com/search?q={q}",
    "https://lite.duckduckgo.com/lite/?q={q}",
)
_INTERNAL_HOSTS = ("duckduckgo.com", "brave.com", "bing.com",
                   "microsoft.com", "google.com", "facebook.com",
                   "youtube.com", "instagram.com", "tiktok.com",
                   "hackerone.com")

_CURRENCY = {"€": "EUR", "eur": "EUR", "$": "USD", "usd": "USD",
             "£": "GBP", "gbp": "GBP", "₹": "INR", "rs": "INR",
             "inr": "INR"}
_AMOUNT = r"\d{1,3}(?:[.,\s]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?"
_PRICE_RE = re.compile(
    r"(€|eur|\$|usd|£|gbp|₹|rs\.?|inr)\s*(" + _AMOUNT + r")"
    r"|(" + _AMOUNT + r")\s*(€|eur|\$|usd|£|gbp|₹|inr)(?![a-z])",
    re.I)
_FREE_SHIPPING_RE = re.compile(
    r"free\s+(?:shipping|delivery)|kostenloser?\s+versand|"
    r"versandkostenfrei|gratis\s+versand|free\s+postage", re.I)
_SHIPPING_RE = re.compile(
    r"(?:\+|plus)\s*(€|eur|\$|usd|£|gbp|₹|inr)?\s*(" + _AMOUNT + r")"
    r"\s*(€|eur|\$|usd|£|gbp|₹|inr)?\s*"
    r"(?:shipping|delivery|versand|postage)"
    r"|(?:shipping|delivery|versand(?:kosten)?|postage)\s*[:+]?\s*"
    r"(€|eur|\$|usd|£|gbp|₹|inr)?\s*(" + _AMOUNT + r")"
    r"\s*(€|eur|\$|usd|£|gbp|₹|inr)?",
    re.I)


def _amount_value(raw):
    """'1.234,56' / '1,234.56' / '49,99' / '49.99' -> float or None."""
    text = re.sub(r"\s", "", str(raw or ""))
    if not text:
        return None
    if "," in text and "." in text:
        decimal = "," if text.rfind(",") > text.rfind(".") else "."
        text = text.replace("." if decimal == "," else ",", "")
        text = text.replace(decimal, ".")
    elif "," in text:
        head, _, tail = text.rpartition(",")
        text = (head.replace(",", "") + "." + tail
                if len(tail) <= 2 else text.replace(",", ""))
    elif text.count(".") > 1 or ("." in text
                                 and len(text.rsplit(".", 1)[1]) == 3
                                 and len(text.split(".")[0]) <= 3):
        text = text.replace(".", "")
    try:
        value = float(text)
    except ValueError:
        return None
    return value if 0 < value < 10_000_000 else None


def parse_price(text):
    """Product (amount, currency) stated in text, or (None, None).

    Skips delivery amounts (that is parse_shipping's job) and stray
    model numbers ("AirPods 5 €133" is 133, not 5).
    """
    text = str(text or "")
    candidates = []
    pos = 0
    while True:
        match = _PRICE_RE.search(text, pos)
        if not match:
            break
        pos = match.start() + 1  # overlapping: "AirPods 5 €133"
        symbol = (match[1] or match[4] or "").lower().rstrip(".")
        value = _amount_value(match[2] or match[3])
        if value is None:
            continue
        before = text[max(0, match.start() - 20):match.start()]
        after = text[match.end():match.end() + 20]
        if ("+" in before[-3:]
                or re.match(r"\s*(?:shipping|delivery|versand|"
                            r"postage)\b", after, re.I)
                or re.search(r"(?:shipping|delivery|versand|"
                             r"postage)\s*[:+]?\s*$", before, re.I)):
            continue
        candidates.append((value, _CURRENCY.get(symbol, "EUR"),
                           match.start(), match.end()))
    if not candidates:
        return None, None
    # Overlapping scan also yields sub-matches ("4 €" inside
    # "4.4 €"); keep the longest match per end position.
    longest = {}
    for cand in candidates:
        if cand[3] not in longest or cand[2] < longest[cand[3]][2]:
            longest[cand[3]] = cand
    candidates = sorted(longest.values(), key=lambda c: c[2])
    # "4.4 €39.99" / "AirPods 5 €133": the small number glued to
    # the currency symbol is a rating/model, not the price.
    candidates = [c for i, c in enumerate(candidates)
                  if not (i + 1 < len(candidates)
                          and candidates[i + 1][2] - c[3] <= 2
                          and candidates[i + 1][0] > c[0])]
    bigger = [c for c in candidates if c[0] >= 10]
    if bigger:
        candidates = [c for c in candidates
                      if not (c[0] < 10 and c[0] == int(c[0]))] or bigger
    return candidates[0][0], candidates[0][1]


def parse_shipping(text):
    """Delivery cost stated in text: 0.0 free, amount, or None unknown."""
    text = str(text or "")
    if _FREE_SHIPPING_RE.search(text):
        return 0.0
    match = _SHIPPING_RE.search(text)
    if match:
        value = _amount_value(match[2] or match[5])
        if value is not None:
            return value
    return None


def _clean(fragment):
    text = re.sub(r"<[^>]+>", " ", fragment or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _real_url(href):
    """Undo DuckDuckGo's /l/?uddg= redirect wrapper."""
    href = html.unescape(href or "").strip()
    if href.startswith("//"):
        href = "https:" + href
    parts = urllib.parse.urlsplit(href)
    if "duckduckgo.com" in (parts.hostname or ""):
        target = urllib.parse.parse_qs(parts.query).get("uddg", [""])[0]
        if target:
            return target
    return href


def parse_results(markup):
    """Search-result HTML -> [{title, url, snippet}] in page order."""
    results = []
    # html.duckduckgo.com: result__a link + result__snippet
    for block in re.split(r'class="result[\s"]', markup or "")[1:]:
        link = re.search(
            r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
            block, re.S)
        if not link:
            continue
        snippet = re.search(
            r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        results.append({"title": _clean(link[2]),
                        "url": _real_url(link[1]),
                        "snippet": _clean(snippet[1]) if snippet else ""})
    if results:
        return results
    # lite.duckduckgo.com: result-link anchors, snippet in next cell
    anchors = list(re.finditer(
        r'<a[^>]*class=[\'"]result-link[\'"][^>]*href=[\'"]([^\'"]+)[\'"]'
        r'[^>]*>(.*?)</a>', markup or "", re.S))
    snippets = re.findall(
        r'class=[\'"]result-snippet[\'"][^>]*>(.*?)</td>',
        markup or "", re.S)
    for index, anchor in enumerate(anchors):
        results.append({
            "title": _clean(anchor[2]),
            "url": _real_url(anchor[1]),
            "snippet": _clean(snippets[index])
            if index < len(snippets) else ""})
    if results:
        return results
    # Generic results page (Brave/Bing): external link + the text
    # right after it, which carries the snippet and usually price.
    markup = markup or ""
    anchors = list(re.finditer(
        r'<a\b[^>]*href=["\'](https?://[^"\']+)["\'][^>]*>'
        r'(.*?)</a>', markup, re.S | re.I))
    for index, anchor in enumerate(anchors):
        url = _real_url(anchor[1])
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        if not host or any(h in host for h in _INTERNAL_HOSTS):
            continue
        # Snippet = text until the next result link, capped, so a
        # neighbour's price never bleeds into this offer.
        stop = (anchors[index + 1].start()
                if index + 1 < len(anchors) else len(markup))
        context = _clean(
            markup[anchor.end():min(stop, anchor.end() + 900)])
        title = _clean(anchor[2])
        if len(title) < 4:
            title = context[:90]
        results.append({"title": title, "url": url,
                        "snippet": context[:400]})
    return results


def offers_from_results(results):
    """Priced offers ranked by delivered total + unpriced links."""
    offers, unpriced, seen = [], [], set()
    for result in results:
        url = result.get("url") or ""
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        if not url.startswith(("http://", "https://")) or not host:
            continue
        if "duckduckgo.com" in host or url in seen:
            continue
        seen.add(url)
        text = f"{result.get('title', '')} {result.get('snippet', '')}"
        price, currency = parse_price(text)
        shop = host[4:] if host.startswith("www.") else host
        entry = {"name": shop, "title": result.get("title", "")[:140],
                 "url": url}
        if price is None:
            unpriced.append(entry)
            continue
        shipping = parse_shipping(text)
        offers.append({**entry, "price": round(price, 2),
                       "currency": currency,
                       "shipping": (round(shipping, 2)
                                    if shipping is not None else None),
                       "shipping_known": shipping is not None,
                       "total": round(price + (shipping or 0), 2)})
    # Same currency first (EUR, the home market), then delivered
    # total; unknown delivery never beats a known total on a tie.
    offers.sort(key=lambda o: (o["currency"] != "EUR", o["currency"],
                               o["total"], not o["shipping_known"]))
    offers = offers[:MAX_OFFERS]
    if offers:
        worst = max(o["total"] for o in offers
                    if o["currency"] == offers[0]["currency"])
        for offer in offers:
            offer["saves_vs_worst"] = (
                round(worst - offer["total"], 2)
                if offer["currency"] == offers[0]["currency"] else None)
    return offers, unpriced[:MAX_OFFERS]


def _fetch(url, opener=None):
    validate_public_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT,
                      "Accept": "text/html"})
    open_url = opener or urllib.request.build_opener(
        _ValidatingRedirect()).open
    try:
        with open_url(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"the search page answered {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"could not reach the search page ({exc})")
    return raw[:MAX_BYTES].decode("utf-8", "replace")


def search_product(query, opener=None):
    """Text a product, get ranked offers with shop URLs.

    Returns {query, offers, unpriced, note}. Raises ValueError with
    plain words when the search itself cannot run.
    """
    query = re.sub(r"\s+", " ", str(query or "")).strip()
    if len(query) < 2:
        raise ValueError("tell me what you want to buy")
    if len(query) > 160:
        raise ValueError("that search is too long — keep it short")
    # Ask for prices explicitly so snippets carry them.
    asked = query if re.search(r"\b(price|preis|buy|kaufen)\b",
                               query, re.I) else query + " price buy"
    last_error = None
    for template in _SEARCH_PAGES:
        url = template.format(q=urllib.parse.quote_plus(asked))
        try:
            markup = _fetch(url, opener=opener)
        except ValueError as exc:
            last_error = exc
            continue
        offers, unpriced = offers_from_results(parse_results(markup))
        if offers or unpriced:
            note = ("Prices from search snippets — check the price "
                    "and delivery on the shop page before you pay. "
                    "Aanvi never buys for you.")
            if offers and not all(o["shipping_known"] for o in offers):
                note = ("Ranked by price + delivery where delivery "
                        "was stated; “delivery not stated” totals "
                        "are price only. " + note)
            return {"query": query, "offers": offers,
                    "unpriced": unpriced, "note": note}
    if last_error is not None:
        raise last_error
    return {"query": query, "offers": [], "unpriced": [],
            "note": "No shops found for that yet — try simpler words."}
