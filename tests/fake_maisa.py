"""An in-process mock of the Maisa API for the scenario tests.

A real HTTP server on 127.0.0.1, so the SDK's requests go over the network
stack and AppMap records them. It answers POST /v1/kpu/run and has switches
for the ways a real service misbehaves.

Switches (keyword arguments to set()):
  delay           seconds to wait before answering (to trigger the timeout)
  redirect_to     answer 307 with this URL as the Location
  error_shaped    answer 200 with an error body instead of a result
  status          answer this HTTP status (with retry_after, a Retry-After header)
  fail_times      answer `status` only for the first N requests, then normally
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GOOD_RESULT = {
    "result": "42",
    "intents": [{"intent": 0, "result": "42", "solved": True, "explain_steps": []}],
}


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status, body, headers=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode() if length else ""
        sw = self.server.switches
        self.server.requests.append({
            "path": self.path,
            "api_key": self.headers.get("X-API-Key"),
            "idempotency_key": self.headers.get("Idempotency-Key"),
            "body": body,
        })
        if sw.get("status") and len(self.server.requests) <= sw.get("fail_times", 10**6):
            extra = {"Retry-After": str(sw["retry_after"])} if sw.get("retry_after") is not None else {}
            self._send(sw["status"], {"error": "mock error"}, extra)
            return
        if sw.get("delay"):
            time.sleep(sw["delay"])
        if sw.get("redirect_to"):
            self._send(307, {}, {"Location": sw["redirect_to"] + self.path})
            return
        if sw.get("error_shaped"):
            self._send(200, {"error": "KPU execution failed", "result": None})
            return
        self._send(200, GOOD_RESULT)


class FakeMaisa:
    def __init__(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.daemon_threads = True
        self.server.requests = []
        self.server.switches = {}
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server.server_port}"

    @property
    def requests(self):
        return self.server.requests

    def set(self, **switches):
        self.server.switches.update(switches)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
