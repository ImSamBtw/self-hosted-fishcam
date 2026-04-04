# Deployment Notes

## Live Production Paths

Public site:
- `/home/shenry13/fishcam/index.html`

Admin app:
- `/home/shenry13/fishadmin/app.py`

Music queue service:
- `/home/shenry13/fishmusic/server.py`

Viewer count service:
- `/home/shenry13/fishviewers/server.py`

nginx config:
- `/etc/nginx/sites-available/fishcam`

## Stream Path

Windows host webcam capture -> Windows MediaMTX/FFmpeg publish -> Ubuntu RTSP consume -> Ubuntu HLS generation -> nginx -> website

## HLS Output

Generated runtime files:
- `/home/shenry13/fishcam/hls/index.m3u8`
- `/home/shenry13/fishcam/hls/segment_*.ts`

These are intentionally not committed to Git.

## Boot / Recovery

Windows side:
- VM starts automatically
- MediaMTX starts automatically
- FFmpeg publisher starts automatically

Ubuntu side:
- `nginx`
- `fishadmin`
- `fishchat`
- `fishcam-hls`
- `fishviewers`
- `fishmusic`

## Critical Constraint

Do not move the webcam back into the VM design. The stable build depends on Windows owning the camera.
