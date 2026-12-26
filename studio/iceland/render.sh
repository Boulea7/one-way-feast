#!/usr/bin/env bash
# Run from the project root. Put all cached source material and media in work.
set -euo pipefail
work=${1:?Specify a directory for cached maps and outputs}
stage=${2:-all}
python_cmd=${PYTHON:-python3}
runner=(blender -b --factory-startup)
if [[ -n "${BLENDER_QUEUE:-}" ]]; then
    runner=("$python_cmd" "$BLENDER_QUEUE" "${runner[@]}")
fi

run_blender() {
    "${runner[@]}" "$@"
}

case "$stage" in
    all|map|scene|frames|check) ;;
    *) echo "Expected all, map, scene, frames or check" >&2; exit 2 ;;
esac
mkdir -p "$work"
work=$(cd "$work" && pwd)
if [[ "$stage" == all || "$stage" == scene || "$stage" == map ]]; then
    for target in shot.blend labels.json frames; do
        if [[ -e "$work/$target" ]]; then
            echo "Choose a new output directory; found $work/$target" >&2
            exit 1
        fi
    done
fi
if [[ "$stage" == all || "$stage" == map ]]; then
    for script in dem vectors terrain; do
        "$python_cmd" "studio/iceland/$script.py" "$work"
    done
fi
if [[ "$stage" == all || "$stage" == scene ]]; then
    "$python_cmd" studio/iceland/choreography.py "$work"
    run_blender -t 2 --python-exit-code 1 -P studio/iceland/build.py -- "$work"
fi
if [[ "$stage" == scene || "$stage" == check ]]; then
    run_blender "$work/shot.blend" -t 2 --python-exit-code 1 -P studio/iceland/verify.py
fi
if [[ "$stage" == all || "$stage" == frames ]]; then
    mkdir "$work/frames"
    run_blender "$work/shot.blend" -t 2 --python-exit-code 1 -P studio/iceland/verify.py -o "$work/frames/shot_" -s 1 -e 48 -a
    for first in 49 97 145 193; do
        run_blender "$work/shot.blend" -t 2 --python-exit-code 1 -o "$work/frames/shot_" -s "$first" -e "$((first+47))" -a
    done
fi
if [[ "$stage" == all || "$stage" == frames || "$stage" == check ]]; then
    "$python_cmd" studio/iceland/check_render.py "$work"
fi
