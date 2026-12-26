"""Reopen the packed .blend in background Blender; prove geometry and frame alignment."""

import json
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

assert bpy.app.background and bpy.data.filepath
folder = Path(bpy.data.filepath).resolve().parent
scene = bpy.context.scene
plan = json.loads((folder / "survey.json").read_bytes())
labels = json.loads((folder / "labels.json").read_bytes())
poses = json.loads((folder / "camera.json").read_bytes())
source = Path(__file__).resolve().parents[2] / "data/iceland-roads/routes.json"
assert sha256(source.read_bytes()).hexdigest() == scene["routes_sha256"] == plan["source"]
assert scene.render.engine == "BLENDER_EEVEE" and scene.render.fps == 24
assert scene.frame_start == 1 and scene.frame_end == 768
assert scene.render.filepath == "//frames/shot_"
assert not scene.render.use_stamp_filename
assert scene.view_settings.view_transform == "AgX"
assert scene.render.pixel_aspect_x == scene.render.pixel_aspect_y == 1.0
assert scene.render.resolution_percentage == 100
assert scene.render.resolution_x == 3840 and scene.render.resolution_y == 2160
assert scene.eevee.taa_render_samples == 16
assert scene.render.image_settings.file_format == "PNG"
assert scene.render.image_settings.color_mode == "RGB"
assert scene.render.image_settings.color_depth == "8"
assert not bpy.data.libraries and not bpy.data.texts
for datablocks in (
    bpy.data.objects,
    bpy.data.cameras,
    bpy.data.curves,
    bpy.data.materials,
    bpy.data.lights,
):
    for block in datablocks:
        assert not block.animation_data or not block.animation_data.drivers
imgs = [image for image in bpy.data.images if image.source == "FILE"]
assert {im.name for im in imgs} == {"night", "snow"}
for im in imgs:
    assert im.filepath == "//" + im.name + ".png"
    assert im.packed_file
    assert (
        sha256(im.packed_file.data).digest()
        == sha256((folder / (im.name + ".png")).read_bytes()).digest()
    )
    assert list(im.size) == [5200, 2900]
assert len(poses) == len(labels["xy"]) == len(labels["visible"]) == len(labels["tip"]) == 768
assert labels["names"] == list("ABCDEFGH") + ["J1", "J2"]
assert labels["clips"] == [[1, 384, 12], [385, 768, 48]]
orders = {"globe": "ADBHGECF", "baseline": "FCEHGBDA", "strict": "ABDGHECF"}
ends = {"globe": 193, "baseline": 433, "strict": 769}
curves = []
for rule, path in plan["paths"].items():
    assert orders[rule] == path["order"] == labels["beats"][rule]["order"]
    assert len(path["legs"]) == 7
    assert abs(path["km"] - sum(leg["km"] for leg in path["legs"])) < 1e-7
    for i, leg in enumerate(path["legs"]):
        assert path["order"][i : i + 2] == leg["pair"]
        ob = scene.objects[rule + " | " + leg["pair"]]
        p = ob.data.splines[0].points
        co = np.empty(len(p) * 4, dtype="f4")
        p.foreach_get("co", co)
        assert np.max(np.abs(co.reshape(-1, 4)[:, :3] - leg["xyz"])) < 0.000005
        a, b = path["beats"][i : i + 2]
        curves.append((ob, a, b, ends[rule]))
    assert all(
        labels["visible"][beat - 1][labels["names"].index(name)]
        for name, beat in zip(path["order"], path["beats"])
    )
assert round(plan["paths"]["globe"]["km"], 2) == 94.23
assert round(plan["paths"]["baseline"]["km"], 3) == 122.012
assert round(1000 * (plan["paths"]["strict"]["km"] - plan["paths"]["baseline"]["km"]), 3) == 39.158
terrain = scene.objects["Reykjanes | Ísland • raised survey"]
tree = BVHTree.FromObject(terrain, bpy.context.evaluated_depsgraph_get())
cam = scene.camera


def project(point):
    x, y, d = world_to_camera_view(scene, cam, point)
    return np.array([3840 * x, 2160 * (1 - y)]), d


def clear(point):
    direction = point - cam.location
    result = tree.ray_cast(cam.location, direction.normalized(), max(0.001, direction.length - 0.003))
    return result[0] is None


errors = []
covered = []
hidden_tip = []
for f, pose in enumerate(poses, 1):
    scene.frame_set(f)
    assert (cam.location - Vector(pose["eye"])).length < 0.0001
    for ob, start, stop, end in curves:
        assert ob.hide_render == (f <= start or f >= end)
        if start <= f <= stop:
            assert -0.0001 <= ob.data.bevel_factor_end <= 1.0001
        if stop <= f < end:
            assert abs(1 - ob.data.bevel_factor_end) < 1.0e-6
    for i, name in enumerate(labels["names"]):
        if i < 8:
            ob = scene.objects[name + " • beacon"]
            assert ob["store_id"] == plan["ids"][i]
            center = ob.matrix_world @ Vector((0, 0, 1.84))
            active = ob.scale.x > 0.0001
        else:
            ob = scene.objects[name + " • returned to"]
            center = ob.location
            active = f >= labels["crossings"][i - 8]
        xy, z = project(center)
        delta = max(abs(xy - np.array(labels["xy"][f - 1][i])))
        if max(abs(xy)) < 5000:
            errors.append(delta)
        if 0 < xy[0] < 3840 and 0 < xy[1] < 2160 and active and z > 0:
            if not clear(center):
                covered.append((f, name))
            assert delta < 0.125, (f, name, delta)
        in_view = active and 0 < xy[0] < 3840 and 0 < xy[1] < 2160 and z > 0
        assert bool(in_view and clear(center)) == labels["visible"][f - 1][i], (
            f,
            name,
            xy.tolist(),
            active,
        )
        if labels["visible"][f - 1][i]:
            assert active and 0 <= xy[0] <= 3840 and 0 <= xy[1] <= 2160 and z > 0
    tip = labels["tip"][f - 1]
    if tip:
        rule = "globe" if f <= 157 else ("baseline" if f <= 337 else "strict")
        point = scene.objects[rule + " • travelling star"].location
        q, _depth = project(point)
        assert max(abs(q - tip)) < 0.05
        assert 80 < q[0] < 3760 and 90 < q[1] < 1800
        assert not (q[0] < 1140 and q[1] < 770)
        if not clear(point):
            hidden_tip.append(f)
print("Packed images", len(imgs), "curves", len(curves), "max label residual", max(errors))
print("Terrain occludes these projected stations", covered)
print("Terrain occludes these tracer centres", hidden_tip)
print("768 local frames checked")
assert not hidden_tip
