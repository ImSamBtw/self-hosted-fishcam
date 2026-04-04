# Service Reference

## fishcam-hls
Reads RTSP from the Windows host and generates local HLS output for nginx.

## fishadmin
Admin Flask app for protected management features.

## fishchat
Public chat service used by the public fish cam page.

## fishviewers
Tracks active public viewers using page heartbeats.

## fishmusic
Stores the shared YouTube music queue and current track state.

## nginx
Serves the public site, HLS files, and reverse proxies local services.

## cloudflared
Provides public exposure for the site through Cloudflare Tunnel.
