"""Local demo server + browser UI for the AI Portfolio.

    python3 server.py            # http://127.0.0.1:8765

Open the page and toggle between AANVI, GLANCE, NEAR, FINTRACE,
WORLDLENS, BUYWISE and OVERLAY. Binds 127.0.0.1 only, no auth, no TLS,
no network calls out. JSON API:

    POST /command          {"text": "remember train platform nine"}
    POST /api/aanvi        {"text": "..."}            -> result + state
    POST /api/glance       {"action": "capture"|"recall"|"summarize"|
                            "export"|"contradictions"|"permission", ...}
    POST /api/near         {"action": "consent"|"share"|"timeline", ...}
    POST /api/fintrace     {"csv": "...", "threshold": n, "expected": n}
    POST /api/fintrace/upload?filename=stmt.pdf&threshold=n&expected=n
                           raw .pdf/.csv file bytes (max 10 MB)
    POST /api/worldlens    {"text": "Bahnhof Ausgang"}
    POST /api/buywise      {"offers": [{"name","price","shipping","rating"}]}
    POST /api/overlay      {"title": "...", "lines": ["...", ...]}
    POST /api/state        {}                          -> tasks/lists/ledger
    POST /api/demo         {}                          -> seed sample data
    POST /api/auth         {"action": "register"|"login"|"logout"|"me"|"update"}
    POST /api/llm          {"action": "status"|"ask", "text": "..."}
    POST /api/persona      {"action": "get"|"set", ...}  learned profile
    GET  /manifest.webmanifest, /sw.js, /icon.svg, /health  (PWA)
    POST /api/sync         {"action": "export"|"import", "bundle": {...}}
    POST /api/today        {}  -> overdue/due/approvals/pinned at a glance
    POST /api/search       {"query": "..."}  -> everything that matches
    POST /api/tasks        {"action": "add"|"done"|"delete", ...}
    POST /api/lists        {"action": "toggle"|"remove", "list", "item"}
    POST /api/ledger       {"action": "approve"|"reject", "id": n}
    POST /api/connectors   {"action": "status"|"save_app"|"connect_key"|
                            "disconnect"|"try", "service": "gmail", ...}
    GET  /api/connectors/oauth/start?service=gmail   -> sign-in redirect
    GET  /api/connectors/oauth/callback?code&state   -> back to /#apps

Login is optional and local: guests share one workspace, each profile
gets its own agent/memory. The LLM is optional and local-only (Ollama
or LM Studio on this machine); without it the rule router answers.
"""

import json
import os
import threading
import urllib.parse
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from aanvi.agent import Aanvi
from aanvi.features import buywise, overlay_card, worldlens
from fintrace.engine import FinTrace
from fintrace.pdf import from_upload
from integrations import (LocalLLM, ProfileStore, export_bundle,
                          import_bundle)
from aanvi import persona as persona_mod
from connectors import ConnectorManager, ConnectorStore
from ui import INDEX_HTML, MANIFEST_JSON, SERVICE_WORKER_JS, ICON_SVG

MAX_BODY_BYTES = 65536
MAX_SYNC_BYTES = 524288  # sync bundles carry memories
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_INDEX = INDEX_HTML.encode("utf-8")


def _state(agent):
    return {
        "tasks": [dict(t) for t in agent.tasks],
        "lists": agent.lists_view(),
        "ledger": [dict(entry) for entry in agent.ledger],
        "glossary": dict(agent.glossary),
        "persona": persona_mod.public_profile(agent.persona),
        "today": agent.today(),
    }


def seed_demo(agent):
    """Sample data so every panel has something real to show."""
    agent.command("remember Berlin train platform nine")
    pinned = agent.command(
        "remember Passport renewal appointment on Friday")
    if pinned.get("id"):
        agent.memory.set_pinned(pinned["id"], True)
    agent.command("add task book dentist today")
    agent.command("remind me to water the plants tomorrow")
    agent.command("add Oat Milk to Groceries")
    agent.command("add Coffee to Groceries")
    agent.command("request pay rent 500")
    agent.near.set_consent("Partner", True)
    agent.near.share("Partner", "plan",
                     "Sunset at Tempelhofer Feld, Saturday 19:40")
    return _state(agent)


