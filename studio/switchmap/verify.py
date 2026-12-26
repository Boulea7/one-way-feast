"""Check the saved shot in Blender, including all camera poses and visible paths."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from solver.path.two_regions import check

result = check(Path("data"))
work = Path(bpy.data.filepath).parent
frames = json.loads((work / "labels.json").read_text())
scene = bpy.context.scene
cam = scene.camera
r = scene.render
assert (scene.frame_start, scene.frame_end, len(frames)) == (1, 336, 336)
assert (r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.fps_base) == (
    3840,
    2160,
    100,
    24,
    1,
)
assert r.filepath == "//frames/shot_" and not bpy.data.libraries
files = [im for im in bpy.data.images if im.source == "FILE"]
assert len(files) == 3 and all(
    im.packed_file and im.filepath.startswith("//") for im in files
)
assert round(scene["min_between_km"], 6) == result["min_between_km"] == 929.687068
objs = scene.objects
surfaces = {n: objs["Relief • " + n] for n in ("USA", "OK", "WI_MI")}
ids = {str(row["seq"]): row["id"] for row in result["stations"]}
groups = {
    k: sorted({str(i) for leg in v["add"] for i in leg})
    for k, v in result["changes"].items()
}
pins = [
    {str(o["seq"]): o for o in objs if "seq" in o and bool(o.parent) == table}
    for table in (False, True)
]
for group in pins:
    assert len(group) == 17 and {k: v["store_id"] for k, v in group.items()} == ids
routes = [ob for ob in objs if "first" in ob]
for region, change in result["changes"].items():
    for op in ("remove", "add"):
        observed = {
            (ob["first"], ob["last"])
            for ob in routes
            if ob.parent.name == region and ob.name.startswith(op)
        }
        assert observed == set(change[op])


def samples(ob):
    return [ob.matrix_world @ p.co.xyz for p in ob.data.splines[0].points]


def piece(wire):
    return wire.parent.name if wire.parent else "USA"


def project(p):
    x, y, z = world_to_camera_view(scene, cam, p)
    assert z > 0.0
    return [round(x * 3840, 2), round((1 - y) * 2160, 2)]


def cast(terrain, p, eye):
    return terrain.ray_cast(
        p - terrain.matrix_world.translation, eye - p, distance=(eye - p).length
    )[0]


rail = objs["Caliper • rail"]
scene.frame_set(193)
paths = {ob: samples(ob) for ob in routes + [rail]}
for ob, line in paths.items():
    is_local = ob != rail
    for k, i in zip(
        ([str(ob["first"]), str(ob["last"])] if is_local else ["1963", "1377"]), [0, -1]
    ):
        assert (pins[is_local][k].matrix_world.translation - line[i]).length < 1e-4
for f in (145, 210, 306):
    scene.frame_set(f)
    # Radial thickness must clear even the closest part of the embossed field.
    for ob, line in paths.items():
        if ob.hide_render:
            continue
        terrain = surfaces[piece(ob)]
        local_points = [p - terrain.matrix_world.translation for p in line]
        clearance = min(
            (terrain.closest_point_on_mesh(p)[1] - p).length for p in local_points
        )
        assert clearance > ob.data.bevel_depth + 0.012, (ob.name, clearance)
        print(
            ob.name,
            "terrain gap",
            round(clearance - ob.data.bevel_depth, 4),
            flush=True,
        )

shots = [[], []]
ray_count = 0
for f, row in enumerate(frames, 1):
    scene.frame_set(f)
    table = f >= 193
    eye = cam.matrix_world.translation
    keys = pins[table]
    assert surfaces["USA"].hide_render == table
    assert surfaces["OK"].hide_render == surfaces["WI_MI"].hide_render != table
    assert row["points"].keys() == keys.keys()
    for key, ob in keys.items():
        p = ob.matrix_world.translation
        expected = project(p)
        assert np.allclose(expected, row["points"][key], atol=0.02)
        region = "OK" if key in groups["OK"] else "WI_MI"
        terrain = surfaces[region if table else "USA"]
        start = (
            193
            if table
            else (21 if region == "OK" else 41) + 2 * groups[region].index(key)
        )
        cap = next(ch for ch in ob.children if ch.name.startswith("Stop • "))
        assert cap.hide_render == (f < start)
        if f >= start:
            assert (
                0.33 * 3840 < expected[0] < 0.98 * 3840
                and 210 < expected[1] < 0.85 * 2160
            )
            assert not cast(terrain, p, eye), (f, key)
            ray_count += 1
    for region, kk in groups.items():
        centre = (
            project(objs[region].matrix_world.translation)
            if table
            else np.mean([row["points"][k] for k in kk], axis=0)
        )
        assert np.allclose(centre, row[region], atol=0.02)
    if not table:
        assert np.allclose(project(paths[rail][200]), row["measure"], atol=0.02)
    for obj, path in paths.items():
        old = obj.name.startswith("remove")
        expected = (
            (73 <= f <= 192)
            if obj == rail
            else ((193 <= f < 240) if old else (241 <= f <= 336))
        )
        assert obj.hide_render != expected, (f, obj.name)
        if not expected:
            continue
        t = obj.data.bevel_factor_end
        if (obj == rail and f >= 144) or (old and f <= 216) or (not old and f >= 280):
            assert t == 1.0
        terrain = surfaces[piece(obj)]
        for pt in path[: int(t * (len(path) - 1)) + 1]:
            assert not cast(terrain, pt, eye), (f, obj.name)
            ray_count += 1
    if table:
        for region in groups:
            plate = objs[region]
            lim = np.array(
                [
                    project(Vector(v) + plate.location)
                    for v in [
                        (10.09 * np.sin(t), 10.09 * np.cos(t), h)
                        for t in np.linspace(0, 2 * np.pi, 64)
                        for h in (0.346, -1.62)
                    ]
                ]
            )
            assert lim[:, 0].min() > 3840 * 0.32 and lim[:, 0].max() < 3840
            assert lim[:, 1].min() > 380 and lim[:, 1].max() < 2160 * 0.85
    shots[table].append([row["points"][k] for k in sorted(keys)])
for coordinates in shots:
    speed = np.diff(coordinates, axis=0)
    d = np.max(np.linalg.norm(speed, axis=2))
    accel = np.max(np.linalg.norm(np.diff(speed, axis=0), axis=2))
    print("Peak px/frame, px/frame²", round(d, 3), round(accel, 3), flush=True)
    assert d < 15 and accel < 0.8
print("Clear terrain sightlines", ray_count, flush=True)


def geometry(ob, dg):
    """World-space, triangulated, evaluated surfaces for rigid hardware and lines."""
    ev = ob.evaluated_get(dg)
    m = ev.to_mesh()
    m.calc_loop_triangles()
    v = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", v)
    t = np.empty(len(m.loop_triangles) * 3, "i4")
    m.loop_triangles.foreach_get("vertices", t)
    ev.to_mesh_clear()
    transform = np.asarray(ob.matrix_world)
    v = v.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
    t = t.reshape(-1, 3)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(1e-12, np.linalg.norm(n, axis=1, keepdims=True))
    tree = BVHTree.FromPolygons(v, t, all_triangles=True, epsilon=0.00025)
    return tree, tri, n


def planar(frame, initial):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    solid = [
        ob
        for ob in objs
        if ob.type in ("MESH", "CURVE")
        and not ob.hide_render
        and not ob.name.startswith("Relief • ")
    ]
    bounds = np.array(
        [
            np.array([ob.matrix_world @ Vector(pt) for pt in ob.bound_box])
            for ob in solid
        ]
    )
    a, b = bounds.min(axis=1), bounds.max(axis=1)
    close = (b[None, :, :] + 0.0005 >= a[:, None, :]).all(axis=2)
    pairs = np.argwhere(np.triu(close & close.T, 1))
    cache = {}
    issues = set()
    for i, j in pairs:
        u, v = solid[i], solid[j]
        if (
            not initial
            and u not in routes
            and v not in routes
            and "Closed circuit" not in v.name
            and "Closed circuit" not in u.name
        ):
            continue
        for ob in (u, v):
            if ob not in cache:
                cache[ob] = geometry(ob, dg)
        t1, A, n1 = cache[u]
        t2, B, n2 = cache[v]
        overlap = t1.overlap(t2)
        if not overlap:
            continue
        aidx, bidx = np.array(overlap).T
        # Only same-facing surfaces cause visible fighting. A stop or screw
        # may intentionally seat its underside against the carrying part.
        parallel = np.einsum("ij,ij->i", n1[aidx], n2[bidx]) > 1 - 1e-7
        for x, y in zip(aidx[parallel], bidx[parallel]):
            if abs((B[y] - A[x, 0]) @ n1[x]).max() > 0.0004:
                continue
            # Separating-axis test discards contacts solely along shared edges.
            axes = np.vstack(
                [np.cross(q - np.roll(q, 1, axis=0), n1[x]) for q in (A[x], B[y])]
            )
            axes /= np.maximum(1e-10, np.linalg.norm(axes, axis=1, keepdims=True))
            m = A[x] @ axes.T
            n = B[y] @ axes.T
            if np.minimum(m.max(0) - n.min(0), n.max(0) - m.min(0)).min() > 0.00005:
                issues.add((u.name, v.name))
                break
    print(
        "Hardware and curve candidates",
        frame,
        len(pairs),
        "coincident faces",
        sorted(issues)[:20],
        flush=True,
    )
    assert not issues


planar(145, True)
planar(203, True)
planar(300, False)

# For unconnected pins and links, use the actual pin and pipe radii. The
# endpoints are intentionally joined at their common sockets.
for frame in (192, 203, 300):
    scene.frame_set(frame)
    active = {
        obj: np.asarray(path) for obj, path in paths.items() if not obj.hide_render
    }
    for ob, line in active.items():
        endpoints = (
            {str(ob["first"]), str(ob["last"])} if ob != rail else {"1963", "1377"}
        )
        for key, pin in pins[frame > 192].items():
            if key not in endpoints:
                gap = np.linalg.norm(
                    line - np.asarray(pin.matrix_world.translation), axis=1
                ).min()
                assert gap > ob.data.bevel_depth + pin.scale.x, (key, ob.name, gap)
        for other, path in active.items():
            if (
                ob == other
                or ob == rail
                or {str(other["first"]), str(other["last"])} & endpoints
            ):
                continue
            gap = np.linalg.norm(line[:, None, :] - path[None, :, :], axis=2).min()
            assert gap > ob.data.bevel_depth + other.data.bevel_depth
print("OK • 336 frames, 17 points, nine old links and nine new links", flush=True)
