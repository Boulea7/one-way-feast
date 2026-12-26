"""Check the saved animation at frame resolution without rendering."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import DROPS, FPS, LAST, transform  # noqa: E402

scene = bpy.context.scene
render = scene.render
assert (scene.frame_start, scene.frame_end, render.fps) == (1, LAST, FPS)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.filepath == "//frames/shot_"
assert not bpy.data.libraries and not render.use_stamp_filename
assert all(not p or p.startswith("//") for p in bpy.utils.blend_paths())
assert all(i.packed_file or not i.filepath for i in bpy.data.images)
assert all(o.library is None for o in scene.objects)

# Sample each tenth of a frame to verify the displacement of the seven
# layers relative to the original model. The order may close but never invert.
for index in range(LAST * 10):
    t = index / (FPS * 10)
    height = [transform(i, t)[0][2] - d[2] for i, d in enumerate(DROPS)]
    assert height == sorted(height) and height[0] >= 0
    if t > 4.3:
        assert max(height) == 0

# Project actual source vertices instead of box corners. AABB tests overstate
# left/right extents, especially during oblique views of the lettuce.
meshes = {}
for collection in scene.collection.children:
    if not collection.name.startswith(("01", "02")):
        continue
    for item in collection.objects:
        if item.type != "MESH":
            continue
        coords = np.empty(3 * len(item.data.vertices), dtype=np.float32)
        item.data.vertices.foreach_get("co", coords)
        meshes[item] = coords.reshape(-1, 3)

bounds = []
for frame in range(1, LAST + 1):
    scene.frame_set(frame)
    camera = scene.camera
    assert camera.data.dof.focus_distance > 0.3
    if frame < 49:
        continue
    projection = camera.calc_matrix_camera(
        bpy.context.evaluated_depsgraph_get(), x=3840, y=2160
    ) @ camera.matrix_world.inverted()
    lo, hi = np.ones(2), np.zeros(2)
    for item, co in meshes.items():
        matrix = item.matrix_world
        if item.name in ("Lower bun", "Base seam"):
            z = np.min(co @ np.array(matrix[2][:3]) + matrix[2][3])
            assert -0.0001 < z < 0.005, (frame, item.name, z)
        m = np.asarray(projection @ matrix, dtype=np.float32)
        projected = co @ m[:,:3].T + m[:,3]
        uv = 0.5 + 0.5 * projected[:,:2] / projected[:,3:]
        lo = np.minimum(lo, uv.min(axis=0))
        hi = np.maximum(hi, uv.max(axis=0))
    if frame in (49, 61, 78, 97, 121, LAST):
        print("Frame", frame, "lower-left", lo, "upper-right", hi, flush=True)
    assert 0.03 < lo[1] and hi[1] < 0.97 and hi[0] < 0.98, (frame, lo, hi)
    if frame >= 61:
        bounds.append((lo, hi))
        assert 0.42 <= lo[0] and hi[0] < 0.98, (frame, lo, hi)
        assert 0.04 < lo[1] and hi[1] < 0.96, (frame, lo, hi)
bounds = np.array(bounds)
print("Food bounds after 2.5 s", bounds[:,0].min(axis=0), bounds[:,1].max(axis=0))
print("Scene verified", len(meshes), "food meshes")
