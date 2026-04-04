#!/usr/bin/env python3
import json
import time
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

HOST = "127.0.0.1"
PORT = 8002
TTL_SECONDS = 20

sessions = {}
lock = threading.Lock()


def cleanup():
    now = time.time()
    expired = [sid for sid, ts in sessions.items() if now - ts > TTL_SECONDS]
    for sid in expired:
        sessions.pop(sid, None)


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class ViewerHandler(BaseHTTPRequestHandler):
    server_version = "FishViewerCount/1.0"

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path == "/count":
            with lock:
                cleanup()
                count = len(sessions)
            self._send_json(200, {"count": count})
            return

        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path == "/ping":
            data = self._read_json()
            session_id = str(data.get("id", "")).strip()

            if not session_id:
                self._send_json(400, {"error": "missing id"})
                return

            with lock:
                cleanup()
                sessions[session_id] = time.time()
                count = len(sessions)

            self._send_json(200, {"ok": True, "count": count})
            return

        if self.path == "/leave":
            data = self._read_json()
            session_id = str(data.get("id", "")).strip()

            with lock:
                if session_id:
                    sessions.pop(session_id, None)
                cleanup()
                count = len(sessions)

            self._send_json(200, {"ok": True, "count": count})
            return

        self._send_json(404, {"error": "not found"})


if __name__ == "__main__":
    httpd = ThreadedHTTPServer((HOST, PORT), ViewerHandler)
    httpd.serve_forever()
