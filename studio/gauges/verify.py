"""Check the saved gauge scene without handlers, external files or auto-execution."""
import argparse
import json
from math import degrees
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from motion import (BRANDS, CUES, FPS, LAST, PRINT, PERCENT, UPPER, X, Z,
                    certificate, checked, drum, labels, travel)

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--labels", type=Path)
cli.add_argument("--test", type=int, nargs="+", default=[])
source = cli.add_mutually_exclusive_group()
source.add_argument("--gaps", type=float, nargs=3, metavar=("K", "M", "BOTH"))
source.add_argument("--bounds", type=Path)
args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
assert bpy.app.background and bpy.data.filepath and "--disable-autoexec" in sys.argv
assert len(args.test) <= 2 and all(1 <= f <= LAST for f in args.test)
path = Path(bpy.data.filepath)
scene = bpy.context.scene
r = scene.render
assert (scene.frame_start, scene.frame_end, r.fps, r.fps_base) == (1, LAST, FPS, 1)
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
assert not [im for im in bpy.data.images if im.source == "FILE"]
data = subprocess.check_output(["zstd", "-qdc", str(path)])
for prefix in (b"/Users/", b"/private/", b"/home/", b"/var/folders/", bytes(Path.home())):
    assert prefix not in data, prefix
del data
gaps = checked(tuple(scene["gap_percent"]))
assert scene["source"] in {"certificate", "editor"}
assert abs(scene["point_scale"]-PERCENT) < 1e-6
if args.gaps or args.bounds:
    expected = certificate(args.bounds) if args.bounds else checked(args.gaps)
    assert all(abs(a-b) < 1e-6 for a, b in zip(gaps, expected)), (gaps, expected)
metadata = labels(gaps)
objs = scene.objects
for name, count in (("Sixteen cut teeth", 6), ("Cut rack", 42), ("Ivory stripe", 6),
                    ("Sun • marigold", 2), ("Square • ruby", 2)):
    assert sum(o.name.startswith(name) for o in objs) == count, name
for brand, title in zip(BRANDS, ("KFC", "McDonald's", "BOTH")):
    assert objs[title].parent == objs[brand+" • Readout"]
last_spans = [2.]*3
turn, drift, clear = 0., 0., float("inf")
for f in range(1, LAST+1):
    scene.frame_set(f)
    deps = bpy.context.evaluated_depsgraph_get()
    proj = cam.calc_matrix_camera(deps, x=3840, y=2160) @ cam.matrix_world.inverted()
    if f > 1:
        turn = max(turn, degrees(last_rot.rotation_difference(cam.rotation_quaternion).angle))
    last_rot = cam.rotation_quaternion.copy()

    def xy(point):
        p = proj @ Vector((*point, 1))
        assert p.w > 0
        return Vector((1920*(1+p.x/p.w), 1080*(1-p.y/p.w)))

    def visible(point, name):
        ray = Vector(point)-cam.location
        hit, _, _, _, ob, _ = scene.ray_cast(deps, cam.location, ray.normalized(),
                                              distance=ray.length+.015)
        assert hit and ob.name == name, (f, name, ob.name if ob else None, point)

    for i, brand in enumerate(BRANDS):
        tracker = metadata["frames"][f-1]["plates"][brand]
        x = X[i]
        drum_body = objs[brand+" • Readout"]
        assert abs(drum_body.rotation_euler.x-drum(f, i)) < 1e-5
        points = []
        for j, side in enumerate((1, -1)):
            name = brand+(" • Upper" if side > 0 else " • Lower")
            jaw = objs[name]
            wheel = objs[name+" • Pinion"]
            face = objs[name+" • Face"]
            y, theta = travel(f, i, side, gaps[i])
            assert abs(wheel.rotation_euler.z-theta) < 1e-5, (name, f)
            assert abs(jaw.location.y-y) < 1e-5 and face.parent == jaw
            surface = face.matrix_world @ Vector((0, -side*.048, 0))
            assert (surface-Vector((x, -.332, Z+y))).length < 1e-5
            points.append(surface.z)
            tip = xy(face.matrix_world @ Vector((0, -side*.048, .113)))
            drift = max(drift, (tip-Vector(tracker["jaws"][j])).length)
            if f >= 34 or i == 0:
                assert 80 < tip.x < 3760 and 150 < tip.y < 1700
        span = points[0]-points[1]
        assert 0 < span <= last_spans[i]+1e-5, (f, i, span)
        last_spans[i] = span
        if f >= UPPER[i]:
            assert abs(span-PERCENT*gaps[i]) < 1e-5 and span < PERCENT
            slate = objs[brand+" • Slate"]
            coords = [(0, 0), (-1, 1), (1, 1), (1, -1), (-1, -1)]
            for (a, b), target in zip(coords, [tracker["xy"], *tracker["quad"]]):
                point = slate.matrix_world @ Vector((a*PRINT[0]/2, b*PRINT[1]/2, .005))
                pos = xy(point)
                assert 120 < pos.x < 3720 and 1100 < pos.y < 1720
                clear = min(clear, 1820-pos.y)
                drift = max(drift, (pos-Vector(target)).length)
                if f in (UPPER[i], 149, LAST):
                    visible(point, slate.name)
            if f in (UPPER[i], 149, LAST):
                for dx in (-.36, 0., .36):
                    visible((x+dx, -.183, Z), brand+" • Opal")
assert turn < 2.5 and drift < .05, (turn, drift)
print(f"Verified all {LAST} frames, {len(objs)} objects, {dict(zip(BRANDS, gaps))}")
print(f"Projection error {drift:.4f}px, readout clearance {clear:.1f}px, camera step {turn:.3f}°")
if args.labels:
    args.labels.write_text(json.dumps(metadata, separators=(",", ":"))+"\n")
for f in args.test:
    scene.frame_set(f)
    r.filepath = str(path.parent/f"uhd_{f:04d}.png")
    start = perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"UHD {f:04d} {perf_counter()-start:.3f} s")
