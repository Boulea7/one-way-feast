"""Offline, read-only checks against the saved film, the edit receipt and the CSVs.

blender -b --factory-startup --disable-autoexec --offline-mode -t 2 --python-exit-code 1 \
    "$A/passage/shot.blend" -P studio/passage/verify.py -- "$A"

This intentionally does not import the builder, course calculator or craft generator.
"""
import argparse
from bisect import bisect_right
import csv
from hashlib import sha256
import json
from math import acos, degrees, pi, sin
from pathlib import Path
import subprocess
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "data"
DATA = ROOT / "revised"
EARTH, R = 6371.0088, 3.16
# Absolute local frames, including both ends of each view.
EDITS = {
    "kfc": {"depart": (1, 44), "pacific": (45, 120), "spin": (121, 258), "arrive": (259, 336)},
    "mcd": {"depart": (337, 368), "pacific": (369, 424), "spin": (425, 552),
            "atlantic": (553, 612), "arrive": (613, 672)},
    "both": {"depart": (673, 732), "pacific": (733, 803), "spin": (804, 973), "arrive": (974, 1056)},
}
LANDINGS = {"kfc": 301, "mcd": 647, "both": 1014}
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("art", type=Path)
args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
art = args.art.resolve()
scene = bpy.context.scene
objects = scene.objects
axis = objects["Ceremonial axis"]
camera = scene.camera
pilot = objects["Air mail / one folded sheet"]
body, = pilot.children
threads = {brand: objects["Thread / "+brand] for brand in EDITS}


def check_scene():
    assert bpy.app.background and bpy.data.filepath and "--disable-autoexec" in sys.argv
    r = scene.render
    assert (scene.frame_start, scene.frame_end, scene.frame_step, r.fps, r.fps_base) == (1, 1056, 1, 24, 1)
    assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (3840, 2160, 100)
    assert (r.engine, r.filepath) == ("BLENDER_EEVEE", "//frames/shot_")
    assert (r.image_settings.file_format, r.image_settings.color_mode,
            r.image_settings.color_depth) == ("PNG", "RGB", "8")
    assert not r.film_transparent and not r.use_border and r.use_motion_blur
    assert 16 <= scene.eevee.taa_render_samples <= 24 and scene.eevee.use_fast_gi
    assert camera.data.type == "PERSP" and camera.data.dof.use_dof
    assert not bpy.data.libraries and not bpy.data.texts and not bpy.utils.blend_paths(packed=False)
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    assert not [o for o in objects if o.type == "FONT" or (o.animation_data and o.animation_data.drivers)]
    expected = {a: key+" • "+name for key, spans in EDITS.items() for name, (a, b) in spans.items()}
    assert {m.frame: m.name for m in scene.timeline_markers} == expected
    atlas = objects["Globe • Natural Earth 1:10m"]
    assert atlas.parent == axis and atlas.data.uv_layers.active and not atlas.hide_render
    for name in ("Cut-paper islands", "Foil edges", "Maritime rim"):
        assert objects[name].parent == axis and not objects[name].hide_render
    assert pilot.parent == axis and body.type == "MESH" and len(body.data.vertices) > 100
    assert body.data.uv_layers.active and len(body.data.materials) >= 4
    textures = {im.name: im for im in bpy.data.images if im.source == "FILE"}
    assert set(textures) == {"lacquer.png", "emboss.png"}, list(textures)
    used = {n.image.name for n in atlas.active_material.node_tree.nodes if n.type == "TEX_IMAGE"}
    assert used == set(textures)
    for name, image in textures.items():
        packed, = image.packed_files
        assert image.packed_file and packed.filepath == image.filepath == "//"+name
        assert tuple(image.size) == (8192, 4096), (name, tuple(image.size))
        source = art/"dispatch"/name
        if source.is_file():
            assert sha256(image.packed_file.data).digest() == sha256(source.read_bytes()).digest(), name
    # Stream the compressed file. Blender path enumeration alone misses UI state.
    prefixes = (b"/Users/", b"/home/", b"/private/", b"/var/folders/", bytes(Path.home()))
    with subprocess.Popen(["zstd", "-qdc", bpy.data.filepath], stdout=subprocess.PIPE) as process:
        tail = b""
        while block := process.stdout.read(1 << 20):
            block = tail + block
            assert not any(prefix in block for prefix in prefixes), "Local path in packed file"
            tail = block[-256:]
        assert process.wait() == 0
    print("UHD, 1056 frames, 13 views, embedded atlas and offline dependencies OK", flush=True)


def rows(file):
    with file.open(newline="", encoding="utf-8-sig") as stream:
        yield from csv.DictReader(stream)


