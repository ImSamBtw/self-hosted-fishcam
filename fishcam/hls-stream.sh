#!/bin/bash
set -eu

HLS_DIR="/home/shenry13/fishcam/hls"
STREAM_URL="rtsp://192.168.16.1:8554/fishcam"

mkdir -p "$HLS_DIR"
rm -f "$HLS_DIR"/*.m3u8 "$HLS_DIR"/*.ts

exec /usr/bin/ffmpeg \
  -hide_banner \
  -loglevel warning \
  -nostdin \
  -rtsp_transport tcp \
  -i "$STREAM_URL" \
  -an \
  -c:v copy \
  -f hls \
  -hls_time 1 \
  -hls_list_size 3 \
  -hls_flags delete_segments+append_list \
  -hls_segment_filename "$HLS_DIR/segment_%03d.ts" \
  "$HLS_DIR/index.m3u8"
