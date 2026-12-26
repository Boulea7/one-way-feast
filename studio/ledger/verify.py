"""Read all frames of the packed ledger without rendering them."""
import csv
from math import isclose, tau
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view

scene = bpy.context.scene
objects = scene.objects
render = scene.render
assert bpy.app.background and bpy.data.filepath
assert (scene.frame_start, scene.frame_end, render.fps, render.fps_base) == (1, 192, 24, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.filepath == "//frames/shot_"
assert not bpy.data.libraries
assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
assert not [obj for obj in objects if obj.type == "FONT"]
assert len([o for o in objects if o.name.startswith("Marble ")]) == 23
assert len([o for o in objects if o.name.startswith("Pilot ")]) == 46

data = Path(__file__).resolve().parents[2] / "data"


def read(path):
    with (data / path).open(encoding="utf-8",newline="") as fd:
        yield from csv.DictReader(fd)


brand = {r["id"]:r["brand"] for r in read("stores.csv")}
added = {r["id"] for r in read("updates/extra.csv") if r["country"] == "BR" and r["brand"] == "kfc"}
route = [r["id"] for r in read("updates/both.csv")]
marbles, lamps = [], []
for n in range(1,24):
    rail = objects[f"Rail {n:02}"]
    i = rail["seq"]-1
    original = route[i-1:i+2]
    assert original == [rail["previous"], rail["inserted"], rail["next"]]
    marble = objects[f"Marble {n:02}"]
    assert marble["id"] == original[1]
    assert (marble.location.xy - rail.location.xy).length < .0001
    marbles.append(marble)
    pair = [objects[f"Pilot {n:02} {side}"] for side in ("L","R")]
    assert pair[0].location.x < marble.location.x < pair[1].location.x
    assert [p["id"] for p in pair] == original[::2]
    assert [brand[p["id"]] for p in pair] == [p["brand"] for p in pair] == [
        "mcd", "mcd" if n < 23 else "kfc"]
    lamps.append(pair)
assert {m["id"] for m in marbles} == added
x, y, travel = [], [], []
for f in range(1,193):
    scene.frame_set(f)
    cam = scene.camera
    travel.append(cam.location.copy())
    for i, (marble, pair) in enumerate(zip(marbles, lamps)):
        hit = 8+4*i
        if f == hit or f >= hit+9:
            assert isclose(marble.location.z, 1.039, abs_tol=.0001)
        elif f < hit:
            assert marble.location.z > 1.04
        for pilot in pair:
            p = pilot.active_material.node_tree.nodes["Principled BSDF"].inputs
            assert (p["Emission Strength"].default_value > 1) == (f >= 101+2*i)
            assert (p["Emission Color"].default_value[1] > .2) == (pilot["brand"] == "mcd")
        if f >= hit:
            for item in (marble,*pair):
                v = world_to_camera_view(scene,cam,item.location)
                x.append(v.x)
                y.append(v.y)
    if f < 6 or f > 96 or (f-8)%4 == 1:
        count = max(0,min(23,(f-4)//4))
        for name, divisor in (("Units",1),("Tens",10)):
            assert isclose(objects[name].rotation_euler.x*10/tau, count//divisor, abs_tol=.0001)
assert all(0 < (b-a).length < .5 for a,b in zip(travel,travel[1:]))
print(f"192 frames. Centres in x {min(x):.3f}–{max(x):.3f}, y {min(y):.3f}–{max(y):.3f}.")
assert min(x) > .36 and max(x) < .99 and min(y) > .15 and max(y) < .99
print("23 verified insertions, 22 matched neighbours and one mixed pair in the last slot.")
