"""Local demo server for AANVI. Binds 127.0.0.1 only, no auth, no TLS.

    python3 server.py            # http://127.0.0.1:8765
    POST /command {"text": "remember train platform nine"}
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from aanvi.agent import Aanvi

MAX_BODY_BYTES = 65536
_INDEX = b"<h1>AANVI + GLANCE + FINTRACE</h1><p>POST /command {text}</p>"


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
            if self.path == "/":
                self._send(200, _INDEX, "text/html; charset=utf-8")
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/command":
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
            if not isinstance(data, dict) or not isinstance(
                    data.get("text"), str):
                self._send_json(
                    400, {"error": 'expected {"text": "..."}'})
                return
            with lock:  # one agent, serialized commands
                result = agent.command(data["text"])
            self._send_json(200, result)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    server = make_server()
    print("AANVI demo on http://127.0.0.1:8765 (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
