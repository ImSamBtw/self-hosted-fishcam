# Architecture Overview

## Main Components
- nginx reverse proxy
- go2rtc in Docker for MJPEG camera stream
- Flask admin app on localhost:8001
- Python websocket chat server on localhost:8765
- Cloudflare Tunnel for public access

## Routing
- `/` serves the public fish camera page
- `/api/` proxies the stream backend
- `/admin` proxies the Flask admin app
- `/chatws/` proxies the websocket chat service

## Security Approach
- public stream page remains open
- admin page is protected by Cloudflare Access
- backend services stay behind nginx
- no direct router port forwarding
