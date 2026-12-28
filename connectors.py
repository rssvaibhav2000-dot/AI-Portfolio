"""Connect Aanvi to your other apps — with *your* keys, on *your* device.

Plain idea: each app below has a Connect button in the APPS tab.
You sign in with that app (or paste a key the app gives you), and
Aanvi can then read a little of it for you — recent mail, upcoming
events, your files, your designs. Nothing is sent, posted, paid or
deleted through a connector; reads only, until you approve more.

Honest shape of this, because self-hosted + free has edges:

- There is no Aanvi cloud and no shared Aanvi app registration, so
  for sign-in apps (Google, Microsoft, Canva, Zoom, Meta) you create
  a free "app" once in that service's developer page and paste its
  two codes here. The APPS tab walks you through it in plain words
  with direct links. After that one-time step, Connect is one tap
  and a normal sign-in. A hosted product hides this step behind its
  own server and secret; a free local app cannot, and pretending
  otherwise would mean shipping someone else's secret in the code.
- Key apps (GitHub, Notion, DeepL, Gumroad, Tailscale, ChatGPT)
  are one paste: make a key in that app, paste it here, done.
- Your codes and tokens are stored only in a local file next to
  your other Aanvi data (``data/connectors-<profile>.json``,
  owner-only permissions), are never shown back in the page, never
  leave this device except to the app itself, and Disconnect
  deletes them here. Revoke them in the app too for a full cut.
- Free limits are each app's own: Google/Microsoft/GitHub/Notion/
  Canva/Zoom/Meta/Tailscale/Gumroad APIs are free for personal use
  within quotas; DeepL has a free tier; ChatGPT's API is *not*
  free and a ChatGPT Plus plan does not include API credit.
  Instagram/Facebook need a Business/Creator account and Meta app
  review for anyone beyond your own account.

Standard library only. HTTP is injectable for tests.
"""

import base64
import hashlib
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

# ---------------------------------------------------------------- catalog
# kind: "oauth" (sign-in button after one-time app codes),
#       "key"   (paste one key), "oauth_or_key" (either route).
# fields: what the connect form asks for, in plain words.
# try_label / needs_text: the one safe read the APPS tab can run.

def _f(name, label, secret=True, placeholder=""):
    return {"name": name, "label": label, "secret": secret,
            "placeholder": placeholder}


