"""Run inside a freshly reopened Blender file, with or without the source tree."""
from collections import Counter
import csv
from math import radians, cos, sin
from pathlib import Path

import bpy
from mathutils import Vector

s = bpy.context.scene
assert s.camera.data.type == "ORTHO"
assert s.render.resolution_x == 3840 and s.render.resolution_y == 2160
assert s.cycles.samples >= 32 and not s.render.film_transparent
assert not bpy.data.libraries and not bpy.data.texts
for texture in ("emboss.png", "lacquer.png"):
    image = bpy.data.images[texture]
    assert image.packed_file and image.filepath == "//" + texture
    assert tuple(image.size) == (8192, 4096), image.size[:]
for key in ("Turntable • brioche", "Turntable • chicken"):
    assert s.objects[key].parent.name == "Tray" and not s.objects[key].animation_data
assert s.objects["Flight"].children
stops = []
for name in ("mcd", "kfc"):
    channel = s.objects["Arrive • " + name]
    assert channel["edition"] == "data/records/both.csv"
    assert len(channel.data.splines) > 10000
    stops.append(channel["arrivals"])
assert stops == [41827, 24375], stops
pins = [o for o in s.objects if "stop" in o]
assert len(pins) == 10 and len({p["id"] for p in pins}) == 10
path = Path(__file__).resolve().parents[2] / "data"
if (path / "records/both.csv").is_file():
    def read(name):
        with (path/name).open(encoding="utf-8-sig", newline="") as table:
            yield from csv.DictReader(table)

    entries = {s["id"]:s for name in ("stores.csv","updates/extra.csv","records/extra.csv")
               for s in read(name)}
    order = [entries[r["id"]] for r in read("records/both.csv")]
    assert len(order) == len(entries) == 66203
    assert Counter(s["brand"] for s in order[1:]) == dict(zip(("mcd","kfc"), stops))
    for pin in pins:
        s0 = order[pin["stop"]-1]
        assert pin["id"] == s0["id"]
        a,b = radians(float(s0["lat"])),radians(float(s0["lon"]))
        point = Vector((cos(a)*sin(b),-cos(a)*cos(b),sin(a)))
        assert (pin.location.normalized()-point).length < 1e-6
print("Self-contained tabletop, 10 store pins and 66,202 arrivals checked.")
