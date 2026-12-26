"""Render a restrained three-second, seamless rocking motion from a saved scene."""

import math
import shutil
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1 :]
out = Path(args[0]).resolve()
size = int(args[1]) if len(args) > 1 else 900
samples = int(args[2]) if len(args) > 2 else 12
scene = bpy.context.scene
scene.render.resolution_x = scene.render.resolution_y = size
scene.cycles.samples = samples
scene.render.use_persistent_data = True
scene.render.use_stamp_filename = False
for slug, cam, start, direction in [
    ("burger", "Double sesame", "01", 1),
    ("bucket", "Crispy bucket", "02", -1),
]:
    scene.camera = bpy.data.objects[cam]
    collection = next(c for c in bpy.data.collections if c.name.startswith(start))
    obj = next(o for o in collection.objects if o.type == "EMPTY")
    obj.animation_data_clear()
    (out / slug).mkdir(parents=True, exist_ok=True)
    for i in range(72):
        path = out / slug / f"{i:04}.png"
        if path.exists() and path.stat().st_size:
            continue
        # The return stroke shares exact poses with the outbound motion.
        other = (36 - i) % 72
        if other < i:
            shutil.copyfile(path.with_name(f"{other:04}.png"), path)
            continue
        obj.rotation_euler.z = direction * 0.27 * math.sin(math.tau * i / 72)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
