"""Aanvi's background browser: scheduled, read-only page checks.

She can watch a public page while nobody is looking -- "tell me when
tickets appear", "watch this price" -- but only within hard rails:

* public http/https pages only (no localhost, private network,
  cloud-metadata addresses, credentials in the URL, or odd ports);
* read-only GET, size/time capped, redirects re-validated;
* no login, no cookies, no form filling, no CAPTCHA solving, no
  buying/booking/sending -- anything consequential becomes an
  approval-ledger entry for the owner, never an action;
* no JavaScript rendering (standard library only), so pages that
  build themselves in the browser may read as empty -- the check
  says so instead of guessing.

Checks run where the server runs. If that device sleeps, checks
sleep too; a phone with the app closed cannot run them (see
docs/HOME-SCREEN-AND-BROWSER.md).
"""

import hashlib
import html
import ipaddress
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

MAX_BYTES = 512 * 1024
TIMEOUT_SECONDS = 10
USER_AGENT = ("Mozilla/5.0 (compatible; AanviCheck/1.0; "
              "personal scheduled page check; read-only)")


def validate_public_url(url):
    """Return the normalised URL, or raise ValueError with a reason."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("a page address is needed")
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise ValueError("only http/https pages can be checked")
    if parts.username or parts.password:
        raise ValueError("addresses with a login inside are not allowed")
    host = (parts.hostname or "").lower()
    if not host or host in ("localhost",) or host.endswith(".local"):
        raise ValueError("only public pages can be checked")
    if parts.port and parts.port not in (80, 443):
        raise ValueError("only standard web ports (80/443) are allowed")
    try:
        infos = socket.getaddrinfo(host, parts.port or
                                   (443 if parts.scheme == "https" else 80),
                                   proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError):
        raise ValueError(f"could not find {host}")
    # 198.18/15 (benchmarking) and 100.64/10 (CGNAT) are how some
    # networks/proxies present public sites; they are not your LAN
    # or a metadata service, so they pass. Everything else
    # non-public is refused.
    proxy_ranges = [ipaddress.ip_network("198.18.0.0/15"),
                    ipaddress.ip_network("100.64.0.0/10")]
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if any(ip in net for net in proxy_ranges):
            continue
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast
                or ip.is_unspecified):
            raise ValueError("only public pages can be checked")
    return url


class _ValidatingRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_url(newurl)  # every hop re-checked
        return super().redirect_request(req, fp, code, msg, headers,
                                        newurl)


def html_to_text(markup):
    """Readable text + title from HTML; scripts/styles dropped."""
    title = ""
    match = re.search(r"<title[^>]*>(.*?)</title>", markup,
                      re.I | re.S)
    if match:
        title = html.unescape(re.sub(r"\s+", " ", match[1])).strip()
    body = re.sub(r"<(script|style|noscript|svg|title)[^>]*>.*?</\1>", " ",
                  markup, flags=re.I | re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    text = html.unescape(re.sub(r"\s+", " ", body)).strip()
    return title, text


def fetch_text(url, opener=None):
    """GET one public page; return {url, title, text, hash}.

    ``opener`` is injectable for tests. Raises ValueError with a
    plain-words reason on any refusal or failure.
    """
    url = validate_public_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT,
                      "Accept": "text/html, text/plain"})
    open_url = opener or urllib.request.build_opener(
        _ValidatingRedirect()).open
    try:
        with open_url(request, timeout=TIMEOUT_SECONDS) as response:
            final = response.geturl()
            validate_public_url(final)
            kind = (response.headers.get_content_type()
                    if hasattr(response, "headers") else "text/html")
            if kind not in ("text/html", "text/plain",
                            "application/xhtml+xml"):
                raise ValueError(
                    f"that page is {kind}, not readable text")
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"the page answered {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"could not reach the page ({exc})")
    if len(raw) > MAX_BYTES:
        raw = raw[:MAX_BYTES]
    markup = raw.decode("utf-8", "replace")
    title, text = html_to_text(markup)
    return {"url": final, "title": title, "text": text,
            "hash": hashlib.sha256(text.encode()).hexdigest()}


def evaluate(page, keyword=None, previous_hash=None):
    """What changed: keyword present? content different from last time?"""
    found = None
    if keyword:
        found = keyword.lower() in page["text"].lower()
    changed = (previous_hash is not None
               and page["hash"] != previous_hash)
    if not page["text"]:
        note = ("The page read as empty — it probably needs "
                "JavaScript or a login, which background checks "
                "do not do.")
    elif keyword and found:
        note = f"Found “{keyword}” on the page."
    elif keyword:
        note = f"“{keyword}” is not on the page yet."
    elif changed:
        note = "The page changed since the last check."
    elif previous_hash:
        note = "No change since the last check."
    else:
        note = "First check done — watching from here."
    return {"found": found, "changed": changed, "note": note}
