"""Check the saved shot, its timing and the pixel coordinates for editorial."""

import csv
import json
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
work = Path(bpy.data.filepath).parent
r = scene.render
assert (scene.frame_start, scene.frame_end, r.fps, r.fps_base) == (1, 288, 24, 1)
assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (3840, 2160, 100)
assert r.filepath == "//frames/shot_" and not bpy.data.libraries
images = [i for i in bpy.data.images if i.source == "FILE"]
assert len(images) == 3 and all(
    i.filepath.startswith("//") and i.packed_file for i in images
)
assert abs(scene["increment_km"] - 161.680563) < 1e-6
assert len(bpy.data.objects["Planalto"].data.vertices) == 1024**2
assert len(bpy.data.objects["Brasil • cut relief"].data.vertices) > 200000
with Path("data/updates/extra.csv").open() as f:
    stores = {row["id"] for row in csv.DictReader(f) if row["country"] == "BR"}
pins = [o for o in scene.objects if o.name.startswith("Cabochon • ")]
country = [o for o in pins if o.users_collection[0].name.startswith("01")]
local = {o.name.split(" • ")[1]: o for o in pins if o not in country}
assert {o.parent["store_id"] for o in country} == stores and len(country) == 23
assert {k: o.parent["store_id"] for k, o in local.items()} == {
    "start": "k-3cf4c011b23d6",
    "extra": "add-4c420435bb36e",
    "end": "k-65bbf5965f8db",
}
labels = json.loads((work / "labels.json").read_text())
assert len(labels) == 288
plan = work / "plan.json"
national = {}
if plan.is_file():
    national = {
        k: Vector(v["point"]) / 100 + Vector((0, 0, 0.14))
        for k, v in json.loads(plan.read_text())["brazil"]["trio"].items()
    }
for f, row in enumerate(labels, 1):
    scene.frame_set(f)
    assert set(row) == set(local)
    assert sum(not ob.hide_render for ob in country) == (
        max(0, min(23, (f - 1) // 3)) if f <= 120 else 0
    ), f
    for key, ob in local.items():
        assert ob.hide_render == (f < (201 if key == "extra" else 121))
        if f < 121 and not national:
            continue
        p = national[key] if f < 121 else ob.parent.matrix_world.translation
        x, y, z = world_to_camera_view(scene, scene.camera, p)
        assert (
            z > 0
            and abs(x * 3840 - row[key][0]) < 0.03
            and abs((1 - y) * 2160 - row[key][1]) < 0.03
        ), (f, key, row)
        if f >= 121:
            assert 0.44 < x < 0.9 and 0.2 < y < 0.8
    for name, start, stop, a, b in (
        ("A • 248.87 km", 156, 201, "start", "extra"),
        ("B • 170.79 km", 204, 239, "extra", "end"),
    ):
        obj = scene.objects[name]
        assert obj.hide_render == (f < start)
        assert (obj.data.bevel_factor_end == 1) == (f >= stop)
        if f == stop:
            pts = obj.data.splines[0].points
            for k, i in ((a, 0), (b, -1)):
                assert (local[k].parent.location - pts[i].co.xyz).length < 1e-4
print(
    "OK: 288 frames, 23 stores, 3 packed atlases, 2 arcs, editorial projections",
    flush=True,
)