CATALOG = [
    {"id": "gmail", "name": "Gmail", "icon": "✉️", "group": "Google",
     "what": "See your recent mail, and scan it for bills due.",
     "kind": "oauth", "provider": "google",
     "scopes": ["https://www.googleapis.com/auth/gmail.readonly"],
     "console": "https://console.cloud.google.com/apis/credentials",
     "free": "Free for personal use.",
     "limit": "Read-only. Aanvi cannot send or delete mail.",
     "try_label": "Show my recent mail"},
    {"id": "calendar", "name": "Google Calendar", "icon": "📅",
     "group": "Google",
     "what": "Aanvi knows what is coming up in your day.",
     "kind": "oauth", "provider": "google",
     "scopes": ["https://www.googleapis.com/auth/calendar.readonly"],
     "console": "https://console.cloud.google.com/apis/credentials",
     "free": "Free for personal use.",
     "limit": "Read-only. Events are never changed.",
     "try_label": "Show what is coming up"},
    {"id": "drive", "name": "Google Drive", "icon": "🗂️",
     "group": "Google",
     "what": "Find your recent files by asking.",
     "kind": "oauth", "provider": "google",
     "scopes": ["https://www.googleapis.com/auth/drive.metadata.readonly"],
     "console": "https://console.cloud.google.com/apis/credentials",
     "free": "Free for personal use.",
     "limit": "Sees file names only, not file contents.",
     "try_label": "Show my recent files"},
    {"id": "docs", "name": "Google Docs", "icon": "📄", "group": "Google",
     "what": "Bring a document's words into Aanvi's memory.",
     "kind": "oauth", "provider": "google",
     "scopes": ["https://www.googleapis.com/auth/documents.readonly"],
     "console": "https://console.cloud.google.com/apis/credentials",
     "free": "Free for personal use.",
     "limit": "Read-only, one document at a time.",
     "try_label": "Read a document",
     "needs_text": "Paste the document link or its ID"},
    {"id": "outlook", "name": "Outlook", "icon": "📬", "group": "Microsoft",
     "what": "Your Outlook mail and calendar, in your day view.",
     "kind": "oauth", "provider": "microsoft",
     "scopes": ["offline_access", "Mail.Read", "Calendars.Read",
                "User.Read"],
     "console": "https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade",
     "free": "Free for personal use.",
     "limit": "Read-only. Work accounts may need admin approval.",
     "try_label": "Show my recent mail"},
    {"id": "notion", "name": "Notion", "icon": "📓", "group": "Work",
     "what": "Search the pages you shared with Aanvi.",
     "kind": "key", "provider": "notion",
     "fields": [_f("token", "Your Notion key",
                   placeholder="ntn_… or secret_…")],
     "console": "https://www.notion.so/my-integrations",
     "free": "Free.",
     "limit": "Only sees pages you share with the integration.",
     "try_label": "Show my pages"},
    {"id": "github", "name": "GitHub", "icon": "🐙", "group": "Work",
     "what": "Your projects and recent work, at a glance.",
     "kind": "key", "provider": "github",
     "fields": [_f("token", "Your GitHub key",
                   placeholder="github_pat_…")],
     "console": "https://github.com/settings/personal-access-tokens/new",
     "free": "Free.",
     "limit": "Give it read-only access; that is all Aanvi uses.",
     "try_label": "Show my projects"},
    {"id": "canva", "name": "Canva", "icon": "🎨", "group": "Create",
     "what": "See your recent designs.",
     "kind": "oauth", "provider": "canva",
     "scopes": ["design:meta:read", "profile:read"],
     "console": "https://www.canva.com/developers/integrations",
     "free": "Free for your own account.",
     "limit": "Sharing it with other people needs Canva's review.",
     "try_label": "Show my designs"},
    {"id": "zoom", "name": "Zoom", "icon": "🎥", "group": "Work",
     "what": "Your upcoming meetings in your day view.",
     "kind": "oauth", "provider": "zoom",
     "scopes": ["meeting:read:list_meetings", "user:read:user"],
     "console": "https://marketplace.zoom.us/develop/create",
     "free": "Free for your own account.",
     "limit": "Read-only meeting list.",
     "try_label": "Show my meetings"},
    {"id": "instagram", "name": "Instagram", "icon": "📸",
     "group": "Social",
     "what": "Your account and recent posts.",
     "kind": "oauth_or_key", "provider": "meta",
     "scopes": ["instagram_basic", "pages_show_list"],
     "fields": [_f("token", "Your Instagram access key")],
     "console": "https://developers.facebook.com/apps/",
     "free": "Free, with Meta's rules.",
     "limit": "Needs a Business or Creator account linked to a "
              "Facebook Page. Personal accounts cannot connect.",
     "try_label": "Show my account"},
    {"id": "facebook", "name": "Facebook", "icon": "👍", "group": "Social",
     "what": "Your profile and Pages.",
     "kind": "oauth_or_key", "provider": "meta",
     "scopes": ["public_profile", "pages_show_list"],
     "fields": [_f("token", "Your Facebook access key")],
     "console": "https://developers.facebook.com/apps/",
     "free": "Free, with Meta's rules.",
     "limit": "Meta reviews apps before other people can use them; "
              "your own account works straight away.",
     "try_label": "Show my account"},
    {"id": "tailscale", "name": "Tailscale", "icon": "🔗",
     "group": "Devices",
     "what": "See your devices — reach Aanvi from anywhere.",
     "kind": "key", "provider": "tailscale",
     "fields": [_f("token", "Your Tailscale key",
                   placeholder="tskey-api-…"),
                _f("tailnet", "Your network name (usually your email)",
                   secret=False, placeholder="you@example.com")],
     "console": "https://login.tailscale.com/admin/settings/keys",
     "free": "Free personal plan.",
     "limit": "Keys expire (max 90 days) — reconnect when one does.",
     "try_label": "Show my devices"},
    {"id": "deepl", "name": "DeepL", "icon": "🌍", "group": "Create",
     "what": "Translate properly, beyond the built-in words.",
     "kind": "key", "provider": "deepl",
     "fields": [_f("token", "Your DeepL key",
                   placeholder="…:fx for the free plan")],
     "console": "https://www.deepl.com/your-account/keys",
     "free": "Free plan included.",
     "limit": "Free plan has a monthly character limit.",
     "try_label": "Translate something",
     "needs_text": "Words to translate (into German)"},
    {"id": "gumroad", "name": "Gumroad", "icon": "🛒", "group": "Money",
     "what": "Your products and sales, without opening Gumroad.",
     "kind": "key", "provider": "gumroad",
     "fields": [_f("token", "Your Gumroad key")],
     "console": "https://app.gumroad.com/settings/advanced",
     "free": "Free.",
     "limit": "Read-only here. Nothing is changed or refunded.",
     "try_label": "Show my products"},
    {"id": "chatgpt", "name": "ChatGPT", "icon": "💬", "group": "AI",
     "what": "Ask OpenAI's models when you want a second brain.",
     "kind": "key", "provider": "openai",
     "fields": [_f("token", "Your OpenAI key", placeholder="sk-…")],
     "console": "https://platform.openai.com/api-keys",
     "free": "Not free — pay per use.",
     "limit": "ChatGPT Plus does not include this; it is billed "
              "separately by OpenAI. The free local helper in "
              "PROFILE needs no key at all.",
     "try_label": "Check my key"},
    {"id": "custom", "name": "Any other app", "icon": "🧩",
     "group": "More",
     "what": "Connect almost any app that offers a key.",
     "kind": "key", "provider": "custom",
     "fields": [_f("base_url", "The app's web address for data",
                   secret=False, placeholder="https://api.example.com"),
                _f("token", "Your key for that app")],
     "console": "",
     "free": "Depends on that app.",
     "limit": "Aanvi only ever reads (GET) from it.",
     "try_label": "Test it",
     "needs_text": "Path to read, e.g. /me"},
]