def sites():
    """Resolve corrections independently before joining the three ordered CSVs."""
    fields = ("brand", "country", "lat", "lon")
    registry = {}
    for source in ("stores.csv", "updates/extra.csv", "records/extra.csv"):
        for p in rows(ROOT/source):
            assert p["id"] not in registry, p["id"]
            registry[p["id"]] = tuple(p[k] for k in fields)
    for p in rows(DATA/"remove.csv"):
        registry.pop(p["id"])
    for p in rows(DATA/"extra.csv"):
        assert p["id"] not in registry, p["id"]
        registry[p["id"]] = tuple(p[k] for k in fields)
    return registry


def values(collection, name, size, dtype=np.float32):
    buffer = np.empty(len(collection)*size, dtype=dtype)
    collection.foreach_get(name, buffer)
    return buffer.reshape(-1, size) if size > 1 else buffer


def check_thread(key, u, km, total, is_k):
    """Recover both endpoints of every fillet. Check great circles, height and paint."""
    ob = threads[key]
    mesh = ob.data
    assert ob.parent == axis and np.allclose(np.asarray(ob.matrix_basis), np.eye(4), atol=1e-5)
    assert np.allclose(np.asarray(ob.matrix_parent_inverse), np.eye(4), atol=1e-5)
    steps = np.ceil(km * (410/(pi*EARTH))).astype(np.int64)
    legs = np.repeat(np.arange(len(km)), steps)
    assert ob["leg_count"] == np.count_nonzero(km)
    assert ob["empty_legs"] == np.count_nonzero(km[1:] == 0)
    assert len(mesh.vertices) == 6*len(legs) and len(mesh.polygons) == 2*len(legs)
    slots = values(mesh.polygons, "material_index", 1, np.int32).reshape(-1, 2)
    assert np.all(slots == is_k[legs, None]), (key, "arrival colours")
    loops = values(mesh.loops, "vertex_index", 1, np.int32).reshape(-1, 8)
    assert np.all(loops-6*np.arange(len(legs))[:, None] == [0, 3, 4, 1, 1, 4, 5, 2]), key
    attr = mesh.attributes["progress"]
    assert (attr.domain, attr.data_type) == ("POINT", "FLOAT")
    progress = values(attr.data, "value", 1).reshape(-1, 2, 3)
    vertices = values(mesh.vertices, "co", 3).reshape(-1, 2, 3, 3)
    index = np.arange(len(legs)) - (np.cumsum(steps)-steps)[legs]
    worst = 0.
    for end in (0, 1):
        t = (index+end)/steps[legs]
        a = km[legs]/EARTH
        # Independent spherical interpolation from the store coordinates.
        ray = (u[legs-1]*np.sin((1-t)*a)[:, None] + u[legs]*np.sin(t*a)[:, None])
        ray /= np.linalg.norm(ray, axis=1)[:, None]
        expected = ray*(R+.011+1.16*R*a*t*(1-t))[:, None]
        left, peak, right = vertices[:, end].transpose(1, 0, 2)
        error = np.linalg.norm(.5*(left+right)-expected, axis=1)
        assert error.max() < 2e-5, (key, "track", legs[error.argmax()]+1, error.max())
        worst = max(worst, float(error.max()))
        assert np.all(np.sum((peak-expected)*ray, axis=1) > .001), (key, "raised ridge")
        distance = (1-t)*total[legs-1]+t*total[legs]
        assert np.max(np.abs(progress[:, end]-distance[:, None]/total[-1])) < 2e-7, key
    clocks = []
    for slot, mat in enumerate(mesh.materials):
        rgb = mat.diffuse_color
        assert rgb[0] > .75 and (rgb[1] < .1 if slot else rgb[1] > .25), mat.name
        nodes = mat.node_tree.nodes
        surface = nodes["Principled BSDF"]
        gate, = surface.inputs["Alpha"].links
        node = gate.from_node
        assert node.operation == "GREATER_THAN"
        assert node.inputs[0].links[0].from_node == nodes["Journey"]
        assert node.inputs[1].links[0].from_node.attribute_name == "progress"
        clocks.append(nodes["Journey"].outputs[0])
    assert len(clocks) == 2
    print(f"{key}: {len(legs):,} ribbon spans, {ob['empty_legs']} zero legs, "
          f"max centre error {worst:.2g}", flush=True)
    return clocks


