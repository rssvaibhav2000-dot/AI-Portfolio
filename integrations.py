"""Optional integrations: local LLM, local profiles, file sync.

Everything here is free and local-first:
- Local LLM: talks only to a model server on this machine (Ollama or an
  OpenAI-compatible local server such as LM Studio / llama.cpp). No API
  key, no cloud, no cost. If none is running, callers get an honest
  ``available: False`` and fall back to the rule-based router.
- Profiles: username + password stored locally (PBKDF2-HMAC-SHA256,
  salted), session tokens stored hashed. This is a local login for
  separating data on one machine, not a cloud account system.
- Sync: export/import one JSON bundle (memories, tasks, lists, ledger,
  NEAR) so the same profile can move between devices by file. There is
  no cloud sync server; the file is the sync.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

# ---------------------------------------------------------------- LLM

_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _require_local_url(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or \
            (parsed.hostname or "") not in _LOCAL_HOSTS:
        raise ValueError(
            "LLM URL must be a local server, e.g. http://127.0.0.1:11434")
    return url.rstrip("/")


class LocalLLM:
    """Optional local model via Ollama or OpenAI-compatible local API.

    Configure with environment variables (all optional):
        AANVI_LLM_URL    default http://127.0.0.1:11434 (Ollama)
        AANVI_LLM_MODEL  default llama3.2 (any model you pulled locally)
        AANVI_LLM_KIND   "ollama" (default) or "openai" (LM Studio etc.)
    """

    def __init__(self, url=None, model=None, kind=None, timeout=30):
        self.url = _require_local_url(
            url or os.environ.get("AANVI_LLM_URL", "http://127.0.0.1:11434"))
        self.model = model or os.environ.get("AANVI_LLM_MODEL", "llama3.2")
        self.kind = (kind or os.environ.get("AANVI_LLM_KIND", "ollama")).lower()
        if self.kind not in ("ollama", "openai"):
            raise ValueError("AANVI_LLM_KIND must be 'ollama' or 'openai'")
        self.timeout = timeout

    def _request(self, path, payload=None, timeout=None):
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            self.url + path, data=data, method="POST" if data else "GET",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(
                request, timeout=timeout or self.timeout) as response:
            return json.loads(response.read().decode())

    def status(self):
        """Probe the local server; never raises."""
        path = "/api/tags" if self.kind == "ollama" else "/v1/models"
        try:
            data = self._request(path, timeout=2)
        except Exception as exc:  # not running is a normal state
            return {"available": False, "kind": self.kind, "url": self.url,
                    "model": self.model,
                    "hint": "Start Ollama (ollama serve) and pull a model "
                            "(ollama pull %s), or set AANVI_LLM_URL."
                            % self.model,
                    "error": type(exc).__name__}
        if self.kind == "ollama":
            models = [m.get("name") for m in data.get("models", [])]
        else:
            models = [m.get("id") for m in data.get("data", [])]
        return {"available": True, "kind": self.kind, "url": self.url,
                "model": self.model, "models": models,
                "model_ready": any(
                    m and m.split(":")[0] == self.model.split(":")[0]
                    for m in models)}

    def chat(self, prompt, context="", system=None):
        """Ask the local model; raises RuntimeError if it is not running.

        ``system`` carries the personal persona prompt (name, tone,
        learned preferences, memories) so answers sound like *their*
        Aanvi, not a generic assistant.
        """
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        explicit_system = system
        system = system or (
            "You are Aanvi, a warm personal assistant. Answer using "
            "the user's memories when relevant, like a person who "
            "knows them. Never claim you sent, paid, booked or "
            "deleted anything.")
        user = prompt if explicit_system else (
            f"Memories:\n{context}\n\nQuestion: {prompt}"
            if context else prompt)
        try:
            if self.kind == "ollama":
                data = self._request("/api/chat", {
                    "model": self.model, "stream": False,
                    "messages": [{"role": "system", "content": system},
                                 {"role": "user", "content": user}]})
                reply = data["message"]["content"]
            else:
                data = self._request("/v1/chat/completions", {
                    "model": self.model,
                    "messages": [{"role": "system", "content": system},
                                 {"role": "user", "content": user}]})
                reply = data["choices"][0]["message"]["content"]
        except (urllib.error.URLError, OSError, KeyError, IndexError,
                TypeError, ValueError) as exc:
            raise RuntimeError(
                "local LLM not reachable at %s (%s); rule-based router "
                "still works" % (self.url, type(exc).__name__)) from exc
        return {"reply": reply.strip(), "model": self.model,
                "source": "local-llm"}


# ------------------------------------------------------------- profiles

_USERNAME = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
_PBKDF2_ROUNDS = 200_000
_SESSION_TTL = 90 * 24 * 3600  # stay signed in; renewed while used


def _hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt, _PBKDF2_ROUNDS)
    return salt.hex(), digest.hex()


def normalize_username(username):
    """Usernames are not case sensitive: Vaibhav and vaibhav are one profile."""
    return username.strip().lower() if isinstance(username, str) else username


class ProfileStore:
    """Local profiles with hashed passwords and hashed session tokens."""

    def __init__(self, path=":memory:"):
        self._lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self._lock:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS profiles(
                    username TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL DEFAULT '',
                    language TEXT NOT NULL DEFAULT 'en',
                    salt TEXT NOT NULL, digest TEXT NOT NULL,
                    created TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS sessions(
                    token_hash TEXT PRIMARY KEY,
                    username TEXT NOT NULL, expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS near_invites(
                    code_hash TEXT PRIMARY KEY,
                    owner TEXT NOT NULL, partner_name TEXT NOT NULL,
                    expires REAL NOT NULL, accepted_by TEXT);
                CREATE TABLE IF NOT EXISTS near_members(
                    member TEXT PRIMARY KEY, owner TEXT NOT NULL,
                    partner_name TEXT NOT NULL);
            """)
            self.db.commit()

    def close(self):
        with self._lock:
            self.db.close()

    @staticmethod
    def _public(row):
        return {"username": row["username"],
                "display_name": row["display_name"],
                "language": row["language"]}

    def register(self, username, password, display_name="", language="en"):
        username = normalize_username(username)
        if not isinstance(username, str) or not _USERNAME.match(username):
            raise ValueError("username: 3-32 letters, digits, _ . -")
        if not isinstance(password, str) or len(password) < 8:
            raise ValueError("password must be at least 8 characters")
        salt, digest = _hash_password(password)
        with self._lock:
            existing = self.db.execute(
                "SELECT username FROM profiles "
                "WHERE lower(username) = ?", (username,)).fetchone()
            if existing is not None:
                raise ValueError("username already taken")
            try:
                self.db.execute(
                    "INSERT INTO profiles(username, display_name, language,"
                    " salt, digest) VALUES(?,?,?,?,?)",
                    (username, str(display_name)[:80], str(language)[:16],
                     salt, digest))
                self.db.commit()
            except sqlite3.IntegrityError:
                raise ValueError("username already taken") from None
        return self.login(username, password)

    def login(self, username, password):
        if not isinstance(username, str) or not isinstance(password, str):
            raise ValueError("username and password are required")
        username = normalize_username(username)
        with self._lock:
            # lower() also finds profiles created before usernames were
            # normalised, e.g. registered as Vaibhav, logging in vaibhav.
            row = self.db.execute(
                "SELECT * FROM profiles WHERE lower(username) = ?",
                (username,)).fetchone()
            if row is None:
                _hash_password(password)  # keep timing roughly uniform
                raise ValueError(
                    "profile not found: check the username, or create "
                    "a profile. If this host was redeployed without "
                    "automatic backup, the old profile may be gone")
            _, digest = _hash_password(
                password, bytes.fromhex(row["salt"]))
            if not hmac.compare_digest(digest, row["digest"]):
                raise ValueError(
                    "wrong password for that profile: check caps lock "
                    "and try again")
            token = secrets.token_urlsafe(32)
            expires = time.time() + _SESSION_TTL
            self.db.execute(
                "INSERT INTO sessions VALUES(?,?,?)",
                (hashlib.sha256(token.encode()).hexdigest(),
                 row["username"], expires))
            self.db.commit()
            return {"token": token, "profile": self._public(row),
                    "session_days": _SESSION_TTL // 86400,
                    "session_expires": expires}

    def profile_for_token(self, token):
        if not token or not isinstance(token, str):
            return None
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with self._lock:
            row = self.db.execute(
                "SELECT p.*, s.expires AS session_expires "
                "FROM sessions s JOIN profiles p"
                " ON p.username = s.username"
                " WHERE s.token_hash = ? AND s.expires > ?",
                (token_hash, time.time())).fetchone()
            if row is None:
                return None
            # Sliding stay-signed-in: active use renews the 90 days, so
            # a redeploy or a quiet month does not force a fresh login
            # while the profile itself still exists.
            if row["session_expires"] - time.time() < _SESSION_TTL / 2:
                self.db.execute(
                    "UPDATE sessions SET expires = ? WHERE token_hash = ?",
                    (time.time() + _SESSION_TTL, token_hash))
                self.db.commit()
            return self._public(row)

    def logout(self, token):
        if token:
            with self._lock:
                self.db.execute(
                    "DELETE FROM sessions WHERE token_hash = ?",
                    (hashlib.sha256(token.encode()).hexdigest(),))
                self.db.commit()
        return {"logged_out": True}

    def update_profile(self, username, display_name=None, language=None):
        username = normalize_username(username)
        with self._lock:
            row = self.db.execute(
                "SELECT * FROM profiles WHERE lower(username) = ?",
                (username,)).fetchone()
            if row is None:
                raise ValueError("unknown profile")
            self.db.execute(
                "UPDATE profiles SET display_name = ?, language = ?"
                " WHERE username = ?",
                (row["display_name"] if display_name is None
                 else str(display_name)[:80],
                 row["language"] if language is None
                 else str(language)[:16], row["username"]))
            self.db.commit()
            row = self.db.execute(
                "SELECT * FROM profiles WHERE lower(username) = ?",
                (username,)).fetchone()
            return self._public(row)

    # -- NEAR partner invites -------------------------------------
    # One Aanvi address, two profiles, one shared NEAR space (the
    # inviter's). Codes are single-use, expire in 7 days, and only
    # their hash is stored; joining is the partner's explicit tap.
    def create_near_invite(self, owner, partner_name):
        partner_name = str(partner_name or "").strip()[:80]
        if not partner_name:
            raise ValueError("who is this invite for? add their name")
        if self.near_owner_for(owner):
            raise ValueError(
                "you already joined someone's NEAR; they create invites")
        code = secrets.token_urlsafe(24)
        expires = time.time() + 7 * 24 * 3600
        with self._lock:
            self.db.execute(
                "INSERT INTO near_invites VALUES(?,?,?,?,NULL)",
                (hashlib.sha256(code.encode()).hexdigest(), owner,
                 partner_name, expires))
            self.db.commit()
        return {"code": code, "partner_name": partner_name,
                "expires_at": expires}

    def accept_near_invite(self, code, member):
        if not isinstance(code, str) or not code.strip():
            raise ValueError("invite link is missing its code")
        code_hash = hashlib.sha256(code.strip().encode()).hexdigest()
        with self._lock:
            row = self.db.execute(
                "SELECT * FROM near_invites WHERE code_hash = ?",
                (code_hash,)).fetchone()
            if row is None or row["accepted_by"]:
                raise ValueError(
                    "this invite was already used or is not valid; "
                    "ask for a fresh link")
            if row["expires"] <= time.time():
                raise ValueError(
                    "this invite expired; ask for a fresh link")
            if row["owner"] == member:
                raise ValueError("this is your own invite link")
            if self.near_owner_for(member):
                raise ValueError("you already joined a NEAR space")
            self.db.execute(
                "UPDATE near_invites SET accepted_by = ? "
                "WHERE code_hash = ?", (member, code_hash))
            self.db.execute(
                "INSERT INTO near_members VALUES(?,?,?)",
                (member, row["owner"], row["partner_name"]))
            self.db.commit()
            return {"owner": row["owner"],
                    "partner_name": row["partner_name"]}

    def near_owner_for(self, member):
        with self._lock:
            row = self.db.execute(
                "SELECT owner FROM near_members WHERE member = ?",
                (member,)).fetchone()
            return row["owner"] if row else None

    def near_links(self, username):
        """Who shares NEAR with this profile (never returns codes)."""
        with self._lock:
            members = [dict(r) for r in self.db.execute(
                "SELECT member, partner_name FROM near_members "
                "WHERE owner = ?", (username,))]
            pending = [{"partner_name": r["partner_name"],
                        "expires_at": r["expires"]}
                       for r in self.db.execute(
                           "SELECT partner_name, expires FROM "
                           "near_invites WHERE owner = ? AND "
                           "accepted_by IS NULL AND expires > ?",
                           (username, time.time()))]
            joined = self.db.execute(
                "SELECT owner, partner_name FROM near_members "
                "WHERE member = ?", (username,)).fetchone()
        return {"members": members, "pending": pending,
                "joined": dict(joined) if joined else None}

    def revoke_near(self, username, member=None):
        """Owner removes a member / cancels pending; member leaves."""
        with self._lock:
            if member:  # owner removing their partner
                cur = self.db.execute(
                    "DELETE FROM near_members WHERE owner = ? "
                    "AND member = ?", (username, member))
                self.db.execute(
                    "DELETE FROM near_invites WHERE owner = ? "
                    "AND accepted_by IS NULL", (username,))
            else:  # member leaving, or owner cancelling pending
                cur = self.db.execute(
                    "DELETE FROM near_members WHERE member = ?",
                    (username,))
                self.db.execute(
                    "DELETE FROM near_invites WHERE owner = ? "
                    "AND accepted_by IS NULL", (username,))
            self.db.commit()
            return {"revoked": cur.rowcount > 0}


