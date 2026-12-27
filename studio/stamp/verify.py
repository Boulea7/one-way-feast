"""Cold-open shot.blend, test the visible mechanics and export optional edit anchors."""
import argparse
import csv
import json
from math import degrees, pi
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from motion import CUES, DIE_X, FPS, HITS, LAST, PAD, PAPER, PITCH, ROLLER, WIDTH, counter, feed, stroke

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--labels", type=Path)
parser.add_argument("--test", type=int, nargs="+", default=[])
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
assert bpy.app.background and bpy.data.filepath and "--disable-autoexec" in sys.argv
assert len(args.test) <= 2 and all(1 <= n <= LAST for n in args.test)
scene = bpy.context.scene
out = Path(bpy.data.filepath).resolve().parent
r = scene.render
assert (scene.frame_start, scene.frame_end, r.fps, r.fps_base) == (1, 240, 24, 1)
assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (3840, 2160, 100)
assert r.engine == "BLENDER_EEVEE" and r.filepath == "//frames/shot_"
assert 16 <= scene.eevee.taa_render_samples <= 24 and scene.eevee.use_fast_gi
assert r.use_motion_blur and r.image_settings.file_format == "PNG"
assert (r.image_settings.color_mode, r.image_settings.color_depth) == ("RGB", "8")
cam = scene.camera
assert cam.data.dof.use_dof and cam.data.type == "PERSP"
assert {m.frame: m.name for m in scene.timeline_markers} == CUES
assert not any(o.type == "FONT" for o in scene.objects)
assert not bpy.data.texts and not bpy.data.libraries
assert not bpy.utils.blend_paths(packed=False)
assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
textures = [i for i in bpy.data.images if i.source == "FILE"]
assert len(textures) == 1 and tuple(textures[0].size) == (3200, 1600)
assert textures[0].packed_file and textures[0].filepath == "//separations.png"
data = subprocess.check_output(["zstd", "-qdc", bpy.data.filepath])
for prefix in (b"/Users/", b"/private/", b"/home/", b"/var/folders/", bytes(Path.home())):
    assert prefix not in data, prefix
del data

ids = ("k-cbf7063415c64", "m-ab687618473bc")
assert (scene["from"], scene["to"]) == ids
assert (scene["lat"], scene["lon"], scene["city"]) == ("51.0967152", "17.0341503", "Wrocław")
source = HERE.parents[1]/"data/stores.csv"
if source.exists():
    with source.open(encoding="utf-8") as stream:
        pair = {row["id"]: row for row in csv.DictReader(stream) if row["id"] in ids}
    for k in ids:
        assert all(pair[k][field] == scene[field] for field in ("lat", "lon", "city"))
obj = scene.objects
card = obj["Tractor feed • 16 pitches across"]
assert abs(card["pitch"]-PITCH) < 1e-5 and abs(card["width"]-WIDTH) < 1e-5
assert abs(card["pin_diameter"]-WIDTH*.0175) < 1e-5
inks = card.data.materials[3].node_tree.nodes
rollers = [o for o in obj if o.name.startswith("Feed roller")]
assert len(rollers) == 2
assert obj["Turntable • brioche"].parent == obj["Double • block"]
assert obj["Turntable • chicken"].parent == obj["Pail • block"]
assert obj["1"].parent == obj["Stops drum"] and obj["0"].parent == obj["Metres drum"]

