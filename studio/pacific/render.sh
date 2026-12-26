#!/usr/bin/env bash
# Render from the repository root. Optional QUEUE is a Python launcher for shared GPUs.
set -eu
out="${1:?Pass a new shot directory}"
atlas="${2:?Pass atlas.png from studio/globe}"
runner=(blender -b --factory-startup)
if [[ -n "${QUEUE:-}" ]]; then
    runner=("${PYTHON:-python3}" "$QUEUE" "${runner[@]}")
fi
stage=studio/pacific
mkdir -p "$out"
if [[ -e "$out/shot.blend" || -e "$out/frames" ]]; then
    echo "Use a new directory for this render." >&2
    exit 1
fi
if [[ ! -f "$out/atlas.png" ]]; then cp "$atlas" "$out/atlas.png"; fi
cmp "$atlas" "$out/atlas.png"
"${runner[@]}" -t 2 --python-exit-code 1 -P "$stage/build.py" -- "$out"
"${PYTHON:-python3}" "$stage/check_frames.py" "$out" --scene-only
for first in 1 33 65 97 129 161; do
    "${runner[@]}" "$out/shot.blend" -t 2 --python-exit-code 1 -s "$first" -e "$((first+31))" -a
done
nice -n 15 "${PYTHON:-python3}" "$stage/check_frames.py" "$out"