# ----------------------------------------------------------------- sync

BUNDLE_VERSION = 1


def export_bundle(agent, profile=None):
    """One JSON-able bundle carrying the whole profile to another device."""
    return {
        "bundle": "aanvi-sync", "version": BUNDLE_VERSION,
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "profile": profile or {"username": "guest"},
        "memories": json.loads(agent.memory.export_json()),
        "tasks": [dict(t) for t in agent.tasks],
        "lists": agent.lists_view(),
        "ledger": [dict(e) for e in agent.ledger],
        "payments": [dict(e) for e in getattr(agent, "payments", [])],
        "glossary": dict(agent.glossary),
        "persona": dict(getattr(agent, "persona", {}) or {}),
        "history": [dict(h) for h in
                    getattr(agent, "history", [])],
        "near": {"consent": dict(agent.near.consent),
                 "items": agent.near.timeline(),
                 "dates": [dict(d) for d in agent.near.dates],
                 "movies": [dict(m) for m in agent.near.movies],
                 "games": [dict(g) for g in agent.near.games],
                 "prompt_answers": [dict(a) for a in
                                    agent.near.prompt_answers],
                 "watch": (dict(agent.near.watch.state)
                           if agent.near.watch.state else None),
                 "checks": [dict(c) for c in
                            getattr(agent, "checks", [])],
                 "skills": [dict(k) for k in
                            getattr(agent, "skills", [])]},
    }


