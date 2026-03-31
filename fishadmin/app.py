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
