"""Validate the rendered sequence and inspect the packed scene for local paths."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

out = Path(sys.argv[1])
private = re.compile(rb'/Users/|/Volumes/|/Applications/|/private/|/var/folders/|/opt/homebrew/|/home/|[A-Za-z]:\\Users\\')
scene = subprocess.check_output(['zstd','-dc',out/'shot.blend'])
assert scene.startswith(b'BLENDER') and not private.search(scene)
del scene
if '--scene-only' in sys.argv:
    print('Scene is portable.')
    sys.exit(0)

paths = sorted((out/'frames').glob('shot_*.png'))
assert len(paths) == 192
seen,delta,gutter,bottom = set(),[],[],[]
last = None
for f,path in enumerate(paths,1):
    assert path.name == f'shot_{f:04d}.png'
    with Image.open(path) as img:
        assert img.mode == 'RGB' and img.size == (3840,2160)
        assert int(img.info['Frame']) == f and 'File' not in img.info
        assert not private.search(str(img.info).encode())
        img.load()
        grey = np.asarray(img.reduce(8).convert('L'),dtype=np.float32)
    digest = hashlib.sha256(grey.tobytes()).hexdigest()
    assert digest not in seen, f
    seen.add(digest)
    gutter.append(grey[:,:(192 if f>=97 else 120)].max())
    # Individual tiny shorelines can be brighter than the subtitle field.
    # Measure both the brightest pixel and the 99.9th percentile across it.
    bottom.append((grey[-32:].max(),np.percentile(grey[-32:],99.9)))
    if last is not None:
        delta.append(np.abs(grey-last).mean())
    last = grey
    assert 7<grey.mean()<170 and grey.std()>7
peak,field = np.max(bottom,axis=0)
print(f'{len(seen)} unique frames. Title peak {max(gutter)}, subtitle peak {peak}, p99.9 {field:.1f}.')
print(f'Mean absolute change, range {min(delta):.3f}–{max(delta):.3f}.')
assert max(gutter)<120 and field<100 and peak<175
assert .001<min(delta) and max(delta)<10