def check_route(key, registry, proof, archive):
    order = DATA/(key+".csv")
    digest = sha256(order.read_bytes()).hexdigest()
    ob = threads[key]
    assert digest == proof["route_sha256"] == archive["route_sha256"] == ob["route_sha256"], key
    ids, arc, sums = [], [], []
    for i, row in enumerate(rows(order), 1):
        assert int(row["seq"]) == i, (key, i)
        ids.append(row["id"])
        arc.append(float(row["leg_km"]))
        sums.append(float(row["total_km"]))
    assert len(ids) == len(set(ids)) == proof["n"] == archive["stops"] == ob["stores"], key
    assert set(ids) == {k for k, p in registry.items() if key == "both" or p[0] == key}, key
    km = np.array(arc)
    total = np.array(sums)
    assert km[0] == total[0] == 0 and np.all(km >= 0)
    assert np.max(np.abs(np.diff(total)-km[1:])) < 1e-5
    for length in (proof["route_ceiling_km"], archive["distance_km"], ob["length_km"]):
        assert abs(float(length)-total[-1]) < 1e-4, (key, length, total[-1])
    lat, lon = np.radians([(float(registry[k][2]), float(registry[k][3])) for k in ids]).T
    u = np.column_stack((np.cos(lat)*np.sin(lon), -np.cos(lat)*np.cos(lon), np.sin(lat)))
    central = 2*np.arcsin(np.linalg.norm(np.diff(u, axis=0), axis=1)/2)
    error = np.abs(EARTH*central-km[1:])
    assert error.max() < 1e-5, (key, "leg distance", error.argmax()+2, error.max())
    is_k = np.array([registry[k][0] == "kfc" for k in ids])
    changes = np.cumsum(np.r_[0, is_k[1:] != is_k[:-1]])
    assert archive["switches"] == changes[-1]
    jumps = {"pacific": int(np.flatnonzero(km > 1000)[0]), "atlantic": int(km.argmax())}

    def point(rec, i):
        assert rec["id"] == ids[i] and int(rec["seq"]) == i+1
        assert tuple(rec[k] for k in ("brand", "country", "lat", "lon")) == registry[ids[i]]

    point(archive["first"], 0)
    point(archive["last"], len(ids)-1)
    for view, field in (("pacific", "first_jump"), ("atlantic", "longest")):
        j = jumps[view]
        a, b, leg = archive[field]
        point(a, j-1)
        point(b, j)
        assert abs(leg-km[j]) < 1e-5
    for index in (0, jumps["pacific"]-1):
        assert 18 < degrees(lat[index]) < 23 and -161 < degrees(lon[index]) < -154
    j = jumps["pacific"]
    if key == "kfc":
        assert registry[ids[j]][1] == "US" and 32 < degrees(lat[j]) < 42 and -125 < degrees(lon[j]) < -114
    else:
        assert registry[ids[j]][1] == "PF" and -18 < degrees(lat[j]) < -17 and -150 < degrees(lon[j]) < -149
    if key == "mcd":
        j = jumps["atlantic"]
        assert (registry[ids[j-1]][1], registry[ids[j]][1]) == ("BR", "ZA")
    assert registry[ids[-1]][1] == ("NZ" if key == "kfc" else "MU")
    for i, title in ((0, "Departure"), (len(ids)-1, "Terminus")):
        pin = objects[title+" / "+key]
        assert pin.parent == axis and pin["store_id"] == ids[i] and pin["rank"] == i+1
        assert (pin.location-Vector(u[i])*(R+.0075)).length < 1e-5
        signal = "square" if is_k[i] else "golden orb"
        assert objects[pin.name+" / "+signal].parent == pin
    clocks = check_thread(key, u, km, total, is_k)
    print(f"{key}: {len(ids):,} stops, {total[-1]:,.3f} km, {changes[-1]:,} changes, "
          f"first jump to #{jumps['pacific']+1}, longest to #{jumps['atlantic']+1}", flush=True)
    return ids, km, total, u, changes, jumps, clocks


