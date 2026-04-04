# Self-Hosted Fish Cam

Public fish livestream and companion site running in a home lab.

## Current Production Build

This project is no longer using direct webcam capture inside the Ubuntu VM.

Current live path:

1. Windows host captures the Arducam webcam
2. Windows FFmpeg publishes the camera to MediaMTX over RTSP
3. Ubuntu VM reads that RTSP stream
4. Ubuntu VM generates HLS locally
5. nginx serves the public website and HLS files
6. Cloudflare Tunnel exposes the site publicly

Public domain:
- `fish.samuelhenry.me`

## Main Features

- Public fish livestream site
- HLS video delivery for better public viewer support
- Public live chat
- Protected admin page behind Cloudflare Access
- Shared public YouTube music queue
- Admin clear-queue control
- Public viewer counter
- Auto-start after reboot

## Environment

### Windows Host
- VMware Workstation Pro
- Physical USB Arducam webcam
- FFmpeg
- MediaMTX

### Ubuntu VM
- Ubuntu 18.04
- nginx
- Python services managed by systemd
- Cloudflare Tunnel

## Important Design Decision

The webcam must stay on the Windows host.

Earlier versions attempted webcam passthrough into the VM. That path caused instability and was abandoned. The stable design is host-side capture with VM-side stream consumption.

## Repository Layout

- `fishcam/` - public site files and HLS generator script
- `fishadmin/` - admin Flask app
- `fishmusic/` - shared music queue service
- `fishviewers/` - viewer count service
- `fishchat/` - chat service code copied from the live system
- `systemd/` - deployed systemd unit files
- `nginx/` - active nginx site config
- `docs/` - deployment and operations notes

## Services

Main Ubuntu services:
- `nginx`
- `fishadmin`
- `fishchat`
- `fishcam-hls`
- `fishviewers`
- `fishmusic`

## Public Music Queue

Users can submit YouTube links through the public page. Songs are added to a shared queue for all viewers. The queue is stored server-side, not in the browser. The admin page can clear the queue.

## Viewer Count

Viewer count is based on active public page sessions with server-side tracking, not on the old webcam service.

## Notes

- HLS output files are generated at runtime and are not stored in Git
- Backup files, cache folders, and generated media segments are excluded from repo sync
- Some older queue entries may need title backfill if they were added before metadata fixes
