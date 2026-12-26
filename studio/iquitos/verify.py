"""Reopen the shot, check source coordinates, trajectories and editorial projections."""

import csv
import json
import sys
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
objs = scene.objects
cam = scene.camera
r = scene.render
work = Path(bpy.data.filepath).parent
labels = json.loads((work / "labels.json").read_text())
assert (scene.frame_start, scene.frame_end, len(labels)) == (1, 384, 384)
assert (r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.fps_base) == (
    3840,
    2160,
    100,
    24,
    1,
)
assert r.filepath == "//frames/shot_" and not bpy.data.libraries
files = [im for im in bpy.data.images if im.source == "FILE"]
assert len(files) == 1 and all(
    im.packed_file and im.filepath.startswith("//") for im in files
)


def row(path, key, value):
    with path.open(encoding="utf-8-sig") as f:
        return next(x for x in csv.DictReader(f) if x[key] == value)


review = (
    Path(sys.argv[sys.argv.index("--") + 1])
    if "--" in sys.argv
    else Path("sources/field/andes/review.csv")
)
if not review.is_file():
    review = work.parent.parent / "fields/andes/release/review.csv"
candidate = row(review, "review_id", "k-5be4f7b9443a0")
assert (
    candidate["decision"] == "propose" and candidate["nearest_id"] == "k-b326764310be4"
)
old = row(Path("data/stores.csv"), "id", candidate["nearest_id"])


def ll(v):
    return radians(float(v["lon"])), radians(float(v["lat"]))


x, y = ll(old)
u, v = ll(candidate)
dist = 12742.0176 * asin(
    sqrt(sin((v - y) * 0.5) ** 2 + cos(y) * cos(v) * sin((u - x) * 0.5) ** 2)
)
assert (
    abs(float(candidate["nearest_km"]) - dist) < 1e-6
    and abs(dist - scene["min_between_km"]) < 1e-6
)
assert round(dist, 3) == 533.136


# Recompute the nearest old KFC from every point in the base snapshot.
def separation(record):
    lon, lat = ll(record)
    return 12742.0176 * asin(
        sqrt(sin((v - lat) / 2) ** 2 + cos(lat) * cos(v) * sin((u - lon) / 2) ** 2)
    )


with Path("data/stores.csv").open(encoding="utf-8-sig") as stream:
    pool = [
        (separation(rec), rec["id"])
        for rec in csv.DictReader(stream)
        if rec["brand"] == "kfc"
    ]
assert len(pool) == 24126 and min(pool) == (dist, old["id"])
print("Verified distance", dist, "from", len(pool), "records", flush=True)
for key, record in [("Pucallpa", old), ("Iquitos", candidate)]:
    p = objs[key]
    lon, lat = ll(record)
    t = radians(-6.08)
    dx = lon - radians(-73.91)
    v = Vector(
        [
            cos(lat) * sin(dx),
            sin(lat) * cos(t) - cos(lat) * cos(dx) * sin(t),
            sin(lat) * sin(t) + cos(lat) * cos(dx) * cos(t),
        ]
    )
    assert (p.location + Vector((0, 0, 63.710088)) - v * 64.300088).length < 1e-4


# Normalized sum is the midpoint of the shorter great-circle arc.
centre = Vector((0, 0, -63.710088))
direction = (
    objs["Pucallpa"].location + objs["Iquitos"].location - 2 * centre
).normalized()
measure = centre + direction * 64.300088 + Vector((0, 0, 2.45 / 4))


def project(p):
    x, y, _d = world_to_camera_view(scene, cam, p)
    return np.array([round(3840 * x, 2), round(2160 * (1 - y), 2)])


river = objs["Río Amazonas"]
globe = objs["Relief • Peru"]
liner = objs["Amazonas • passenger launch"]
taxi = objs["Water taxi"]
plane = objs["Floatplane"]
birds = objs["Flock"]
town = Vector(json.loads((work / "plan.json").read_text())["town"] + [1.2])
solar = Vector((155, 172, 49))
arcs = [o for o in objs if o.name.startswith("Separation • ")]
assert len(arcs) == 29
assert len([o for o in objs if o.name.startswith("Mirrored • ")]) == 4
poses = [[], [], []]
data = np.load(work / "river.npy") if (work / "river.npy").is_file() else None
raycount = 0
visible = []


