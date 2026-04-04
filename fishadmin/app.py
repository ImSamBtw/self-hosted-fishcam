from flask import Flask, jsonify, Response, request
import subprocess
import time

app = Flask(__name__)

viewers = {}

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Fish Admin</title>
  <style>
    body { font-family: Arial, sans-serif; background:#111; color:#eee; margin:40px; }
    .box { max-width:700px; margin:0 auto; }
    button { padding:12px 18px; margin-right:10px; font-size:16px; cursor:pointer; }
    pre { background:#1b1b1b; padding:16px; border-radius:8px; }
  </style>
</head>
<body>
  <div class="box">
    <h1>Fish Stream Admin</h1>
    <p id="status">Checking status...</p>
    <button onclick="act('/admin/start')">Enable Stream</button>
    <button onclick="act('/admin/stop')">Disable Stream</button>
    <button onclick="loadStatus()">Refresh Status</button>
    <pre id="out"></pre>
  </div>

  <script>
    async function loadStatus() {
      const r = await fetch('/admin/status');
      const data = await r.json();
      document.getElementById('status').textContent = 'Container status: ' + data.status;
      document.getElementById('out').textContent = JSON.stringify(data, null, 2);
    }

    async function act(url) {
      const r = await fetch(url, {method: 'POST'});
      const data = await r.json();
      document.getElementById('out').textContent = JSON.stringify(data, null, 2);
      loadStatus();
    }

    loadStatus();
  </script>
</body>
</html>
"""

def run(cmd):
    p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True
    )
    stdout, stderr = p.communicate()
    return {
        "cmd": cmd,
        "returncode": p.returncode,
        "stdout": stdout,
        "stderr": stderr
    }

def cleanup_viewers():
    now = time.time()
    stale = [sid for sid, ts in viewers.items() if now - ts > 30]
    for sid in stale:
        viewers.pop(sid, None)

@app.route("/admin")
def admin_page():
    return Response(HTML, mimetype="text/html")

@app.route("/admin/status")
def status():
    result = run(["/usr/bin/docker", "inspect", "-f", "{{.State.Status}}", "go2rtc"])
    if result["returncode"] != 0:
        return jsonify({"status": "unknown", **result}), 500
    return jsonify({"status": result["stdout"].strip(), **result})

@app.route("/admin/start", methods=["POST"])
def start():
    result = run(["/usr/bin/docker", "start", "go2rtc"])
    return jsonify(result), (200 if result["returncode"] == 0 else 500)

@app.route("/admin/stop", methods=["POST"])
def stop():
    result = run(["/usr/bin/docker", "stop", "go2rtc"])
    return jsonify(result), (200 if result["returncode"] == 0 else 500)

@app.route("/viewer-ping", methods=["POST"])
def viewer_ping():
    data = request.get_json(silent=True) or {}
    sid = data.get("sid")
    if sid:
        viewers[sid] = time.time()
    cleanup_viewers()
    return jsonify({"ok": True, "count": len(viewers)})

@app.route("/viewer-count")
def viewer_count():
    cleanup_viewers()
    return jsonify({"count": len(viewers)})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001)


# FISH MUSIC ADMIN PATCH START
import re as _fishmusic_re
import urllib.request as _fishmusic_urlreq
from flask import request as _fishmusic_request

@app.route("/music-clear", methods=["POST"])
def fish_music_clear():
    req = _fishmusic_urlreq.Request(
        "http://127.0.0.1:8003/clear",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with _fishmusic_urlreq.urlopen(req, timeout=5) as resp:
            body = resp.read().decode("utf-8", "replace")
        return body, 200, {"Content-Type": "application/json"}
    except Exception:
        return '{"ok": false, "error": "clear failed"}', 500, {"Content-Type": "application/json"}

@app.after_request
def fish_music_admin_button(response):
    try:
        if _fishmusic_request.method != "GET":
            return response

        content_type = (response.headers.get("Content-Type") or "").lower()
        if "text/html" not in content_type:
            return response

        body = response.get_data(as_text=True)
        if "FISH MUSIC ADMIN BUTTON START" in body:
            return response

        button_html = """
<!-- FISH MUSIC ADMIN BUTTON START -->
<div id="fish-music-admin-tools" style="position:fixed;right:20px;bottom:20px;z-index:99999;display:flex;flex-direction:column;gap:8px;align-items:flex-end;">
  <button id="fish-music-clear-btn" type="button"
          style="padding:10px 14px;border:0;border-radius:10px;cursor:pointer;font-weight:600;">
    Clear Music Queue
  </button>
  <div id="fish-music-clear-status" style="font-size:13px;background:rgba(0,0,0,0.65);padding:6px 8px;border-radius:8px;"></div>
</div>
<script>
(function () {
  var btn = document.getElementById("fish-music-clear-btn");
  var status = document.getElementById("fish-music-clear-status");
  if (!btn || !status) return;

  status.textContent = "";

  btn.addEventListener("click", async function () {
    if (!confirm("Clear the public music queue?")) return;

    btn.disabled = true;
    status.textContent = "Clearing...";

    try {
      const res = await fetch("/admin/music-clear", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}"
      });
      const data = await res.json();
      if (data.ok) {
        status.textContent = "Queue cleared.";
      } else {
        status.textContent = "Clear failed.";
      }
    } catch (e) {
      status.textContent = "Clear failed.";
    } finally {
      btn.disabled = false;
    }
  });
})();
</script>
<!-- FISH MUSIC ADMIN BUTTON END -->
"""

        if "</body>" in body.lower():
            body = _fishmusic_re.sub(r"</body\s*>", button_html + "\n</body>", body, count=1, flags=_fishmusic_re.I)
        else:
            body += "\n" + button_html + "\n"

        response.set_data(body)
        response.headers.pop("Content-Length", None)
        return response
    except Exception:
        return response
# FISH MUSIC ADMIN PATCH END
