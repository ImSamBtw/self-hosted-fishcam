import subprocess
import threading
import time
from flask import Flask, Response

app = Flask(__name__)

FFMPEG_CMD = [
    "/usr/bin/ffmpeg",
    "-hide_banner",
    "-loglevel", "error",
    "-rtsp_transport", "tcp",
    "-i", "rtsp://192.168.16.1:8554/fishcam",
    "-an",
    "-c:v", "mjpeg",
    "-q:v", "3",
    "-f", "image2pipe",
    "pipe:1",
]

latest_frame = None
latest_lock = threading.Lock()
last_frame_time = 0

def reader():
    global latest_frame, last_frame_time
    while True:
        proc = subprocess.Popen(
            FFMPEG_CMD,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0
        )

        buf = b""
        try:
            while True:
                chunk = proc.stdout.read(8192)
                if not chunk:
                    break
                buf += chunk

                while True:
                    start = buf.find(b'\xff\xd8')
                    end = buf.find(b'\xff\xd9', start + 2)
                    if start != -1 and end != -1:
                        frame = buf[start:end+2]
                        buf = buf[end+2:]
                        with latest_lock:
                            latest_frame = frame
                            last_frame_time = time.time()
                    else:
                        if len(buf) > 1024 * 1024:
                            buf = buf[-512 * 1024:]
                        break
        finally:
            try:
                proc.kill()
            except Exception:
                pass
            time.sleep(1)

@app.route("/healthz")
def healthz():
    with latest_lock:
        ok = latest_frame is not None and (time.time() - last_frame_time) < 10
    return ("ok\n", 200) if ok else ("starting\n", 503)

@app.route("/fishcam.mjpg")
def fishcam():
    boundary = "frame"

    def generate():
        last_sent = None
        while True:
            with latest_lock:
                frame = latest_frame
            if frame is not None and frame != last_sent:
                yield (
                    b"--" + boundary.encode() + b"\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(frame)).encode() + b"\r\n\r\n" +
                    frame + b"\r\n"
                )
                last_sent = frame
            else:
                time.sleep(0.03)

    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")

if __name__ == "__main__":
    threading.Thread(target=reader, daemon=True).start()
    app.run(host="127.0.0.1", port=8090, threaded=True)
