"""Decode every PNG, verify visible markers and check private path hygiene."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from PIL import Image

root = Path(sys.argv[1])
private = re.compile(rb"/Users/|/Volumes/|/Applications/|/private/|/var/folders/|/home/|[A-Za-z]:\\Users\\")
scene = root / "shot.blend"
raw = subprocess.check_output(["zstd", "-dc", scene])
assert raw.startswith(b"BLENDER") and not private.search(raw)
del raw
labels = root / "labels.json"
assert not private.search(labels.read_bytes())
spec = json.loads(labels.read_text())
images = sorted((root / "frames").glob("shot_*.png"))
assert len(images) == len(spec["xy"]) == 240
seen = set()
marker_count = 0
for f, path in enumerate(images, 1):
    assert path.name == f"shot_{f:04d}.png"
    with Image.open(path) as im:
        assert im.format == "PNG" and im.size == (3840, 2160)
        assert int(im.info["Frame"]) == f
        assert "File" not in im.info and not private.search(str(im.info).encode())
        digest = sha256(im.tobytes()).digest()
        assert digest not in seen, path
        seen.add(digest)
        for i, (x, y) in enumerate(spec["xy"][f-1]):
            x, y = round(x), round(y)
            if f < 24*i+1 or x < 32 or x > 3808 or y < 32 or y > 2128:
                continue
            rgb = np.asarray(im.crop((x-15, y-15, x+15, y+15)))
            r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
            # Search for the vermilion enamel, not the bright yellow route.
            assert np.sum((r > 175) & (g < 120) & (b < 90)) >= 12, (path.name, i+1)
            marker_count += 1
with (root / "SHA256SUMS").open("w") as f:
    for item in [scene, labels, *images]:
        f.write(f"{sha256(item.read_bytes()).hexdigest()}  {item.relative_to(root).as_posix()}\n")
print(f"Verified {len(seen)} distinct UHD frames and {marker_count} projected markers.")
