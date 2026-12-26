"""Reopen the saved take to verify the packed artwork and every shop's location."""

import csv
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from motion import CENTER, FPS, LAST, PLATE_TOP, pose  # noqa: E402

scene = bpy.context.scene
render = scene.render
assert (scene.frame_start, scene.frame_end, scene.frame_step) == (1, LAST, 1)
assert (render.fps, render.fps_base) == (FPS, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.filepath == "//frames/shot_" and not render.use_stamp_filename
assert not bpy.data.libraries
assert all(not path or path.startswith("//") for path in bpy.utils.blend_paths())
atlas, = [i for i in bpy.data.images if i.source == "FILE"]
assert atlas.filepath == atlas.packed_files[0].filepath == "//atlas.png"
assert tuple(atlas.size) == (8192, 4096)
assert hashlib.sha256(atlas.packed_file.data).hexdigest() == scene["atlas_sha256"]
stores = HERE.parents[1] / "data" / "stores.csv"
assert hashlib.sha256(stores.read_bytes()).hexdigest() == scene["stores_sha256"]
with stores.open(encoding="utf-8-sig") as f:
    locations = {"mcd": [], "kfc": []}
    for row in csv.DictReader(f):
        locations[row["brand"]].append((float(row["lat"]), float(row["lon"])))


def vertices(obj):
    values = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", values)
    return values.reshape(-1, 3)


for obj in [o for o in scene.objects if "stores" in o]:
    brand = obj["brand"]
    lat, lon = np.radians(locations.pop(brand)).T
    expected = np.column_stack((np.cos(lat) * np.sin(lon), -np.cos(lat) * np.cos(lon), np.sin(lat)))
    assert len(expected) == len(obj.data.polygons) == obj["stores"]
    centers = vertices(obj).reshape(-1, 6, 3).mean(axis=1)
    centers /= np.linalg.norm(centers, axis=1, keepdims=True)
    error = np.max(np.linalg.norm(centers - expected, axis=1))
    assert error < 1e-6 and obj.parent.name == "Sidereal turn"
    print(brand, len(expected), "store locations verified")
assert not locations

# Actual projected vertices constrain both the safe area and edge clearance.
parts = {o: vertices(o) for group in scene.collection.children if group.name.startswith(("02", "03"))
         for o in group.objects if o.type == "MESH"}
well, = [o for o in parts if o.name.startswith("Hand-thrown")]
assert abs(parts[well][0][2] - PLATE_TOP) < 1e-6
camera = scene.camera
axis = scene.objects["Obliquity"]
spin = scene.objects["Sidereal turn"]
assert np.allclose(axis.location, CENTER) and abs(axis.location.z - PLATE_TOP - 1) < 1e-6
for frame in range(1, LAST + 1):
    scene.frame_set(frame)
    position, _, _, lens, _, _, focus, _, longitude = pose(frame)
    assert np.allclose(position, camera.location) and abs(lens - camera.data.lens) < 1e-4
    assert abs(camera.data.dof.focus_distance - focus) < 1e-4
    assert abs(spin.rotation_euler.z + longitude) < 1e-5
    if frame < 49:
        continue
    projection = camera.calc_matrix_camera(
        bpy.context.evaluated_depsgraph_get(), x=3840, y=2160
    ) @ camera.matrix_world.inverted()
    lo, hi = np.ones(2), np.zeros(2)
    for obj, points in parts.items():
        matrix = np.asarray(projection @ obj.matrix_world, dtype=np.float32)
        raw = points @ matrix[:, :3].T + matrix[:, 3]
        uv = 0.5 + 0.5 * raw[:, :2] / raw[:, 3:]
        lo = np.minimum(lo, uv.min(axis=0))
        hi = np.maximum(hi, uv.max(axis=0))
    if frame in (49, 72, 96, 120, 144):
        print(frame, "place setting bounds", lo, hi)
    assert lo[0] > 0.38 and hi[0] < 0.995 and lo[1] > 0.01, (frame, lo, hi)
print("Verified all shops, dolly, contact, frame bounds and packed artwork.")