frames, worst_turn, min_caption = [], 0., float("inf")
for f in range(1, LAST+1):
    scene.frame_set(f)
    if f > 1:
        worst_turn = max(worst_turn, degrees(last_rot.rotation_difference(cam.rotation_quaternion).angle))
    last_rot = cam.rotation_quaternion.copy()
    dependency = bpy.context.evaluated_depsgraph_get()
    project = cam.calc_matrix_camera(dependency, x=r.resolution_x, y=r.resolution_y) @ cam.matrix_world.inverted()

    def xy(pt):
        q = project @ Vector((*pt, 1))
        if q.w < .1:
            return None
        return [round((1 + q.x/q.w)*r.resolution_x/2, 2), round((1 - q.y/q.w)*r.resolution_y/2, 2)]

    def visible(pt, subject):
        ray = Vector(pt)-cam.location
        hit, point, normal, face, seen, matrix = scene.ray_cast(dependency, cam.location, ray.normalized(),
                                                              distance=ray.length+.03)
        assert hit and seen == subject, (f, subject.name, seen.name if seen else None, pt)

    assert abs(card.location.y + feed(f)) < 1e-5
    for roller in rollers:
        assert abs(roller.rotation_euler.x*ROLLER-card.location.y) < 1e-5
    for i, ink in enumerate(("Rubine", "Amber", "Umber")):
        coverage = (1.05 if i else 1) * int(f >= HITS[int(i > 0)])
        assert abs(inks[ink].inputs[1].default_value - coverage) < 1e-5
    loc = dict(f=f, stamps={}, dies={}, counter={})
    for i, (brand, name, drum, s) in enumerate((("kfc", "Pail", "Stops drum", -1),
                                               ("mcd", "Double", "Metres drum", 1))):
        x, z, compression = stroke(f, s)
        head = obj[name+" • block"]
        foot = obj[name+" • rubber"]
        assert (head.matrix_world.translation-Vector((x, 0, z))).length < 1e-5
        assert abs(foot.scale.z*PAD-compression) < 1e-5
        toe = foot.matrix_world @ Vector((0, 0, -PAD))
        assert toe.z >= PAPER-1e-5 and (abs(toe.z-PAPER) < 1e-5) == (0 <= f-HITS[i] <= 2)
        if HITS[i] <= f <= HITS[i]+2:
            assert abs(toe.x-DIE_X*s) < 1e-5 and abs(feed(f)) < 1e-5
        assert abs(obj[drum].rotation_euler.x - counter(f, s)) < 1e-5
        if f >= 106:
            assert abs(obj[drum].rotation_euler.x-pi/2) < 1e-5
        loc["dies"][brand] = xy(head.matrix_world @ Vector((0, -1.25, .39)))
        centre = Vector((s*DIE_X, card.location.y, PAPER))
        loc["stamps"][brand] = xy(centre) if f >= HITS[i] else None
        if f in (96, 113, 142, 166, 187) or (s < 0 and f in (39, 43)):
            for dx, dy in ((0, 0), (-.67, -.77), (.61, .62)):
                visible(centre+Vector((dx, dy, 0)), card)
        if 98 <= f <= 144:
            for dx, dy in ((-.75, -.93), (.75, -.93), (0, 1.15)):
                u, v = xy(centre + Vector((dx, dy, 0)))
                assert 300 < u < 3540 and 0 < v < 1820, (f, brand, u, v)
                min_caption = min(min_caption, 1820-v)
    for label in ("+", "1", "0", "m"):
        ob = obj[label]
        loc["counter"][label] = xy(ob.matrix_world.translation)
        if f in (101, 113, 142, 166):
            face = max((p for p in ob.data.polygons if p.normal.z > .9),
                       key=lambda p: p.area)
            visible(ob.matrix_world @ face.center, ob)
        if 101 <= f <= 155:
            for point in ob.bound_box:
                u, v = xy(ob.matrix_world @ Vector(point))
                assert 200 < u < 3640 and 55 < v < 1430, (f, label, u, v)
    frames.append(loc)
assert worst_turn < 6.5, worst_turn
print("Verified all", LAST, "frames,", len(scene.objects), "objects, hits", HITS)
print("Maximum step in degrees:", round(worst_turn, 2), "caption margin:", round(min_caption, 1))
if args.labels:
    args.labels.write_text(json.dumps(dict(width=r.resolution_x, height=r.resolution_y, fps=FPS,
                                          origin="top-left", frames=frames), separators=(",", ":"))+"\n")
for f in args.test:
    scene.frame_set(f)
    r.filepath = str(out/f"uhd_{f:04d}.png")
    start = perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"UHD {f:04d} {perf_counter()-start:.3f} s")
