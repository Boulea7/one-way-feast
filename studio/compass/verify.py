"""Check the physical scale, footprint, pin positions and projection of the instrument."""
import json
from math import dist
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

assert bpy.app.background and bpy.data.filepath
scene = bpy.context.scene
camera = scene.camera
render = scene.render
assert (scene.frame_start, scene.frame_end, render.fps, render.fps_base) == (1, 144, 24, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.filepath == "//frames/shot_"
assert not bpy.data.libraries
assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
assert not [i for i in bpy.data.images if i.source == "FILE" and not i.packed_file]
assert not [t for t in bpy.data.texts if t.use_module]

record = json.loads((Path(__file__).resolve().parents[2] / "data/updates/iguatemi.json").read_text())
labels = json.loads((Path(bpy.data.filepath).parent / "labels.json").read_text())
assert record["osm"] in scene["source"] and len(labels) == 144
kfc, mcd = scene.objects["KFC"], scene.objects["McDonald's"]
outline = record["boundary_xy_m"]
assert outline[0] == outline[-1] and len(outline) == 53


def metres(point):
    return point[0] * 50 - 29, point[1] * 50 - 33


def inside(x, y):
    crossings = 0
    for (u,v),(a,b) in zip(outline, outline[1:]):
        if (v>y) != (b>y) and u+(a-u)*(y-v)/(b-v) > x:
            crossings += 1
    return crossings % 2


for name in ("Main building · 52 corners", "Jade relief"):
    vertices = scene.objects[name].data.vertices
    assert len(vertices) == 104
    for start in (0, 52):
        points = [metres(v.co) for v in vertices[start:start+52]]
        if dist(points[0],outline[0]) > .001:
            points.reverse()
        for point, ref in zip(points, outline[:-1]):
            assert dist(point, ref) < .0001

prior = -1
for frame, row in enumerate(labels, 1):
    scene.frame_set(frame)
    west = row["west_m"]
    assert prior <= west <= 60 and (frame > 20 or west == 0) and (frame < 82 or west == 60)
    assert dist(metres(kfc.location), (-west, 0)) < .0001
    assert dist(metres(mcd.location), record["mcd_xy_m"]) < .0001
    assert abs(scene.objects["Displacement"].scale.x - max(.0001,west/60)) < .0001
    for key, obj, height in (("kfc", kfc, .335), ("mcd", mcd, .523)):
        assert inside(*metres(obj.location))
        c = world_to_camera_view(scene, camera, obj.matrix_world @ Vector((0,0,height)))
        assert c.z > camera.data.clip_start
        assert dist((3840*c.x, 2160*(1-c.y)), row[key]) < .012
    assert 1450 < row["kfc"][0] < row["mcd"][0] < 3630
    assert 220 < row["mcd"][1] < row["kfc"][1] < 1780
    prior = west

print("Verified 52 corners, 144 camera poses and 288 pin positions. No external files.")
