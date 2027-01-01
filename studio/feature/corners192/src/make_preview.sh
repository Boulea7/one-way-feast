#!/bin/zsh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ffmpeg -hide_banner -loglevel error -y -framerate 24 -start_number 1 -i "$ROOT/frames/f%04d.png" -i "$ROOT/source/score.wav" -t 8 -map 0:v:0 -map 1:a:0 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest "$ROOT/render/preview.mp4"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,sample_rate,channels -of default=nw=1 "$ROOT/render/preview.mp4"
