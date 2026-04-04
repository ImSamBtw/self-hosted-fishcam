#!/bin/bash
exec /usr/bin/ffmpeg \
  -hide_banner \
  -loglevel error \
  -f v4l2 \
  -input_format mjpeg \
  -video_size 1920x1080 \
  -framerate 30 \
  -i /dev/v4l/by-id/usb-Arducam_Technology_Co.__Ltd._Arducam-1080P-HDR_SN0001-video-index0 \
  -c:v copy \
  -f mpjpeg \
  -listen 1 \
  http://127.0.0.1:8090
