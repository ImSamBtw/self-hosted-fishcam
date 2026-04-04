#!/usr/bin/env python3
import json
import os
import re
import time
import uuid
import threading
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from urllib.parse import urlparse, parse_qs, quote
from urllib.request import urlopen, Request

HOST = "127.0.0.1"
PORT = 8003
BASE_DIR = "/home/shenry13/fishmusic"
STATE_FILE = os.path.join(BASE_DIR, "state.json")
MAX_QUEUE = 100
YTDLP = "/usr/local/bin/yt-dlp"

lock = threading.Lock()
state = {
    "current": None,
    "queue": []
}

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def load_state():
    global state
    if not os.path.exists(STATE_FILE):
        return
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            current = loaded.get("current")
            queue = loaded.get("queue", [])
            if not isinstance(queue, list):
                queue = []

            # Normalize old entries that might not have title/author_name yet.
            def normalize(item):
                if not isinstance(item, dict):
                    return None
                item.setdefault("title", item.get("video_id", "Unknown title"))
                item.setdefault("author_name", "")
                return item

            current = normalize(current) if current else None
            queue = [normalize(x) for x in queue]
            queue = [x for x in queue if x]

            if current:
                queue.insert(0, current)
                current = None

            state = {
                "current": current,
                "queue": queue
            }
    except Exception:
        state = {"current": None, "queue": []}


def save_state():
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_FILE)


def promote_next():
    if state["current"] is None and state["queue"]:
        nxt = state["queue"].pop(0)
        nxt["started_at"] = time.time()
        state["current"] = nxt


def extract_video_id(value):
    value = (value or "").strip()
    if not value:
        return None

    if VIDEO_ID_RE.fullmatch(value):
        return value

    try:
        parsed = urlparse(value)
    except Exception:
        return None

    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").strip("/")

    if host in ("youtu.be", "www.youtu.be"):
        vid = path.split("/")[0] if path else None
        return vid if vid and VIDEO_ID_RE.fullmatch(vid) else None

    if "youtube.com" in host or "youtube-nocookie.com" in host:
        if path == "watch":
            vid = parse_qs(parsed.query).get("v", [None])[0]
            return vid if vid and VIDEO_ID_RE.fullmatch(vid) else None

        parts = path.split("/")
        if len(parts) >= 2 and parts[0] in ("shorts", "embed", "live", "v"):
            vid = parts[1]
            return vid if vid and VIDEO_ID_RE.fullmatch(vid) else None

    return None


def fetch_oembed_metadata(url):
    title = None
    author_name = ""

    try:
        result = subprocess.run(
            [
                YTDLP,
                "--print", "%(title)s",
                "--print", "%(uploader)s",
                "--skip-download",
                "--no-playlist",
                "--no-warnings",
                url
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=12
        )
        if result.returncode == 0:
            lines = result.stdout.splitlines()
            if len(lines) >= 1:
                title = lines[0].strip() or None
            if len(lines) >= 2:
                author_name = lines[1].strip()
    except Exception:
        pass

    return {
        "title": title,
        "author_name": author_name
    }


def build_entry(url):
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError("Invalid YouTube URL")

    meta = fetch_oembed_metadata(url)
    title = meta.get("title") or video_id
    author_name = meta.get("author_name") or ""

    return {
        "id": uuid.uuid4().hex,
        "video_id": video_id,
        "url": url,
        "title": title,
        "author_name": author_name,
        "added_at": time.time()
    }


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    server_version = "FishMusic/1.1"

    def log_message(self, *args):
        return

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/state":
            with lock:
                if state["current"] is None and state["queue"]:
                    promote_next()
                    save_state()
                payload = {
                    "ok": True,
                    "current": state["current"],
                    "queue": state["queue"],
                    "now": time.time()
                }
            self._send(200, payload)
            return

        if self.path == "/healthz":
            self._send(200, {"ok": True})
            return

        self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if self.path == "/add":
            data = self._read_json()
            url = str(data.get("url", "")).strip()
            if not url:
                self._send(400, {"ok": False, "error": "missing url"})
                return

            try:
                entry = build_entry(url)
            except ValueError:
                self._send(400, {"ok": False, "error": "invalid youtube link"})
                return

            with lock:
                queued_count = len(state["queue"]) + (1 if state["current"] else 0)
                if queued_count >= MAX_QUEUE:
                    self._send(400, {"ok": False, "error": "queue full"})
                    return

                if state["current"] is None:
                    entry["started_at"] = time.time()
                    state["current"] = entry
                else:
                    state["queue"].append(entry)

                save_state()
                payload = {
                    "ok": True,
                    "current": state["current"],
                    "queue": state["queue"],
                    "now": time.time()
                }

            self._send(200, payload)
            return

        if self.path == "/advance":
            data = self._read_json()
            current_id = str(data.get("current_id", "")).strip()

            with lock:
                if state["current"] is None:
                    self._send(200, {"ok": True, "advanced": False, "reason": "nothing playing"})
                    return

                if current_id and state["current"]["id"] != current_id:
                    self._send(200, {
                        "ok": True,
                        "advanced": False,
                        "reason": "current changed",
                        "current": state["current"],
                        "queue": state["queue"],
                        "now": time.time()
                    })
                    return

                state["current"] = None
                promote_next()
                save_state()

                self._send(200, {
                    "ok": True,
                    "advanced": True,
                    "current": state["current"],
                    "queue": state["queue"],
                    "now": time.time()
                })
            return

        if self.path == "/clear":
            with lock:
                state["current"] = None
                state["queue"] = []
                save_state()
            self._send(200, {"ok": True})
            return

        self._send(404, {"ok": False, "error": "not found"})


if __name__ == "__main__":
    os.makedirs(BASE_DIR, exist_ok=True)
    load_state()
    httpd = ThreadedHTTPServer((HOST, PORT), Handler)
    httpd.serve_forever()
