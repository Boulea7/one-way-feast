"""Check portability, 4K delivery, temporal continuity and the caption area."""

import hashlib
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from motion import LAST, FPS

root = Path(sys.argv[1])
private = re.compile(rb"/Users/|/Volumes/|/Applications/|/private/|/var/folders/|/opt/homebrew/|/home/|[A-Za-z]:\\Users\\")
project = subprocess.check_output(["zstd", "-dc", root / "shot.blend"])
assert project.startswith(b"BLENDER") and not private.search(project)
del project

files = [root / "frames" / f"shot_{i:04d}.png" for i in range(1, LAST + 1)]
assert files == sorted((root / "frames").glob("shot_*.png"))
seen = set()
left, means, differences = [], [], []
previous = None
for i, path in enumerate(files, start=1):
    with Image.open(path) as img:
        assert img.format == "PNG" and img.mode == "RGB" and img.size == (3840, 2160), path
        assert int(img.info["Frame"]) == i and "File" not in img.info, path
        assert not private.search(str(img.info).encode()), path
        img.load()
        luma = np.asarray(img.reduce(8).convert("L"), dtype=np.float32)
    digest = hashlib.sha256(luma.tobytes()).digest()
    assert digest not in seen, f"Repeated thumbnail at frame {i}"
    seen.add(digest)
    assert 10 < luma.mean() < 210 and luma.std() > 11, i
    if i >= 49:
        # The caption stack uses the left 40% at mid-height.
        left.append(luma[34:206, :192].max())
        means.append(luma.mean())
        if previous is not None:
            differences.append(np.abs(luma - previous).mean())
        previous = luma
    if i % FPS == 0:
        print("Decoded", i, "frames", flush=True)
print(f"Peak caption-area luma {max(left):.1f}/255")
print(f"Peak final drift per-frame luminance change {np.abs(np.diff(means)).max():.3f}/255")
print(f"Frame-to-frame mean absolute change {min(differences):.3f}–{max(differences):.3f}/255")
assert max(left) < 100 and np.abs(np.diff(means)).max() < 1.0
assert 0.01 < min(differences) <= max(differences) < 4.5
print("Verified", len(seen), "unique 4K frames,", LAST / FPS, "s")
