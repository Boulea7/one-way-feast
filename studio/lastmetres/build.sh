#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
nice -n 18 .venv/bin/python -B studio/render_queue.py blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P studio/lastmetres/build.py -- "$A/lastmetres" "$@"