BY_ID = {c["id"]: c for c in CATALOG}

OAUTH_PROVIDERS = {
    "google": {
        "auth": "https://accounts.google.com/o/oauth2/v2/auth",
        "token": "https://oauth2.googleapis.com/token",
        "extra": {"access_type": "offline", "prompt": "consent"},
        "pkce": False, "secret_required": True,
        "steps": [
            "Tap the button below — Google's page opens. Create a "
            "project if it asks (any name).",
            "Create credentials → OAuth client ID → Web application. "
            "Under “Authorised redirect URIs” paste the address "
            "Aanvi shows you, then Create.",
            "Copy the two codes Google shows into the boxes here. "
            "You do this once; after that, Connect is one tap.",
        ]},
    "microsoft": {
        "auth": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        "token": "https://login.microsoftonline.com/common/oauth2/v2.0/token",
        "extra": {}, "pkce": True, "secret_required": False,
        "steps": [
            "Tap the button below — Microsoft's page opens. "
            "New registration, any name.",
            "Under Redirect URI choose Web and paste the address "
            "Aanvi shows you. Register.",
            "Copy the Application (client) ID into the box here. "
            "No second code needed.",
        ]},
    "canva": {
        "auth": "https://www.canva.com/api/oauth/authorize",
        "token": "https://api.canva.com/rest/v1/oauth/token",
        "extra": {}, "pkce": True, "secret_required": True,
        "steps": [
            "Tap the button below — Canva's developer page opens. "
            "Create an integration (any name).",
            "Add the redirect address Aanvi shows you, and tick "
            "the read scopes for designs and profile.",
            "Copy the Client ID and Client secret into the boxes "
            "here. Once only.",
        ]},
    "zoom": {
        "auth": "https://zoom.us/oauth/authorize",
        "token": "https://zoom.us/oauth/token",
        "extra": {}, "pkce": False, "secret_required": True,
        "steps": [
            "Tap the button below — Zoom's page opens. Build app → "
            "General app.",
            "Paste the redirect address Aanvi shows you, add the "
            "meeting read scope.",
            "Copy the Client ID and Client Secret into the boxes "
            "here. Once only.",
        ]},
    "meta": {
        "auth": "https://www.facebook.com/v21.0/dialog/oauth",
        "token": "https://graph.facebook.com/v21.0/oauth/access_token",
        "extra": {}, "pkce": False, "secret_required": True,
        "steps": [
            "Tap the button below — Meta's page opens. Create app "
            "→ Other → Business.",
            "Add Facebook Login, paste the redirect address Aanvi "
            "shows you under Valid OAuth Redirect URIs.",
            "Copy the App ID and App secret into the boxes here. "
            "Once only — or paste an access key instead.",
        ]},
}