def check_water(obj, radius, length):
    if data is not None:
        for x in (-radius, 0, radius):
            for y in np.linspace(-length, length, 7):
                p = obj.matrix_world @ Vector((x, y, 0))
                assert data[round(5 * (p.y + 98)), round(5 * (p.x + 105)), 3] < -0.12, (
                    obj.name,
                    f,
                    p,
                )


for f, row in enumerate(labels, 1):
    scene.frame_set(f)
    eye = cam.matrix_world.translation
    assert river.hide_render == (f <= 144) and globe.hide_render == (f > 144)
    if f <= 144:
        points = {
            key: objs[key].matrix_world.translation for key in ["Pucallpa", "Iquitos"]
        }
        points["measure"] = measure
        for key, start in (("Pucallpa", 23), ("Iquitos", 38)):
            assert objs["Lamp • " + key].hide_render == (f < start)
            a = points[key]
            assert not globe.ray_cast(a, eye - a, distance=(eye - a).length)[0], (
                f,
                key,
            )
            raycount += 1
        for ob in arcs:
            if f >= 103:
                assert not ob.hide_render
            if not ob.hide_render:
                for pt in ob.data.splines[0].points:
                    p = pt.co.xyz
                    assert not globe.ray_cast(p, eye - p, distance=(eye - p).length)[0]
                    raycount += 1
        poses[0].append(row["Iquitos"])
    else:
        points = {"boat": liner.matrix_world.translation, "town": town, "sun": solar}
        if f < 265:
            points["birds"] = birds.matrix_world.translation
        if f >= 265:
            points["plane"] = plane.matrix_world.translation
        check_water(liner, 0.98, 2.81)
        check_water(taxi, 0.34, 1.56)
        assert (taxi.location - liner.location).length > 3.0
        assert 0 < row["boat"][1] < 0.85 * 2160
        assert eye.z > 1
        if f >= 265 and 0 < row["plane"][0] < 3840:
            visible.append(f)
            assert 0 < row["plane"][1] < 0.78 * 2160
        poses[1 if f < 265 else 2].append(row["boat"])
    for name, v in points.items():
        assert np.allclose(project(v), row[name], atol=0.08), (
            f,
            name,
            project(v),
            row[name],
        )
for stage, track in enumerate(poses):
    speed = np.diff(track, axis=0)
    peak = np.max(np.linalg.norm(speed, axis=1))
    accel = np.max(np.linalg.norm(np.diff(speed, axis=0), axis=1))
    print("Peak speed, acceleration", stage, peak, accel, flush=True)
    assert peak < 27 and accel < 3.0
print(
    "Geographic sightlines",
    raycount,
    "plane enters/leaves",
    min(visible),
    max(visible),
    flush=True,
)

# Compare transformed pontoons and wing geometry against the port and canopy,
# including frames where only part of the fuselage is on screen.

scene.frame_set(320)
dg = bpy.context.evaluated_depsgraph_get()


def faces(ob):
    ev = ob.evaluated_get(dg)
    m = ev.to_mesh()
    m.calc_loop_triangles()
    v = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", v)
    t = np.empty(len(m.loop_triangles) * 3, "i4")
    m.loop_triangles.foreach_get("vertices", t)
    ev.to_mesh_clear()
    return v.reshape(-1, 3), t.reshape(-1, 3)


def tree(ob, v, t):
    a = np.asarray(ob.matrix_world)
    return BVHTree.FromPolygons(v @ a[:3, :3].T + a[:3, 3], t, all_triangles=True)


obstacles = {}
for ob in objs:
    if (
        ob.type != "MESH"
        or not ob.users_collection[0].name.startswith(("03", "04"))
        or ob.name == "Forest floor"
    ):
        continue
    v, t = faces(ob)
    z = v[t][:, :, 2].max(axis=1)
    t = t[z > 3.0]
    if len(t):
        obstacles[ob.name] = tree(ob, v, t)
airframe = {ob: faces(ob) for ob in plane.children}
assert len(airframe) and obstacles
hits = set()
for f in range(min(visible) - 6, max(visible) + 7):
    scene.frame_set(f)
    for part, (v, t) in airframe.items():
        solid = tree(part, v, t)
        for k, bvh in obstacles.items():
            if bvh.overlap(solid):
                hits.add((f, k))
print("Aircraft interference", sorted(hits)[:30], flush=True)
assert not hits