def _require(data, field, kind):
    value = data.get(field)
    if not isinstance(value, kind) or (kind is str and not value.strip()):
        raise ValueError(f"expected {field!r} as {kind.__name__}")
    return value


def _number(data, field, default):
    value = data.get(field, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected {field!r} as a number")
    return value


def handle_api(agent, path, data, ctx=None):
    """Route one JSON API call; raises ValueError on bad input."""
    if path == "/api/aanvi":
        return {"result": agent.command(_require(data, "text", str)),
                "state": _state(agent)}
    if path == "/api/persona":
        action = _require(data, "action", str)
        if action == "get":
            return {"persona": persona_mod.public_profile(agent.persona),
                    "greeting": persona_mod.greeting(
                        agent.persona, agent.today())}
        if action == "set":
            return {"persona": agent.set_persona(
                name=data.get("name"), tone=data.get("tone"),
                length=data.get("length"),
                language_mix=data.get("language_mix"),
                forget=bool(data.get("forget")))}
        raise ValueError(f"unknown persona action {action!r}")
    if path == "/api/state":
        return {"state": _state(agent)}
    if path == "/api/demo":
        return {"state": seed_demo(agent)}
    if path == "/api/today":
        return {"today": agent.today(), "state": _state(agent)}
    if path == "/api/search":
        return agent.search(_require(data, "query", str))
    if path == "/api/tasks":
        action = _require(data, "action", str)
        if action == "add":
            from aanvi.agent import parse_due, _parse_priority
            body, due = parse_due(_require(data, "text", str))
            body, priority = _parse_priority(body)
            agent.add_task(body, due=data.get("due") or due,
                           priority=data.get("priority") or priority)
        elif action in ("done", "undone"):
            agent.set_task_done(int(data["id"]), action == "done")
        elif action == "delete":
            agent.delete_task(int(data["id"]))
        else:
            raise ValueError(f"unknown tasks action {action!r}")
        return {"state": _state(agent)}
    if path == "/api/lists":
        action = _require(data, "action", str)
        name = _require(data, "list", str)
        item = _require(data, "item", str)
        if action == "toggle":
            agent.set_list_item_done(name, item, bool(data.get("done")))
        elif action == "remove":
            agent.remove_list_item(name, item)
        else:
            raise ValueError(f"unknown lists action {action!r}")
        return {"state": _state(agent)}
    if path == "/api/ledger":
        action = _require(data, "action", str)
        if action not in ("approve", "reject"):
            raise ValueError(f"unknown ledger action {action!r}")
        entry = agent.decide_ledger(int(data["id"]), action == "approve")
        return {"entry": entry, "state": _state(agent)}
    if path == "/api/glance":
        action = _require(data, "action", str)
        store = agent.memory
        if action == "capture":
            return store.capture(_require(data, "text", str),
                                 data.get("source") or "chat",
                                 data.get("tags") or "")
        if action == "recall":
            return {"results": store.recall(_require(data, "query", str))}
        if action == "summarize":
            return {"summary": store.summarize(_require(data, "text", str))}
        if action == "export":
            return {"json": store.export_json()}
        if action == "import":
            results = store.import_json(_require(data, "json", str))
            return {"imported": sum(bool(r.get("stored"))
                                    for r in results)}
        if action == "contradictions":
            return {"contradictions": store.contradictions()}
        if action == "list":
            return {"memories": store.list_memories(
                limit=int(data.get("limit") or 50))}
        if action == "pin":
            return store.set_pinned(int(data["id"]),
                                    bool(data.get("pinned", True)))
        if action == "delete":
            return store.delete(int(data["id"]))
        if action == "permission":
            source = _require(data, "source", str)
            store.set_permission(source, bool(data.get("allowed")))
            return {"source": source, "allowed": bool(data.get("allowed"))}
        raise ValueError(f"unknown glance action {action!r}")
    if path == "/api/near":
        action = _require(data, "action", str)
        if action == "consent":
            person = _require(data, "person", str)
            agent.near.set_consent(person, bool(data.get("ok")))
            agent.save()
            return {"person": person, "consent": bool(data.get("ok"))}
        if action == "share":
            result = agent.near.share(_require(data, "person", str),
                                      data.get("kind") or "note",
                                      _require(data, "text", str))
            agent.save()
            return result
        if action == "delete":
            result = agent.near.delete(int(data["id"]))
            agent.save()
            return result
        if action == "timeline":
            return {"items": agent.near.timeline(),
                    "consent": dict(agent.near.consent)}
        raise ValueError(f"unknown near action {action!r}")
    if path == "/api/fintrace":
        trace = FinTrace.from_csv(_require(data, "csv", str))
        threshold = _number(data, "threshold", 10000)
        expected = _number(data, "expected", 0)
        return _fintrace_result(trace, threshold, expected)
    if path == "/api/worldlens":
        if data.get("action") == "add_word":
            word = _require(data, "word", str).strip().lower()
            agent.glossary[word] = _require(data, "meaning", str).strip()
            agent.save()
            return {"glossary": dict(agent.glossary), "added": word}
        return {"glossary": worldlens(_require(data, "text", str),
                                      agent.glossary),
                "your_words": dict(agent.glossary)}
    if path == "/api/buywise":
        offers = data.get("offers")
        if not isinstance(offers, list) or not offers:
            raise ValueError("expected 'offers' as a non-empty list")
        return {"ranked": buywise(offers)}
    if path == "/api/overlay":
        title = _require(data, "title", str)
        lines = data.get("lines")
        if (not isinstance(lines, list)
                or not all(isinstance(line, str) for line in lines)):
            raise ValueError("expected 'lines' as a list of strings")
        return {"title": title, "lines": lines,
                "card": overlay_card(title, lines)}
    ctx = ctx or {}
    if path == "/api/auth":
        profiles = ctx["profiles"]
        action = _require(data, "action", str)
        if action == "register":
            result = profiles.register(
                _require(data, "username", str),
                _require(data, "password", str),
                data.get("display_name") or "", data.get("language") or "en")
            return {**result, "_set_cookie": result["token"]}
        if action == "login":
            result = profiles.login(_require(data, "username", str),
                                    _require(data, "password", str))
            return {**result, "_set_cookie": result["token"]}
        if action == "logout":
            profiles.logout(ctx.get("token"))
            return {"logged_out": True, "_clear_cookie": True}
        if action == "me":
            return {"profile": ctx.get("profile"),
                    "llm": ctx["llm"].status()}
        if action == "update":
            if not ctx.get("profile"):
                raise ValueError("log in first")
            return {"profile": profiles.update_profile(
                ctx["profile"]["username"], data.get("display_name"),
                data.get("language"))}
        raise ValueError(f"unknown auth action {action!r}")
    if path == "/api/llm":
        llm = ctx["llm"]
        action = _require(data, "action", str)
        if action == "status":
            return {"llm": llm.status()}
        if action == "ask":
            text = _require(data, "text", str)
            memories = agent.memory.recall(text, limit=5)
            context = "\n".join("- " + m["text"] for m in memories)
            learned = persona_mod.learn(agent.persona, text)
            agent.save()
            emotion = persona_mod.detect_emotion(text)
            system = persona_mod.persona_prompt(agent.persona, context)
            try:
                result = llm.chat(text, context, system=system)
                result["reply"] = persona_mod.warm_wrap(
                    agent.persona, result["reply"], emotion)
                return {**result, "available": True,
                        "emotion": emotion,
                        "voice": persona_mod.voice_for(emotion),
                        "learned": learned,
                        "memories_used": len(memories)}
            except RuntimeError as exc:
                chat = persona_mod.chat_reply(agent.persona, text)
                if chat:
                    fallback = persona_mod.warm_wrap(
                        agent.persona, chat, emotion)
                elif context:
                    fallback = ("From what I remember about you:\n"
                                + context)
                else:
                    fallback = persona_mod.greeting(
                        agent.persona, agent.today())
                return {"available": False, "reply": fallback,
                        "source": "memory-fallback", "detail": str(exc),
                        "emotion": emotion,
                        "voice": persona_mod.voice_for(emotion),
                        "learned": learned,
                        "memories_used": len(memories)}
        raise ValueError(f"unknown llm action {action!r}")
    if path == "/api/connectors":
        manager = ctx["connectors"]
        action = _require(data, "action", str)
        if action == "status":
            return manager.status()
        service = _require(data, "service", str)
        if action == "save_app":
            return manager.save_app(service, data.get("client_id"),
                                    data.get("client_secret"))
        if action == "connect_key":
            return manager.connect_key(service, data.get("fields"))
        if action == "disconnect":
            return manager.disconnect(service)
        if action == "try":
            return manager.try_read(service, data.get("text") or "")
        raise ValueError(f"unknown connectors action {action!r}")
    if path == "/api/sync":
        action = _require(data, "action", str)
        if action == "export":
            return {"bundle": export_bundle(agent, ctx.get("profile"))}
        if action == "import":
            return import_bundle(agent, data.get("bundle"))
        raise ValueError(f"unknown sync action {action!r}")
    raise KeyError(path)


def _fintrace_result(trace, threshold, expected):
    return {
        "rows": len(trace.rows),
        "anomalies": trace.anomalies(threshold),
        "entities": trace.entities(),
        "categories": trace.categories(),
        "flag_counts": trace.flag_counts(threshold),
        "benford": trace.benford(),
        "reconcile": trace.reconcile(expected),
        "report": trace.report_md(),
    }


def handle_upload(filename, data, threshold=10000, expected=0):
    """Analyse an uploaded .pdf/.csv ledger; raises ValueError."""
    if not data:
        raise ValueError("uploaded file is empty")
    trace, kind = from_upload(os.path.basename(str(filename or "")), data)
    result = _fintrace_result(trace, threshold, expected)
    result.update({"kind": kind,
                   "filename": os.path.basename(str(filename or ""))})
    return result


def make_server(host="127.0.0.1", port=8765, agent=None, profiles=None,
                llm=None, data_dir=None):
    """Build (but do not start) the demo server; port 0 picks a free one.

    Guests share one agent; each logged-in profile gets its own agent
    (own GLANCE memory, tasks, lists, NEAR), so profiles never mix.
    """
    profiles = profiles if profiles is not None else ProfileStore(
        os.path.join(data_dir, "profiles.db") if data_dir else ":memory:")
    llm = llm if llm is not None else LocalLLM()
    guest_db = (os.path.join(data_dir, "guest.db")
                if data_dir else ":memory:")
    agents = {"guest": agent if agent is not None else Aanvi(guest_db)}
    managers = {}
    lock = threading.Lock()

    def connectors_for(profile):
        name = profile["username"] if profile else "guest"
        if name not in managers:
            path = (os.path.join(data_dir, "connectors-%s.json" % name)
                    if data_dir else None)
            managers[name] = ConnectorManager(ConnectorStore(path))
        return managers[name]

    def agent_for(profile):
        if not profile:
            return agents["guest"]
        username = profile["username"]  # regex-validated at register
        if username not in agents:
            db = (os.path.join(data_dir, username + ".db")
                  if data_dir else ":memory:")
            agents[username] = Aanvi(db)
        return agents[username]

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type, cookie=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status, payload):
            cookie = None
            if isinstance(payload, dict):
                token = payload.pop("_set_cookie", None)
                if token:
                    cookie = (f"aanvi_session={token}; HttpOnly; "
                              "SameSite=Lax; Path=/; Max-Age=604800")
                elif payload.pop("_clear_cookie", None):
                    cookie = ("aanvi_session=; HttpOnly; SameSite=Lax; "
                              "Path=/; Max-Age=0")
            self._send(status, json.dumps(payload, default=str).encode(),
                       "application/json", cookie)

        def _token(self):
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                return auth[len("Bearer "):].strip()
            for part in self.headers.get("Cookie", "").split(";"):
                name, _, value = part.strip().partition("=")
                if name == "aanvi_session":
                    return value
            return None

        def _redirect_uri(self):
            base = os.environ.get("AANVI_PUBLIC_URL", "").rstrip("/")
            if not base:
                base = "http://" + self.headers.get(
                    "Host", "127.0.0.1:8765")
            return base + "/api/connectors/oauth/callback"

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/api/connectors/oauth/start",
                        "/api/connectors/oauth/callback"):
                query = parse_qs(urlsplit(self.path).query)
                try:
                    with lock:
                        profile = profiles.profile_for_token(
                            self._token())
                        manager = connectors_for(profile)
                        if path.endswith("/start"):
                            url = manager.oauth_start_url(
                                query.get("service", [""])[0],
                                self._redirect_uri())
                            self.send_response(302)
                            self.send_header("Location", url)
                            self.send_header("Content-Length", "0")
                            self.end_headers()
                        else:
                            if query.get("error"):
                                raise ValueError(
                                    "sign-in was cancelled")
                            result = manager.oauth_callback(
                                query.get("code", [""])[0],
                                query.get("state", [""])[0])
                            self.send_response(302)
                            self.send_header(
                                "Location",
                                "/#apps?connected=" + result["service"])
                            self.send_header("Content-Length", "0")
                            self.end_headers()
                except (ValueError, TypeError, RuntimeError) as exc:
                    self.send_response(302)
                    self.send_header(
                        "Location", "/#apps?error="
                        + urllib.parse.quote(str(exc)))
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                return
            if path == "/":
                self._send(200, _INDEX, "text/html; charset=utf-8")
            elif path == "/manifest.webmanifest":
                self._send(200, MANIFEST_JSON.encode(),
                           "application/manifest+json")
            elif path == "/sw.js":
                self._send(200, SERVICE_WORKER_JS.encode(),
                           "text/javascript; charset=utf-8")
            elif path == "/icon.svg":
                self._send(200, ICON_SVG.encode(), "image/svg+xml")
            elif path == "/health":
                self._send_json(200, {"ok": True, "app": "aanvi"})
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            if path != "/command" and not path.startswith("/api/"):
                self._send_json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                self._send_json(400, {"error": "bad Content-Length"})
                return
            if path == "/api/fintrace/upload":
                if length < 0 or length > MAX_UPLOAD_BYTES:
                    self._send_json(413, {"error": "file too large (max 10 MB)"})
                    return
                query = parse_qs(urlsplit(self.path).query)
                try:
                    threshold = float(query.get("threshold", ["10000"])[0])
                    expected = float(query.get("expected", ["0"])[0])
                except ValueError:
                    self._send_json(400, {"error": "bad threshold/expected"})
                    return
                try:
                    result = handle_upload(
                        query.get("filename", [""])[0],
                        self.rfile.read(length), threshold, expected)
                except (ValueError, TypeError) as exc:
                    self._send_json(400, {"error": str(exc)})
                    return
                self._send_json(200, result)
                return
            cap = MAX_SYNC_BYTES if path == "/api/sync" else MAX_BODY_BYTES
            if length < 0 or length > cap:
                self._send_json(413, {"error": "body too large"})
                return
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._send_json(400, {"error": "body must be JSON"})
                return
            if not isinstance(data, dict):
                self._send_json(400, {"error": "body must be a JSON object"})
                return
            try:
                with lock:  # serialized: profiles/agents stay consistent
                    token = self._token()
                    profile = profiles.profile_for_token(token)
                    agent = agent_for(profile)
                    if path == "/command":
                        if not isinstance(data.get("text"), str):
                            self._send_json(
                                400, {"error": 'expected {"text": "..."}'})
                            return
                        result = agent.command(data["text"])
                    else:
                        result = handle_api(agent, path, data, {
                            "profiles": profiles, "llm": llm,
                            "profile": profile, "token": token,
                            "connectors": connectors_for(profile)})
            except KeyError:
                self._send_json(404, {"error": "not found"})
                return
            except (ValueError, TypeError) as exc:
                self._send_json(400, {"error": str(exc)})
                return
            self._send_json(200, result)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    data_dir = os.environ.get("AANVI_DATA_DIR", "data")
    os.makedirs(data_dir, exist_ok=True)
    # Local by default. Set AANVI_HOST=0.0.0.0 only on a network you
    # trust (home Wi-Fi / Tailscale) or behind a cloud host's HTTPS;
    # then always use a profile password. PORT is honoured for
    # free-cloud hosts that assign one.
    host = os.environ.get("AANVI_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT",
                              os.environ.get("AANVI_PORT", "8765")))
    server = make_server(host=host, port=port, data_dir=data_dir)
    print(f"AI Portfolio UI on http://{host}:{port} (Ctrl-C to stop)")
    if host not in ("127.0.0.1", "localhost", "::1"):
        print("Reachable beyond this device: use a profile password "
              "and a trusted network / HTTPS only.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