def import_bundle(agent, bundle):
    """Merge a bundle into an agent; duplicates are skipped, never wiped."""
    if not isinstance(bundle, dict) or bundle.get("bundle") != "aanvi-sync":
        raise ValueError("not an AANVI sync bundle")
    if bundle.get("version") != BUNDLE_VERSION:
        raise ValueError("unsupported sync bundle version")
    counts = {"memories": 0, "tasks": 0, "list_items": 0, "near": 0}
    for item in bundle.get("memories") or []:
        if isinstance(item, dict) and isinstance(item.get("text"), str):
            result = agent.memory.capture(
                item["text"], item.get("source") or "import",
                item.get("tags") or "")
            counts["memories"] += bool(result.get("stored"))
    known_tasks = {t["text"].lower() for t in agent.tasks}
    for task in bundle.get("tasks") or []:
        # v1 bundles carried plain strings; current ones carry dicts.
        if isinstance(task, str):
            task = {"text": task}
        if (isinstance(task, dict) and isinstance(task.get("text"), str)
                and task["text"].lower() not in known_tasks):
            try:
                added = agent.add_task(
                    task["text"], due=task.get("due"),
                    priority=task.get("priority") or "normal",
                    remind_at=task.get("remind_at"))
            except ValueError:
                continue
            if task.get("done"):
                agent.set_task_done(added["id"], True)
            known_tasks.add(task["text"].lower())
            counts["tasks"] += 1
    for name, items in (bundle.get("lists") or {}).items():
        if not isinstance(items, list):
            continue
        existing = agent.lists.setdefault(str(name), [])
        known = {i["text"].lower() for i in existing}
        for item in items:
            if isinstance(item, str):
                item = {"text": item, "done": False}
            if (isinstance(item, dict)
                    and isinstance(item.get("text"), str)
                    and item["text"].lower() not in known):
                existing.append({"text": item["text"],
                                 "done": bool(item.get("done"))})
                known.add(item["text"].lower())
                counts["list_items"] += 1
    known_ledger = {(e.get("action"), e.get("amount")) for e in agent.ledger}
    for entry in bundle.get("ledger") or []:
        if (isinstance(entry, dict) and entry.get("action")
                and (entry.get("action"), entry.get("amount"))
                not in known_ledger):
            agent.ledger.append({
                "id": agent._id(), "action": entry["action"],
                "amount": entry.get("amount") or 0,
                "status": entry.get("status") or "approval_required"})
            known_ledger.add((entry.get("action"), entry.get("amount")))
    for entry in bundle.get("payments") or []:
        if isinstance(entry, dict) and entry.get("payee"):
            try:
                added = agent.add_payment(entry, source=entry.get(
                    "source") or "manual")
            except (ValueError, TypeError):
                continue
            if not added.get("duplicate") and entry.get(
                    "status") in ("paid_marked", "dismissed",
                                   "approved_handoff"):
                agent.decide_payment(
                    added["id"],
                    "mark_paid" if entry["status"] == "paid_marked"
                    else "dismiss" if entry["status"] == "dismissed"
                    else "approve")
    saved_persona = bundle.get("persona")
    if isinstance(saved_persona, dict) and hasattr(agent, "persona"):
        # Learned profile travels with the user; local explicit
        # choices already made on this device are not overwritten
        # by empty values from the bundle.
        for key, value in saved_persona.items():
            if value not in (None, "", {}, []):
                if key == "interests" and isinstance(value, dict):
                    merged = dict(agent.persona.get("interests") or {})
                    for topic, count in value.items():
                        merged[topic] = max(int(merged.get(topic, 0)),
                                            int(count or 0))
                    agent.persona["interests"] = merged
                elif key in agent.persona:
                    agent.persona[key] = value
    for word, meaning in (bundle.get("glossary") or {}).items():
        agent.glossary.setdefault(str(word).lower(), str(meaning))
    near = bundle.get("near") or {}
    for person, ok in (near.get("consent") or {}).items():
        agent.near.set_consent(str(person), bool(ok))
    known = {(i["person"], i["kind"], i["text"])
             for i in agent.near.timeline()}
    for item in near.get("items") or []:
        if not isinstance(item, dict):
            continue
        key = (item.get("person"), item.get("kind"), item.get("text"))
        if key not in known and all(isinstance(v, str) for v in key):
            if agent.near.share(*key).get("shared"):
                counts["near"] += 1
    # NEAR long-distance + background checks travel too, merged.
    for attr, key in (("dates", "title"), ("movies", "title"),
                      ("games", "name"),
                      ("prompt_answers", "answer")):
        existing = getattr(agent.near, attr)
        known = {(i.get("person"), i.get(key)) for i in existing}
        for item in near.get(attr) or []:
            if (isinstance(item, dict)
                    and (item.get("person"), item.get(key))
                    not in known):
                entry = dict(item)
                entry["id"] = agent.near._next_id
                agent.near._next_id += 1
                existing.append(entry)
                counts["near"] += 1
    if isinstance(near.get("watch"), dict) \
            and not agent.near.watch.state:
        from aanvi.watch import WatchRoom as _WatchRoom
        room = dict(near["watch"])
        if room.get("status") == "playing":
            room["status"] = "paused"
        room["countdown_ends_at"] = None
        agent.near.watch = _WatchRoom(room)
        counts["near"] += 1
    known_checks = {c.get("url") for c in agent.checks}
    for check in near.get("checks") or []:
        if isinstance(check, dict) and check.get("url") \
                and check["url"] not in known_checks:
            entry = dict(check)
            entry["id"] = agent._id()
            agent.checks.append(entry)
    known_skills = {k.get("trigger") for k in agent.skills}
    for skill in near.get("skills") or []:
        if isinstance(skill, dict) and skill.get("trigger") \
                and skill["trigger"] not in known_skills \
                and skill.get("action") in agent._SKILL_ACTIONS:
            entry = dict(skill)
            entry["id"] = agent._id()
            agent.skills.append(entry)
    # Per-module usage history travels too, merged without dupes.
    known_history = {(h.get("module"), h.get("when"),
                      h.get("summary"))
                     for h in getattr(agent, "history", [])}
    for entry in bundle.get("history") or []:
        if not isinstance(entry, dict):
            continue
        key = (entry.get("module"), entry.get("when"),
               entry.get("summary"))
        if (key not in known_history
                and entry.get("module") in agent.MODULE_IDS
                and entry.get("summary")):
            agent.history.append({
                "id": agent._id(), "module": entry["module"],
                "action": str(entry.get("action") or "use")[:60],
                "summary": str(entry["summary"])[:240],
                "via": entry.get("via")
                       if entry.get("via") in
                       ("aanvi", "direct", "background")
                       else "direct",
                "when": str(entry.get("when") or "")})
            known_history.add(key)
    agent.history = agent.history[-500:]
    agent.save()
    return {"imported": counts}
