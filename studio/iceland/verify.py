"""Check the reopened scene, animation, inputs and projected label coordinates."""
import hashlib
import json
from math import dist
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
root = Path(bpy.data.filepath).parent
labels = json.loads((root / "labels.json").read_text())
spec = json.loads(Path("data/iceland.json").read_text())
assert (scene.render.resolution_x, scene.render.resolution_y) == (3840, 2160)
assert scene.render.resolution_percentage == 100
assert scene.render.engine == "BLENDER_EEVEE"
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 240, 24)
assert len(labels["xy"]) == 240
assert len(labels["stations"]) == len(scene.timeline_markers) == 8
assert [s["id"] for s in labels["stations"]] == spec["order"]
assert abs(scene["distance_km"] - spec["distance_km"]) < 1e-8
for name in ["stores.csv", "iceland.json"]:
    assert hashlib.sha256((Path("data") / name).read_bytes()).hexdigest() == scene[name+"_sha256"]
atlas, = [image for image in bpy.data.images if image.source == "FILE"]
assert atlas.packed_file and atlas.filepath == "//atlas.png"
assert hashlib.sha256(atlas.packed_file.data).hexdigest() == scene["atlas.png_sha256"]
assert not bpy.data.libraries
arcs = sorted((o for o in scene.objects if o.name.startswith("Arc ")), key=lambda ob: ob.name)
assert len(arcs) == 7
for i, arc in enumerate(arcs):
    assert len(arc.data.splines) == 1
    points = arc.data.splines[0].points
    for node, point in [(i, points[0]), (i+1, points[-1])]:
        assert dist(labels["stations"][node]["point"], point.co.xyz) < 1e-5
assert abs(sum(ob["length_km"] for ob in arcs) - scene["distance_km"]) < 1e-8
pins = sorted((o for o in scene.objects if o.name.startswith("Signal • ")), key=lambda ob: ob.name)
assert len(pins) == 8
last = [0] * len(arcs)
for f in range(1, 241):
    scene.frame_set(f)
    for i, ob in enumerate(pins):
        start = i*24+1
        p = labels["stations"][i]
        assert p["frame"] == start and p["id"] == ob.parent["store_id"]
        assert ob.hide_render == (f < start)
        q = ob.parent.matrix_world.translation
        assert dist(q, p["point"]) < 1e-5
        x, y, _ = world_to_camera_view(scene, scene.camera, Vector(q))
        assert dist((3840*x, 2160*(1-y)), labels["xy"][f-1][i]) < .03
        if f == start or f >= 204:
            assert .05 < x < .95 and .10 < y < .90
    for i, arc in enumerate(arcs):
        offset = f - i*24 - 1
        assert arc.hide_render == (offset <= 0)
        progress = arc.data.bevel_factor_end
        if 0 < offset <= 24:
            assert last[i] < progress
        if offset >= 24:
            assert progress == 1
        last[i] = progress
print("Verified map, input digests, 240 camera poses, eight arrival cues and seven arcs.")