def check_frames(key, registry, receipt, route):
    ids, km, total, u, changes, jumps, clocks = route
    spans = EDITS[key]
    start, last = spans["depart"][0], spans["arrive"][1]
    dep, arr = (objects[title+" / "+key] for title in ("Departure", "Terminus"))
    airframe = values(body.data.vertices, "co", 3)
    plane = np.column_stack((airframe, np.ones(len(airframe))))
    clearance = (float("inf"), 0)
    worst_turn, previous_seq, previous_km = 0., 0, 0.
    active_slots = (0, 1) if key == "both" else (int(key == "kfc"),)

    def in_view(point, frame):
        pos = world_to_camera_view(scene, camera, point)
        assert .05 < pos.x < .95 and .05 < pos.y < .95, (frame, "framing", tuple(pos))
        assert camera.data.clip_start < pos.z < camera.data.clip_end, (frame, "clipping")

    for view, (a, b) in spans.items():
        flying = view in jumps
        previous_rot, turn = None, 0.
        if flying:
            j = jumps[view]
            assert receipt[a-2]["seq"] == j and receipt[b-1]["seq"] == j+1, (key, view, j)
            assert abs(receipt[a-2]["distance_km"]-total[j-1]) < 1e-5
            assert abs(receipt[b-1]["distance_km"]-total[j]) < 1e-5
            left, right = Vector(u[j-1]), Vector(u[j])
            normal = left.cross(right).normalized()
            angle = km[j]/EARTH
        for f in range(a, b+1):
            scene.frame_set(f)
            row = receipt[f-1]
            assert (row["frame"], row["local"], row["route"], row["shot"]) == (f, f-start+1, key, view)
            assert abs(row["phase"]-(f-a)/(b-a)) < 1e-6
            distance = row["distance_km"]
            seq = row["seq"]
            assert previous_seq <= seq <= len(ids) and seq >= 1 and previous_km <= distance, f
            previous_seq, previous_km = seq, distance
            assert row["total"] == len(ids) and row["id"] == ids[seq-1], f
            assert row["changes"] == changes[seq-1] and row["brand"] == registry[row["id"]][0], f
            if f == start:
                assert seq == 1 and distance == 0, f
            if f >= LANDINGS[key]:
                assert seq == len(ids) and abs(distance-total[-1]) < 1e-5, f
            else:
                assert seq < len(ids) and total[seq-1]-1e-6 <= distance <= total[seq]+1e-6, f
            # CSV totals have nine decimal places, the edit receipt has six.
            assert bisect_right(total, distance-1e-6) <= seq <= bisect_right(total, distance+1e-6), f
            leg, t = row["leg"]-1, row["progress"]
            assert leg == min(seq, len(ids)-1) and 0 <= t <= 1, f
            assert abs(total[leg-1]+t*km[leg]-distance) < 2e-6+km[leg]*6e-7, f
            assert {k for k, obj in threads.items() if not obj.hide_render} == {key}, f
            assert not threads[key].hide_viewport
            for slot in active_slots:
                value = clocks[slot].default_value
                expected = 1.00001 if seq == len(ids) else distance/total[-1]
                assert abs(value-expected) < 2e-6, (f, key, slot, value, expected)
            assert scene.camera == camera and camera.data.lens > 10 and camera.data.dof.focus_distance > .1
            shutter = scene.render.motion_blur_shutter
            assert (shutter < 1e-5) == (f in (a, b)), (f, shutter)
            rot = axis.rotation_quaternion.copy()
            assert abs(rot.magnitude-1) < 1e-4
            if previous_rot is not None:
                step = 2*degrees(acos(min(1., abs(previous_rot.dot(rot)))))
                worst_turn = max(step, worst_turn)
                turn += step
                assert step < 18, (f, "uncued jump", step)
            previous_rot = rot
            assert body.hide_render == (not flying), (f, "dart visibility")
            if flying:
                assert not body.hide_viewport and min(pilot.scale) > .1
                fraction = min(1., max(0., (distance-total[j-1])/km[j]))
                radial = (left*sin((1-fraction)*angle)+right*sin(fraction*angle)).normalized()
                arc_height = R+.011+1.16*R*angle*fraction*(1-fraction)
                assert (pilot.location.normalized()-radial).length < 1e-4, (f, "flight path")
                assert .03 < pilot.location.length-arc_height < .32, (f, "flight altitude")
                nose = pilot.rotation_quaternion @ Vector((1, 0, 0))
                assert nose.dot(normal.cross(radial)) > .45, (f, "reversed dart")
                in_view(pilot.matrix_world.translation, f)
                local = np.asarray(pilot.matrix_local @ body.matrix_local)
                transformed = plane @ local[:3].T
                gap = float(np.linalg.norm(transformed, axis=1).min()-R)
                clearance = min(clearance, (gap, f))
            elif view == "spin":
                in_view(axis.matrix_world.translation, f)
            else:
                pin = dep if view == "depart" else arr
                in_view(pin.matrix_world @ Vector((0, 0, .265)), f)
                if view == "depart" or f >= LANDINGS[key]+3:
                    assert min(pin.scale) > .4, (f, pin.name)
        assert turn > 1, (key, view, "static camera")
    assert previous_seq == len(ids) and last-start+1 in (336, 384)
    assert clearance[0] > -.025, (key, "dart clips globe", clearance)
    note = " • inspect tip at touchdown" if clearance[0] < 0 else ""
    print(f"{key}: frames {start}–{last}, max camera step {worst_turn:.2f}°, "
          f"minimum dart clearance {clearance[0]:+.5f} at {clearance[1]}{note}", flush=True)


check_scene()
data = json.loads((art/"passage/journey.json").read_text(encoding="utf-8"))
proof = json.loads((DATA/"bounds.json").read_text(encoding="utf-8"))
assert set(data["routes"]) == set(EDITS) and len(data["frames"]) == 1056
registry = sites()
for key in EDITS:
    route = check_route(key, registry, proof[key], data["routes"][key])
    check_frames(key, registry, data["frames"], route)
    del route
print("Verified 44 seconds • three CSV itineraries • four ocean flights • 1056 frames")
