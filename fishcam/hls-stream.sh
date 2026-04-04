#!/bin/bash
exec /usr/bin/ffmpeg \
  -hide_banner \
  -loglevel error \
  -rtsp_transport tcp \
  -i rtsp://192.168.16.1:8554/fishcam \
  -an \
  -c:v copy \
  -f hls \
  -hls_time 1 \
  -hls_list_size 3 \
  -hls_flags delete_segments+append_list \
  -hls_segment_filename /home/shenry13/fishcam/hls/segment_%03d.ts \
  /home/shenry13/fishcam/hls/index.m3u8
