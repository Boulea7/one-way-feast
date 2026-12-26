#!/usr/bin/env bash
# Run from the repository root. Use a shared queue when several shots share a GPU.
set -euo pipefail
work=${1:?Provide a fresh output directory}
python_cmd=${PYTHON:-python3}
mkdir -p "$work"
work=$(cd "$work" && pwd)
if [[ -e "$work/shot.blend" || -e "$work/frames" ]]; then
    echo 'Use a new output directory to preserve previous renders.' >&2
    exit 1
fi
run_blender() {
    if [[ -n "${BLENDER_QUEUE:-}" ]]; then
        "$python_cmd" "$BLENDER_QUEUE" blender -b --factory-startup "$@"
    else
        nice -n 15 blender -b --factory-startup "$@"
    fi
}
run_blender -t 2 --python-exit-code 1 -P studio/bridges/build.py -- "$work"
"$python_cmd" studio/bridges/check.py "$work" --scene-only
mkdir "$work/frames"
run_blender "$work/shot.blend" -t 2 --python-exit-code 1 -P studio/bridges/verify.py -- --labels "$work/labels.json"
for first in 1 41 81 121 161 201; do
    run_blender "$work/shot.blend" -t 2 -s "$first" -e "$((first+39))" -a
done
"$python_cmd" studio/bridges/check.py "$work"
