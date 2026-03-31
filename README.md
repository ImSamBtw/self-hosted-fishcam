# Self-Hosted Fish Cam

A self-hosted livestream website for viewing my aquarium remotely through a public web page, with a protected admin panel and a lightweight live guest chat. This project runs inside my Ubuntu VM and is exposed through Cloudflare Tunnel instead of router port forwarding.

## Project Overview

This project started as a way to watch my fish tank remotely, but it became a practical self-hosting and deployment project. The final setup includes:

- a public fish livestream page
- an MJPEG stream served through go2rtc
- nginx as the main reverse proxy
- a Flask-based admin page protected behind Cloudflare Access
- a lightweight live chat system for viewers
- a Cloudflare Tunnel so the site can be accessed publicly without opening ports on my home router

Public site:

`fish.samuelhenry.me`

## Features

- Public livestream page
- Fish camera stream proxied through nginx
- Fullscreen support
- Viewer count tracking
- Admin page for stream control
- Admin routes protected by Cloudflare login
- Live public guest chat
- Automatic temporary usernames like `guest1`, `guest2`, etc.
- Guest number reuse after disconnect
- Timestamped chat messages
- No account system required
- No database required for chat
- Survives reboot through systemd and existing VM startup setup

## Why I Built It

I wanted a real self-hosted project that I would actually use, not just a class lab. I already had a home environment with an Ubuntu VM, Cloudflare Tunnel, and mounted storage, so building a fish cam site on top of that made sense. It also gave me a chance to practice Linux service management, reverse proxy configuration, public/private route separation, and lightweight web app deployment.

## Environment

### Host Machine
- Windows host
- VMware virtual machine setup

### Virtual Machine
- Ubuntu 18.04
- autostarts with host

### Existing Network / Hosting Setup
- Cloudflare Tunnel already configured and working
- public domain/subdomain routed through Cloudflare
- no router port forwarding used

## Architecture

### Main Components

#### 1. nginx
nginx is the main entry point for the site. It listens on port `8000` and handles routing for:
- `/` → public fish page
- `/api/` → proxied go2rtc stream endpoints
- `/admin` → Flask admin app
- `/chatws/` → websocket chat service

#### 2. go2rtc
go2rtc runs in Docker and serves the camera stream. The fish stream is accessed through nginx using:

`/api/stream.mjpeg?src=fishcam`

#### 3. Flask Admin App
A local Flask app runs on port `8001` and provides:
- `/admin`
- `/admin/status`
- `/admin/start`
- `/admin/stop`
- viewer count related endpoints

This route is protected behind Cloudflare Access so the public stream stays open while admin functions stay private.

#### 4. Chat WebSocket Service
The chat system uses a small standalone Python websocket server bound to localhost. It:
- assigns guest names automatically
- reuses guest numbers after disconnect
- broadcasts messages live to all connected users
- adds timestamps
- keeps a small in-memory recent message list only

#### 5. Cloudflare Tunnel
Cloudflare Tunnel routes the public hostname to local nginx. This keeps the service reachable from the internet without exposing home network ports directly.

## Security Considerations

- Used Cloudflare Tunnel instead of router port forwarding
- Kept backend services bound locally where possible
- Put admin functionality behind Cloudflare Access
- Separated public and admin routes in nginx
- Avoided exposing local service ports directly

## Challenges I Ran Into

- Keeping the site simple without rebuilding everything
- Working around older Ubuntu and Python versions
- Adding live chat without breaking the existing site
- Mobile fullscreen behavior being different from desktop

## What I Learned

This project helped me improve with:
- reverse proxy design
- systemd service setup
- Linux deployment workflow
- websocket integration
- Cloudflare Tunnel usage
- separating public and protected routes

## Future Improvements

- basic chat moderation tools
- slow mode or anti-spam limits
- better mobile UI
- snapshot capture
- stream health monitoring
- multiple camera views

## Repository Notes

This repo documents the architecture, files, configuration approach, and implementation details of the project. Sensitive values, credentials, and private config details should be removed or sanitized before publishing.

## Author

Sam Henry  
Computer Information Systems / Cybersecurity student  
Home lab and self-hosting project
