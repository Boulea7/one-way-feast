"""Reopen the saved shot with --disable-autoexec and inspect all 144 frames."""
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view

scene = bpy.context.scene
render = scene.render
assert bpy.data.filepath and bpy.app.background
assert (scene.frame_start, scene.frame_end, render.fps, render.fps_base) == (1, 144, 24, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.filepath == "//frames/shot_"
assert not bpy.data.libraries
assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
assert not [obj for obj in scene.objects if obj.type == "FONT"]
assert (scene["extra_stops"], round(scene["delta_km"], 6)) == (23, 1.918127)
assert round(scene["delta_km"], 2) == 1.92
picture = bpy.data.images["ticket.png"]
assert picture.packed_file and picture.filepath == "//ticket.png"
assert tuple(picture.size) == (2200, 2360)
paper = scene.objects["BRASIL · 23 × KFC"]
wheel = scene.objects["Feed wheel"]
assert paper.data.uv_layers.active and not paper.data.shape_keys.use_relative
assert len(paper.data.shape_keys.key_blocks) == 72
strips = [o for o in scene.objects if o.name.startswith("LED strip")]
assert len(strips) == 21


def light(o):
    return o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value


cam = scene.camera
travel, feed, top, left, right = [], [], [], [], []
for frame in range(1, 145):
    scene.frame_set(frame)
    travel.append(cam.location.copy())
    feed.append(wheel.rotation_euler.x)
    assert cam.data.dof.use_dof and cam.data.dof.focus_distance > 10
    assert math.isclose(paper.data.shape_keys.eval_time, min(71, max(0, frame - 9)) * 10, abs_tol=.001)
    if frame >= 44:
        key = paper.data.shape_keys.key_blocks[min(frame, 80) - 9]
        corners = [world_to_camera_view(scene, cam, paper.matrix_world @ key.data[i].co)
                   for i in (-101, -1, 0, 100)]
        top.append(max(v.y for v in corners))
        left.append(min(v.x for v in corners))
        right.append(max(v.x for v in corners))
    if frame >= 97:
        assert all(light(scene.objects[name]) > 3 for name in ("Plus", "km", "Comma", "Decimal"))
        for i, expected in enumerate(("bc", "abcdfg", "abdeg")):
            digit = sorted(strips, key=lambda o: o.name)[7*i:7*i+7]
            assert "".join(c for c, o in zip("abcdefg", digit) if light(o) > 3) == expected
    else:
        assert light(scene.objects["km"]) == 0
assert all(a > b for a, b in zip(feed[8:43], feed[9:44]))
assert len(set(feed[43:])) == 1
assert all(0 < (a-b).length < .7 for a, b in zip(travel, travel[1:]))
assert min(left) > .40 and max(right) < .99 and max(top) < .995
print(f"144 frames OK. Ticket spans x={min(left):.3f}–{max(right):.3f} from feed stop. "
      f"Top clearance {1-max(top):.3f}. Embedded print {picture.packed_file.size} bytes.")
