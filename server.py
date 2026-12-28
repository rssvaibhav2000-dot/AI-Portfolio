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
    POST /api/worldlens    {"text": "Bahnhof Ausgang"}
    POST /api/buywise      {"offers": [{"name","price","shipping","rating"}]}
    POST /api/overlay      {"title": "...", "lines": ["...", ...]}
    POST /api/state        {}                          -> tasks/lists/ledger
    POST /api/demo         {}                          -> seed sample data
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from aanvi.agent import Aanvi
from aanvi.features import buywise, overlay_card, worldlens
from fintrace.engine import FinTrace
from ui import INDEX_HTML

MAX_BODY_BYTES = 65536
_INDEX = INDEX_HTML.encode("utf-8")


def _state(agent):
    return {
        "tasks": list(agent.tasks),
        "lists": {name: list(items) for name, items in agent.lists.items()},
        "ledger": [dict(entry) for entry in agent.ledger],
    }


def seed_demo(agent):
    """Sample data so every panel has something real to show."""
    agent.command("remember Berlin train platform nine")
    agent.command("remember Passport renewal appointment on Friday")
    agent.command("add task book dentist")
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


def handle_api(agent, path, data):
    """Route one JSON API call; raises ValueError on bad input."""
    if path == "/api/aanvi":
        return {"result": agent.command(_require(data, "text", str)),
                "state": _state(agent)}
    if path == "/api/state":
        return {"state": _state(agent)}
    if path == "/api/demo":
        return {"state": seed_demo(agent)}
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
        if action == "contradictions":
            return {"contradictions": store.contradictions()}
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
            return {"person": person, "consent": bool(data.get("ok"))}
        if action == "share":
            return agent.near.share(_require(data, "person", str),
                                    data.get("kind") or "note",
                                    _require(data, "text", str))
        if action == "timeline":
            return {"items": agent.near.timeline(),
                    "consent": dict(agent.near.consent)}
        raise ValueError(f"unknown near action {action!r}")
    if path == "/api/fintrace":
        trace = FinTrace.from_csv(_require(data, "csv", str))
        threshold = _number(data, "threshold", 10000)
        expected = _number(data, "expected", 0)
        return {
            "rows": len(trace.rows),
            "anomalies": trace.anomalies(threshold),
            "entities": trace.entities(),
            "benford": trace.benford(),
            "reconcile": trace.reconcile(expected),
            "report": trace.report_md(),
        }
    if path == "/api/worldlens":
        return {"glossary": worldlens(_require(data, "text", str))}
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
    raise KeyError(path)


def make_server(host="127.0.0.1", port=8765, agent=None):
    """Build (but do not start) the demo server; port 0 picks a free one."""
    agent = agent if agent is not None else Aanvi()
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status, payload):
            self._send(status, json.dumps(payload, default=str).encode(),
                       "application/json")

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/":
                self._send(200, _INDEX, "text/html; charset=utf-8")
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
            if length < 0 or length > MAX_BODY_BYTES:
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
                with lock:  # one agent, serialized commands
                    if path == "/command":
                        if not isinstance(data.get("text"), str):
                            self._send_json(
                                400, {"error": 'expected {"text": "..."}'})
                            return
                        result = agent.command(data["text"])
                    else:
                        result = handle_api(agent, path, data)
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
    server = make_server()
    print("AI Portfolio UI on http://127.0.0.1:8765 (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
