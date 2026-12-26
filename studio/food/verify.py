"""Read back the saved project, check animation, PNG bounds and camera framing."""

from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view as project
from mathutils import Vector

path = Path(bpy.data.filepath).parent
s = bpy.context.scene
assert not bpy.data.libraries and all(
    i.packed_file or not i.filepath for i in bpy.data.images
)
for slug, camera, prefix in [
    ("burger", "Double sesame", "01"),
    ("bucket", "Crispy bucket", "02"),
]:
    img = bpy.data.images.load(str(path / (slug + ".png")))
    px = np.empty(len(img.pixels), dtype="f")
    img.pixels.foreach_get(px)
    alpha = px.reshape(img.size[1], img.size[0], 4)[:, :, 3]
    y, x = np.where(alpha > 0.1)
    assert (
        0 < x.min() < x.max() < img.size[0] - 1
        and 0 < y.min() < y.max() < img.size[1] - 1
    )
    print(slug, list(img.size), "alpha bounds", x.min(), x.max(), y.min(), y.max())
    group = next(c for c in bpy.data.collections if c.name.startswith(prefix))
    turn = next(o for o in group.objects if o.type == "EMPTY")
    for frame in [1, 19, 37, 55, 73]:
        s.frame_set(frame)
        assert abs(turn.rotation_euler.z - (frame - 1) * np.pi / 36) < 1e-5
        pts = [
            project(s, s.camera, o.matrix_world @ Vector(p))
            for o in group.objects
            if o.type == "MESH"
            for p in o.bound_box
        ]
        bounds = np.array(pts)[:, :2]
        print(frame, bounds.min(0), bounds.max(0))
        assert bounds.min() > 0 and bounds.max() < 1
print("All checks passed")
