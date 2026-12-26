"""Decode the entire shot, verify frame stamps, and measure continuity."""

import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from motion import FPS, LAST

parser = argparse.ArgumentParser()
parser.add_argument("destination", type=Path)
args = parser.parse_args()
folder = args.destination / "frames"
files = [folder / f"shot_{f:04d}.png" for f in range(1, LAST + 1)]
assert files == sorted(folder.glob("shot_*.png")), "Missing or surplus frames"

# Include the serialized UI state in the path check, beyond Blender's asset list.
prefixes = ("/Users/", "/Volumes/", "/var/folders/", "/Applications/", "/opt/homebrew/")
project = subprocess.check_output(["zstd", "-dc", args.destination / "shot.blend"])
assert project.startswith(b"BLENDER")
assert not any(p.encode() in project for p in prefixes), "Machine-specific path in scene"

previous = None
levels = []
motion = []
title = []
for frame, path in enumerate(files, start=1):
    with Image.open(path) as im:
        assert im.format == "PNG" and im.mode == "RGB" and im.size == (3840, 2160), frame
        assert int(im.info["Frame"]) == frame
        assert not any(p in str(im.info) for p in prefixes), frame
        im.load()
        luma = np.asarray(im.reduce(8).convert("L"), dtype=np.float32)
    assert 12 < luma.mean() < 210 and luma.std() > 16, frame
    levels.append(luma.mean())
    if previous is not None:
        delta = np.abs(luma - previous).mean()
        assert delta > 0.01, f"Repeated frame {frame}"
        motion.append(delta)
    if frame >= 61:
        # The lowest part of the table carries a warm reflection. The space
        # for type occupies x=0–40%, y=15–77% in top-left image coordinates.
        title.append(luma[40:208, :192].max())
    previous = luma
    if frame % FPS == 0:
        print("Decoded", frame, "frames", flush=True)

# After the final bounce, camera parallax is the only moving element.
# Look for single-frame changes in global luminance and adjacent-frame error.
stable = np.array(levels[107:])
deltas = np.array(motion[107:])
print(f"Peak title luma {max(title):.0f}/255")
print(f"Peak luminance change during final drift {np.abs(np.diff(stable)).max():.3f}/255")
print(f"Final drift pixel delta {deltas.min():.3f}–{deltas.max():.3f}/255")
assert max(title) < 100
assert np.abs(np.diff(stable)).max() < 0.8 and deltas.max() < 3
print("Verified", len(files), "4K RGB frames,", len(files) / FPS, "s")
