#!/usr/bin/env bash
# Run from the repository root. Keep frame intermediates outside the checkout.
set -euo pipefail
work=${1:?Specify the output directory}
brand=${2:-both}
format=${3:-1080p}
case "$format" in
    1080p|4k) ;;
    *) echo "Expected 1080p or 4k" >&2; exit 2 ;;
esac
python_cmd=${PYTHON:-python3}
case "$brand" in
    all) brands=(both mcd kfc) ;;
    both|mcd|kfc) brands=("$brand") ;;
    *) echo "Expected all, both, mcd or kfc" >&2; exit 2 ;;
esac
mkdir -p "$work"
work=$(cd "$work" && pwd)
for key in "${brands[@]}"; do
    test -s "data/routes/$key.csv" || { echo "Missing route: $key" >&2; exit 1; }
    dest="$work"
    if [[ "$brand" = all && "$key" != both ]]; then dest="$work/$key"; fi
    for target in one-way-feast.blend hero0174.png frames orbit.mp4 cuts SHA256SUMS; do
        if [[ -e "$dest/$target" ]]; then
            echo "Choose a fresh output directory; found $dest/$target" >&2
            exit 1
        fi
    done
done

maps=${MAPS:-"$work"}
if [[ -z "${MAPS:-}" ]]; then
    "$python_cmd" studio/globe/cartography.py "$maps"
else
    "$python_cmd" - "$maps" <<'PY'
import hashlib
from pathlib import Path
import sys

for name, expected in {
    "atlas.png": "8e2580e9d65d1c83609e8419630010c6248773d0bf7d7059a5eff14c5a37ac93",
    "shelf.raw": "8aa9dd47525ada10d423e5d59da6cc3cb838d457b1d9a0c419ce4c95108f6998",
}.items():
    if hashlib.sha256((Path(sys.argv[1]) / name).read_bytes()).hexdigest() != expected:
        raise ValueError(f"Invalid cached map: {name}")
PY
fi

for key in "${brands[@]}"; do
    dest="$work"
    if [[ "$brand" = all && "$key" != both ]]; then dest="$work/$key"; fi
    mkdir -p "$dest"
    scene="$dest/one-way-feast.blend"
    blender --factory-startup -b -t 2 --python-exit-code 1 -P studio/globe/build.py -- \
        "$dest" --maps "$maps" --data data --brand "$key" --format "$format"
    blender --factory-startup -b "$scene" -t 2 --python-exit-code 1 -P studio/globe/verify.py -- data "$key"
    blender --factory-startup -b "$scene" -t 2 --python-exit-code 1 --python-expr \
        'import bpy; s=bpy.context.scene; s.render.resolution_x=3840; s.render.resolution_y=2160; s.eevee.taa_render_samples=48' \
        -o "$dest/hero" -f 174
done

mkdir "$work/frames"
blender --factory-startup -b "$work/one-way-feast.blend" -t 2 -o "$work/frames/atlas_" -a
ffmpeg -loglevel error -nostdin -n -threads 2 -framerate 24 -start_number 1 -i "$work/frames/atlas_%04d.png" \
    -frames:v 288 -an -c:v libx264 -threads 2 -crf 13 -preset slow -pix_fmt yuv420p -filter_threads 2 \
    -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709' \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$work/orbit.mp4"
if [[ "$brand" = all && "$format" = 4k ]]; then
    for key in kfc mcd both; do
        dest="$work/$key"
        if [[ "$key" = both ]]; then dest="$work"; fi
        mkdir -p "$work/cuts/$key"
        blender --factory-startup -b "$dest/one-way-feast.blend" -t 2 --python-exit-code 1 \
            -P studio/globe/cut.py -- "$key" "$work/cuts/$key"
    done
fi
"$python_cmd" studio/globe/check_render.py "$work" "$brand" "$format"