KEY_STEPS = {
    "notion": ["Tap below — Notion opens. New integration, any name, "
               "pick your workspace.",
               "Copy the Internal Integration Secret into the box.",
               "In Notion, open each page you want Aanvi to see → "
               "••• → Connections → add your integration."],
    "github": ["Tap below — GitHub opens. Name it Aanvi, set "
               "Repository access to read-only.",
               "Generate the key and copy it into the box. "
               "GitHub shows it only once."],
    "tailscale": ["Tap below — Tailscale opens. Generate API key.",
                  "Copy it into the box, with your network name "
                  "(usually the email you signed up with)."],
    "deepl": ["Tap below — DeepL opens. Create a free account if "
              "needed, then copy your key into the box."],
    "gumroad": ["Tap below — Gumroad opens at Settings → Advanced. "
                "Create an access token and copy it into the box."],
    "openai": ["Tap below — OpenAI opens. Create a secret key and "
               "copy it into the box. Remember: this is billed "
               "separately from ChatGPT Plus."],
    "custom": ["In that app's settings, find its API key page.",
               "Paste the app's data address and your key. "
               "Aanvi will only ever read from it."],
}

# ------------------------------------------------------------------ store

class ConnectorStore:
    """Per-profile local file; owner-only; secrets never leave it."""

    def __init__(self, path=None):
        self.path = path
        self._lock = threading.RLock()
        self._data = {"apps": {}, "connections": {}}
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    loaded = json.load(fh)
                if isinstance(loaded, dict):
                    self._data.update(loaded)
            except (OSError, ValueError):
                pass  # a broken file means "nothing connected"

    def _save(self):
        if not self.path:
            return
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(self._data, fh)
        os.replace(tmp, self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def set_app(self, provider, client_id, client_secret=""):
        with self._lock:
            self._data["apps"][provider] = {
                "client_id": client_id, "client_secret": client_secret}
            self._save()

    def get_app(self, provider):
        return dict(self._data["apps"].get(provider) or {})

    def set_connection(self, service, record):
        with self._lock:
            self._data["connections"][service] = record
            self._save()

    def get_connection(self, service):
        return dict(self._data["connections"].get(service) or {})

    def delete_connection(self, service):
        with self._lock:
            existed = self._data["connections"].pop(service, None)
            self._save()
            return bool(existed)


# ------------------------------------------------------------------- http

def _default_http(method, url, headers=None, body=None, form=None):
    data, hdrs = None, dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method,
                                     headers=hdrs)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8", "replace")
            return response.status, _maybe_json(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        return exc.code, _maybe_json(raw)
    except (urllib.error.URLError, OSError) as exc:
        raise RuntimeError(
            "could not reach that app (%s) — check your connection"
            % type(exc).__name__) from exc


def _maybe_json(raw):
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {"raw": raw[:500]}


def _bearer(token):
    return {"Authorization": "Bearer " + token}


def _gmail_body_text(payload, depth=0):
    """Plain-text body out of a Gmail payload tree (bounded)."""
    if not isinstance(payload, dict) or depth > 6:
        return ""
    mime = payload.get("mimeType", "")
    data = (payload.get("body") or {}).get("data") or ""
    if data and mime in ("text/plain", ""):
        try:
            raw = base64.urlsafe_b64decode(
                data + "=" * (-len(data) % 4))
            return raw.decode("utf-8", "replace")[:8000]
        except (ValueError, TypeError):
            return ""
    parts = [_gmail_body_text(part, depth + 1)
             for part in payload.get("parts") or []]
    return "\n".join(x for x in parts if x)[:8000]


class ConnectorManager:
    """Connect / test / read for every app in the catalog."""

    def __init__(self, store, http=None):
        self.store = store
        self.http = http or _default_http
        self._pending = {}  # oauth state -> {service, verifier}

    # ------------------------------------------------------------ status
    def status(self):
        out = []
        for entry in CATALOG:
            conn = self.store.get_connection(entry["id"])
            app = self.store.get_app(entry["provider"])
            item = {k: entry[k] for k in
                    ("id", "name", "icon", "group", "what", "kind",
                     "console", "free", "limit", "try_label")
                    if k in entry}
            item["needs_text"] = entry.get("needs_text", "")
            item["fields"] = entry.get("fields", [])
            item["connected"] = bool(conn)
            item["account"] = conn.get("account", "")
            item["app_ready"] = bool(app.get("client_id"))
            if entry["kind"] != "key":
                prov = OAUTH_PROVIDERS[entry["provider"]]
                item["steps"] = prov["steps"]
                item["secret_required"] = prov["secret_required"]
            else:
                item["steps"] = KEY_STEPS.get(entry["provider"], [])
            out.append(item)
        return {"apps": out}

    # -------------------------------------------------------- key connect
    def connect_key(self, service, fields):
        entry = self._entry(service)
        if entry["kind"] == "oauth":
            raise ValueError("%s connects by signing in" % entry["name"])
        fields = {k: str(v).strip() for k, v in (fields or {}).items()
                  if isinstance(v, str) and v.strip()}
        for field in entry.get("fields", []):
            if field["name"] not in fields:
                raise ValueError("please fill in: " + field["label"])
        if entry["id"] == "custom":
            parsed = urllib.parse.urlparse(fields["base_url"])
            if parsed.scheme != "https" or not parsed.hostname:
                raise ValueError(
                    "the app's address must start with https://")
        record = {"kind": "key", "fields": fields,
                  "connected_at": int(time.time())}
        account = self._probe(entry, record)  # raises if the key fails
        record["account"] = account
        self.store.set_connection(service, record)
        return {"connected": True, "account": account,
                "name": entry["name"]}

    def disconnect(self, service):
        self._entry(service)
        return {"disconnected": self.store.delete_connection(service)}

    # -------------------------------------------------------------- oauth
    def save_app(self, service, client_id, client_secret=""):
        entry = self._entry(service)
        if entry["kind"] == "key":
            raise ValueError("%s connects with a key" % entry["name"])
        client_id = str(client_id or "").strip()
        client_secret = str(client_secret or "").strip()
        if not client_id:
            raise ValueError("paste the first code the app gave you")
        prov = OAUTH_PROVIDERS[entry["provider"]]
        if prov["secret_required"] and not client_secret:
            raise ValueError("paste the second code too")
        self.store.set_app(entry["provider"], client_id, client_secret)
        return {"app_ready": True}

    def oauth_start_url(self, service, redirect_uri):
        entry = self._entry(service)
        prov = OAUTH_PROVIDERS[entry["provider"]]
        app = self.store.get_app(entry["provider"])
        if not app.get("client_id"):
            raise ValueError("add the app's codes first (step 3)")
        state = secrets.token_urlsafe(24)
        verifier = ""
        params = {
            "client_id": app["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(entry["scopes"]),
            "state": state,
        }
        params.update(prov["extra"])
        if prov["pkce"]:
            verifier = secrets.token_urlsafe(48)
            digest = hashlib.sha256(verifier.encode()).digest()
            params["code_challenge"] = base64.urlsafe_b64encode(
                digest).rstrip(b"=").decode()
            params["code_challenge_method"] = "S256"
        self._pending[state] = {"service": service,
                                "verifier": verifier,
                                "redirect_uri": redirect_uri,
                                "at": time.time()}
        return prov["auth"] + "?" + urllib.parse.urlencode(params)

    def oauth_callback(self, code, state):
        pending = self._pending.pop(state, None)
        if not pending or time.time() - pending["at"] > 900:
            raise ValueError("that sign-in link expired — tap "
                             "Connect again")
        entry = BY_ID[pending["service"]]
        prov = OAUTH_PROVIDERS[entry["provider"]]
        app = self.store.get_app(entry["provider"])
        form = {"grant_type": "authorization_code", "code": code,
                "redirect_uri": pending["redirect_uri"],
                "client_id": app.get("client_id", "")}
        headers = {}
        if entry["provider"] in ("zoom", "canva"):
            basic = base64.b64encode(
                ("%s:%s" % (app.get("client_id", ""),
                            app.get("client_secret", ""))).encode()
            ).decode()
            headers["Authorization"] = "Basic " + basic
        elif app.get("client_secret"):
            form["client_secret"] = app["client_secret"]
        if pending["verifier"]:
            form["code_verifier"] = pending["verifier"]
        status, data = self.http("POST", prov["token"],
                                 headers=headers, form=form)
        if status != 200 or not data.get("access_token"):
            raise ValueError(
                "sign-in did not finish (%s). Check the codes and "
                "the redirect address match exactly."
                % (data.get("error_description") or data.get("error")
                   or status))
        record = {"kind": "oauth",
                  "access_token": data["access_token"],
                  "refresh_token": data.get("refresh_token", ""),
                  "expires_at": int(time.time())
                  + int(data.get("expires_in") or 3600),
                  "connected_at": int(time.time())}
        record["account"] = self._probe(entry, record)
        self.store.set_connection(entry["id"], record)
        return {"connected": True, "service": entry["id"],
                "account": record["account"]}

    def _refresh(self, entry, record):
        if record.get("kind") != "oauth" or \
                record.get("expires_at", 0) > time.time() + 60:
            return record
        if not record.get("refresh_token"):
            raise ValueError("sign-in expired — tap Connect again")
        prov = OAUTH_PROVIDERS[entry["provider"]]
        app = self.store.get_app(entry["provider"])
        form = {"grant_type": "refresh_token",
                "refresh_token": record["refresh_token"],
                "client_id": app.get("client_id", "")}
        headers = {}
        if entry["provider"] in ("zoom", "canva"):
            basic = base64.b64encode(
                ("%s:%s" % (app.get("client_id", ""),
                            app.get("client_secret", ""))).encode()
            ).decode()
            headers["Authorization"] = "Basic " + basic
        elif app.get("client_secret"):
            form["client_secret"] = app["client_secret"]
        status, data = self.http("POST", prov["token"],
                                 headers=headers, form=form)
        if status != 200 or not data.get("access_token"):
            raise ValueError("sign-in expired — tap Connect again")
        record = dict(record)
        record["access_token"] = data["access_token"]
        record["refresh_token"] = data.get(
            "refresh_token", record["refresh_token"])
        record["expires_at"] = int(time.time()) + int(
            data.get("expires_in") or 3600)
        self.store.set_connection(entry["id"], record)
        return record

    # --------------------------------------------------------------- read
    def try_read(self, service, text=""):
        entry = self._entry(service)
        record = self.store.get_connection(service)
        if not record:
            raise ValueError("connect %s first" % entry["name"])
        record = self._refresh(entry, record)
        lines = self._read(entry, record, str(text or "").strip())
        return {"name": entry["name"], "lines": lines,
                "account": record.get("account", "")}

    def gmail_bills(self, limit=10):
        """Read-only Gmail scan for bills -> due-payment candidates.

        Searches recent mail for invoice/bill wording, reads those
        messages, and parses who/how much/when. Nothing is sent,
        labelled or deleted, and no bank is touched: candidates land
        on the due-payments dashboard for the user to approve, which
        only prepares a bank handoff (see aanvi/payments.py).
        """
        from aanvi import payments as payments_mod
        entry = self._entry("gmail")
        record = self.store.get_connection("gmail")
        if not record:
            raise ValueError(
                "Connect Gmail in APPS first — then I can scan it "
                "for bills. Or paste a bill on TODAY, or just tell "
                "me: I owe City Power €84.20 due tomorrow.")
        record = self._refresh(entry, record)
        auth = _bearer(self._token(record))
        query = ("newer_than:90d (invoice OR bill OR \"payment due\" "
                 "OR \"amount due\" OR Rechnung OR Zahlung OR "
                 "\"balance due\")")
        data = self._get(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages"
            "?maxResults=%d&q=%s" % (
                max(1, min(int(limit), 25)),
                urllib.parse.quote(query)), auth)
        candidates, scanned = [], 0
        for msg in data.get("messages", []):
            detail = self._get(
                "https://gmail.googleapis.com/gmail/v1/users/me/"
                "messages/%s?format=full" % msg["id"], auth)
            scanned += 1
            payload = detail.get("payload") or {}
            heads = {h.get("name", "").lower(): h.get("value", "")
                     for h in payload.get("headers", [])}
            body = _gmail_body_text(payload) or detail.get(
                "snippet", "")
            text = (heads.get("subject", "") + "\n" + body)[:8000]
            if not payments_mod.looks_like_bill(text):
                continue
            fields = payments_mod.parse_payment_text(
                body, source="gmail", sender=heads.get("from", ""),
                subject=heads.get("subject", ""),
                message_id=msg["id"])
            if fields:
                candidates.append(fields)
        return {"candidates": candidates, "scanned": scanned,
                "account": record.get("account", "")}

    def _entry(self, service):
        entry = BY_ID.get(service)
        if not entry:
            raise ValueError("unknown app %r" % (service,))
        return entry

    def _token(self, record):
        if record.get("kind") == "oauth":
            return record["access_token"]
        return record["fields"]["token"]

    def _get(self, url, headers):
        status, data = self.http("GET", url, headers=headers)
        if status in (401, 403):
            raise ValueError("that key was refused — it may have "
                             "expired or lack permission. "
                             "Reconnect with a fresh one.")
        if status != 200:
            raise ValueError("the app answered %s — try again in a "
                             "moment" % status)
        return data

    def _probe(self, entry, record):
        """One cheap read that proves the connection; returns label."""
        try:
            lines = self._read(entry, record, "", probe=True)
        except ValueError:
            raise
        return lines[0] if lines else "connected"

    def _read(self, entry, record, text, probe=False):
        sid, token = entry["id"], self._token(record)
        auth = _bearer(token)
        if sid == "gmail":
            data = self._get(
                "https://gmail.googleapis.com/gmail/v1/users/me/profile",
                auth)
            if probe:
                return [data.get("emailAddress", "Gmail")]
            data = self._get(
                "https://gmail.googleapis.com/gmail/v1/users/me/"
                "messages?maxResults=5", auth)
            lines = []
            for msg in data.get("messages", []):
                detail = self._get(
                    "https://gmail.googleapis.com/gmail/v1/users/me/"
                    "messages/%s?format=metadata&metadataHeaders=Subject"
                    "&metadataHeaders=From" % msg["id"], auth)
                heads = {h["name"]: h["value"] for h in
                         detail.get("payload", {}).get("headers", [])}
                lines.append("%s — %s" % (heads.get("Subject",
                                                     "(no subject)"),
                                          heads.get("From", "")))
            return lines or ["No mail found."]
        if sid == "calendar":
            now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            data = self._get(
                "https://www.googleapis.com/calendar/v3/calendars/"
                "primary/events?singleEvents=true&orderBy=startTime"
                "&maxResults=5&timeMin=" + urllib.parse.quote(now), auth)
            lines = ["%s · %s" % (
                (e.get("start") or {}).get("dateTime")
                or (e.get("start") or {}).get("date", ""),
                e.get("summary", "(no title)"))
                for e in data.get("items", [])]
            return lines or ["Nothing coming up."]
        if sid == "drive":
            data = self._get(
                "https://www.googleapis.com/drive/v3/files?pageSize=5"
                "&orderBy=modifiedTime desc&fields=files(name,modifiedTime)",
                auth)
            lines = [f["name"] for f in data.get("files", [])]
            return lines or ["No files found."]
        if sid == "docs":
            if probe:
                return ["Google Docs"]
            doc_id = text.rstrip("/").split("/")[-1].split("?")[0]
            if not doc_id:
                raise ValueError("paste the document link first")
            data = self._get(
                "https://docs.googleapis.com/v1/documents/" + doc_id,
                auth)
            words = []
            for block in (data.get("body") or {}).get("content", []):
                for el in (block.get("paragraph") or {}).get(
                        "elements", []):
                    words.append((el.get("textRun") or {}).get(
                        "content", ""))
            body = "".join(words).strip()
            return [data.get("title", "Document"),
                    body[:600] or "(empty document)"]
        if sid == "outlook":
            if probe:
                data = self._get(
                    "https://graph.microsoft.com/v1.0/me", auth)
                return [data.get("mail") or data.get("userPrincipalName")
                        or "Outlook"]
            data = self._get(
                "https://graph.microsoft.com/v1.0/me/messages"
                "?$top=5&$select=subject,from", auth)
            lines = ["%s — %s" % (
                m.get("subject", "(no subject)"),
                ((m.get("from") or {}).get("emailAddress") or {})
                .get("address", "")) for m in data.get("value", [])]
            return lines or ["No mail found."]
        if sid == "notion":
            headers = dict(auth, **{"Notion-Version": "2022-06-28"})
            if probe:
                data = self._get("https://api.notion.com/v1/users/me",
                                 headers)
                return [data.get("name") or "Notion"]
            status, data = self.http(
                "POST", "https://api.notion.com/v1/search",
                headers=headers, body={"page_size": 5})
            if status != 200:
                raise ValueError("Notion answered %s" % status)
            lines = []
            for page in data.get("results", []):
                title = ""
                for prop in (page.get("properties") or {}).values():
                    if prop.get("type") == "title":
                        title = "".join(
                            t.get("plain_text", "")
                            for t in prop.get("title", []))
                lines.append(title or page.get("object", "page"))
            return lines or ["No shared pages yet — share a page "
                             "with the integration in Notion."]
        if sid == "github":
            headers = dict(auth, Accept="application/vnd.github+json")
            if probe:
                data = self._get("https://api.github.com/user", headers)
                return [data.get("login", "GitHub")]
            data = self._get(
                "https://api.github.com/user/repos?sort=updated"
                "&per_page=5", headers)
            lines = ["%s%s" % (r["full_name"],
                               " (private)" if r.get("private") else "")
                     for r in data]
            return lines or ["No projects found."]
        if sid == "canva":
            if probe:
                data = self._get(
                    "https://api.canva.com/rest/v1/users/me/profile",
                    auth)
                return [(data.get("profile") or {}).get("display_name")
                        or "Canva"]
            data = self._get(
                "https://api.canva.com/rest/v1/designs?limit=5", auth)
            lines = [d.get("title") or "Untitled design"
                     for d in data.get("items", [])]
            return lines or ["No designs found."]
        if sid == "zoom":
            if probe:
                data = self._get("https://api.zoom.us/v2/users/me",
                                 auth)
                return [data.get("email", "Zoom")]
            data = self._get(
                "https://api.zoom.us/v2/users/me/meetings"
                "?type=scheduled&page_size=5", auth)
            lines = ["%s · %s" % (m.get("start_time", ""),
                                  m.get("topic", "Meeting"))
                     for m in data.get("meetings", [])]
            return lines or ["No scheduled meetings."]
        if sid in ("instagram", "facebook"):
            data = self._get(
                "https://graph.facebook.com/v21.0/me"
                "?fields=id,name,username", auth)
            return [data.get("username") or data.get("name")
                    or entry["name"]]
        if sid == "tailscale":
            tailnet = urllib.parse.quote(
                record["fields"]["tailnet"], safe="")
            data = self._get(
                "https://api.tailscale.com/api/v2/tailnet/%s/devices"
                % tailnet, auth)
            lines = [(d.get("name") or d.get("hostname", "device"))
                     for d in data.get("devices", [])]
            return lines or ["No devices found."]
        if sid == "deepl":
            host = ("api-free.deepl.com" if token.endswith(":fx")
                    else "api.deepl.com")
            headers = {"Authorization": "DeepL-Auth-Key " + token}
            if probe or not text:
                data = self._get("https://%s/v2/usage" % host, headers)
                return ["%s of %s characters used this month"
                        % (data.get("character_count", 0),
                           data.get("character_limit", 0))]
            status, data = self.http(
                "POST", "https://%s/v2/translate" % host,
                headers=headers,
                form={"text": text, "target_lang": "DE"})
            if status != 200:
                raise ValueError("DeepL answered %s" % status)
            return [t["text"] for t in data.get("translations", [])]
        if sid == "gumroad":
            if probe:
                data = self._get(
                    "https://api.gumroad.com/v2/user", auth)
                return [(data.get("user") or {}).get("name")
                        or "Gumroad"]
            data = self._get(
                "https://api.gumroad.com/v2/products", auth)
            lines = ["%s · %s sales" % (p.get("name", "product"),
                                        p.get("sales_count", 0))
                     for p in data.get("products", [])]
            return lines or ["No products yet."]
        if sid == "chatgpt":
            data = self._get("https://api.openai.com/v1/models", auth)
            count = len(data.get("data", []))
            return ["Key works — %d models available" % count]
        if sid == "custom":
            base = record["fields"]["base_url"].rstrip("/")
            path = text if text.startswith("/") else "/"
            if probe:
                path = "/"
            data = self._get(base + path, auth)
            return [json.dumps(data)[:400]]
        raise ValueError("unknown app %r" % (sid,))
