"""Check the saved scene for local paths and inspect every delivered PNG."""
import argparse
import hashlib
from pathlib import Path
import re
from statistics import median
import subprocess

from PIL import Image, ImageChops, ImageStat

parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
parser.add_argument('--scene-only', action='store_true')
args = parser.parse_args()
root = args.directory
scene = root / 'shot.blend'
private = re.compile(rb'/Users/|/Volumes/|/Applications/|/private/|/var/folders/|/home/|[A-Za-z]:\\Users\\')
raw = subprocess.check_output(['zstd', '-dc', scene])
assert raw.startswith(b'BLENDER') and not private.search(raw), scene
print('Compressed scene contains no local path signatures.')
if args.scene_only:
    raise SystemExit(0)

frames = sorted((root / 'frames').glob('shot_*.png'))
assert len(frames) == 240
previous = None
seen = set()
changes, means = [], []
for f, path in enumerate(frames, 1):
    assert path.name == f'shot_{f:04d}.png', path
    with Image.open(path) as im:
        assert im.size == (3840, 2160) and im.mode == 'RGB', path
        assert int(im.info['Frame']) == f and not private.search(str(im.info).encode()), path
        assert 'File' not in im.info, path
        thumb = im.resize((320, 180), Image.Resampling.BOX)
        digest = hashlib.sha256(thumb.tobytes()).digest()
        assert digest not in seen, path
        seen.add(digest)
        light = thumb.convert('L')
        stats = ImageStat.Stat(light)
        means.append(stats.mean[0])
        assert light.getextrema()[1] > 180 and stats.stddev[0] > 19, path
        if previous:
            delta = ImageStat.Stat(ImageChops.difference(light, previous)).mean[0]
            changes.append((delta, f))
        previous = light
# A fast crane move can change many pixels at once. Compare its motion with
# neighboring frames and test for changes in overall exposure separately.
for i, (delta, f) in enumerate(changes):
    typical = median(d for d, j in changes[max(0, i - 4):i + 5] if j != f)
    assert delta < 2.5 * typical + 3, (f, delta, typical)
for f, (before, here, after) in enumerate(zip(means, means[1:], means[2:]), 2):
    assert abs(here - (before + after) / 2) < 5, (f, before, here, after)
print(f'Checked all {len(seen)} distinct PNGs. Peak thumbnail mean absolute luminance change '
      f'{max(changes)[0]:.3f} at frame {max(changes)[1]}.')
print('Cut boundaries and their mean changes', [(f, round(d, 3)) for d, f in changes if f % 40 == 1])
