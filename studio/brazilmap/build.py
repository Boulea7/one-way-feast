"""Build both plates of the Brazil cut. Run in a fresh background Blender."""

import argparse
import json
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Use --factory-startup -b")
parser = argparse.ArgumentParser()
parser.add_argument("work", type=Path)
parser.add_argument("--preview", type=int, nargs="+", default=[])
parser.add_argument("--scale", type=int, default=30)
parser.add_argument("--samples", type=int, default=6)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
work = args.work.resolve()
plan = json.loads((work / "plan.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Brazil • A third stop"
scene.render.engine = "BLENDER_EEVEE"
scene.frame_start, scene.frame_end = 1, 288
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 100
r.fps = 24
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.compression = 12
r.filepath = "//frames/shot_"
r.use_stamp_filename = False
scene.eevee.taa_render_samples = 16
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("Midnight")
scene.world.color = (0.084, 0.13, 0.19)
scene["cartography"] = (
    "Natural Earth • shaded relief, map units, lakes, roads, rivers, first-order boundaries. Sculptural heights."
)
scene["route_credit"] = "© OpenStreetMap contributors · ODbL 1.0 | See NOTICE.txt"
km = [leg["km"] for leg in plan["detail"]["routes"]]
scene["increment_km"] = km[1] + km[2] - km[0]
assert round(scene["increment_km"], 2) == 161.68


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


national = collection("01 • Brasil")
local = collection("02 • Minas Gerais — São Paulo")
rig = collection("03 • Lights & camera")


def add(name, data, group, parent=None):
    ob = bpy.data.objects.new(name, data)
    group.objects.link(ob)
    ob.parent = parent
    return ob


def node(t, kind, x=0, y=0):
    n = t.nodes.new("ShaderNode" + kind)
    n.location = (x, y)
    return n


def material(name):
    m = bpy.data.materials.new(name)
    t = m.node_tree
    t.nodes.clear()
    out = node(t, "OutputMaterial", 640)
    return m, t, out


def enamel(name, col, metal=0.33, rough=0.29, emission=(0, 0, 0)):
    m, t, out = material(name)
    b = node(t, "BsdfPrincipled", 280)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 0.36
    b.inputs["Emission Color"].default_value = (*emission, 1)
    b.inputs["Emission Strength"].default_value = 1.0
    t.links.new(b.outputs[0], out.inputs[0])
    m.diffuse_color = (*col, 1)
    return m


dark = enamel("Gunmetal", (0.027, 0.063, 0.078), 0.61, 0.29)
bronze = enamel("Antique brass", (0.55, 0.22, 0.037), 0.68, 0.26, (0.048, 0.011, 0.001))
brass = enamel("Bright gold", (1, 0.61, 0.19), 0.44, 0.26, (0.66, 0.28, 0.045))
red = enamel("Chilli lacquer", (0.76, 0.012, 0.001), 0.18, 0.17, (1.1, 0.019, 0.002))
beacon = enamel("Tungsten", (1, 0.49, 0.03), 0.22, 0.19, (4.5, 1.45, 0.15))
ivory = enamel("Porcelain", (0.48, 0.77, 0.73), 0.29, 0.26, (0.24, 0.46, 0.49))
dash = enamel("Silver thread", (0.43, 0.69, 0.67), 0.42, 0.32, (0.28, 0.48, 0.47))
pin_mats = [dark, bronze, brass, red, beacon, ivory, dash]


def cartography(name):
    m, t, out = material(name)
    raw = (work / (name + ".png")).read_bytes()
    im = bpy.data.images.new(name, width=1, height=1)
    im.source = "FILE"
    im.filepath = "//" + name + ".png"
    im.pack(data=raw, data_len=len(raw))
    tex = node(t, "TexImage", -900)
    tex.image = im
    tex.extension = "EXTEND"
    b = node(t, "BsdfPrincipled", -410)
    b.inputs["Roughness"].default_value = 0.53 if name == "shelf" else 0.68
    b.inputs["Specular IOR Level"].default_value = 0.16 if name == "shelf" else 0.1
    b.inputs["Emission Strength"].default_value = 0.38
    t.links.new(tex.outputs[0], b.inputs["Base Color"])
    t.links.new(tex.outputs[0], b.inputs["Emission Color"])
    screen_fade(t, b, out)
    return m


def screen_fade(t, b, out):
    # Fade the cartographic field under the left-hand title independently
    # of camera motion. Geometry still receives shadows and direct light.
    tc = node(t, "TexCoord", -1120, 520)
    sep = node(t, "SeparateXYZ", -895, 520)
    ramp = node(t, "ValToRGB", -646, 520)
    e = ramp.color_ramp.elements
    e[0].position = 0.26
    e[0].color = (0.018, 0.018, 0.018, 1)
    e[1].position = 0.50
    ramp.color_ramp.interpolation = "EASE"
    t.links.new(tc.outputs["Window"], sep.inputs[0])
    t.links.new(sep.outputs["X"], ramp.inputs[0])
    haze = node(t, "Emission", 36, 324)
    haze.inputs["Color"].default_value = (0.0016, 0.0058, 0.013, 1)
    blend = node(t, "MixShader", 342, 152)
    bottom = node(t, "ValToRGB", -646, 825)
    lower = bottom.color_ramp.elements
    lower[0].position = 0.059
    lower[0].color = (0.035, 0.035, 0.035, 1)
    lower[1].position = 0.186
    bottom.color_ramp.interpolation = "EASE"
    multiply = node(t, "Math", -230, 680)
    multiply.operation = "MULTIPLY"
    t.links.new(sep.outputs["Y"], bottom.inputs[0])
    t.links.new(bottom.outputs[0], multiply.inputs[1])
    t.links.new(ramp.outputs[0], multiply.inputs[0])
    t.links.new(multiply.outputs[0], blend.inputs[0])
    t.links.new(haze.outputs[0], blend.inputs[1])
    t.links.new(b.outputs[0], blend.inputs[2])
    t.links.new(blend.outputs[0], out.inputs[0])


def rim_mat(m):
    copy = m.copy()
    t = copy.node_tree
    screen_fade(t, t.nodes.get("Principled BSDF"), t.nodes.get("Material Output"))
    return copy


country_mats = [rim_mat(m) for m in pin_mats]


def filament():
    m, t, out = material("Polished neon")
    geo = node(t, "NewGeometry", -760)
    dot = node(t, "VectorMath", -510)
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (-0.38, -0.43, 0.82)
    t.links.new(geo.outputs["Normal"], dot.inputs[0])
    ramp = node(t, "ValToRGB", -268)
    t.links.new(dot.outputs["Value"], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e.remove(e[1])
    for i, (u, c) in enumerate(
        [
            (0, (1.17, 0.021, 0.003)),
            (0.49, (2.8, 0.118, 0.003)),
            (0.86, (3.6, 0.51, 0.03)),
            (0.973, (5.1, 1.28, 0.23)),
        ]
    ):
        el = e[0] if i == 0 else e.new(u)
        el.position = u
        el.color = (*c, 1)
    glow = node(t, "Emission", 123)
    t.links.new(ramp.outputs[0], glow.inputs[0])
    t.links.new(glow.outputs[0], out.inputs[0])
    return m


def mesh(name, vertices, faces, mats, group, uv=None, smooth=True):
    geo = bpy.data.meshes.new(name)
    geo.vertices.add(len(vertices))
    geo.vertices.foreach_set("co", np.asarray(vertices, "f").ravel())
    loops = np.asarray(faces, "i4").ravel()
    geo.loops.add(len(loops))
    geo.loops.foreach_set("vertex_index", loops)
    geo.polygons.add(len(faces))
    geo.polygons.foreach_set(
        "loop_start", np.arange(0, len(loops), faces.shape[1], dtype="i4")
    )
    geo.polygons.foreach_set("use_smooth", np.full(len(faces), smooth, bool))
    geo.update(calc_edges=True)
    if uv is not None:
        layer = geo.uv_layers.new(name="Lambert azimuthal equal area")
        layer.data.foreach_set("uv", np.asarray(uv, "f")[loops].ravel())
    for mat in mats:
        geo.materials.append(mat)
    return add(name, geo, group)


def curve(name, pts, mat, radius, group, loop=False, parent=None, res=2):
    geo = bpy.data.curves.new(name, "CURVE")
    geo.dimensions = "3D"
    geo.bevel_depth = radius
    geo.bevel_resolution = res
    geo.use_fill_caps = True
    geo.bevel_factor_mapping_end = "SEGMENTS"
    for arr in pts if isinstance(pts, list) else [pts]:
        spline = geo.splines.new("POLY")
        spline.points.add(len(arr) - 1)
        spline.points.foreach_set(
            "co", np.column_stack([arr, np.ones(len(arr))]).astype("f").ravel()
        )
        spline.use_cyclic_u = loop
    geo.materials.append(mat)
    return add(name, geo, group, parent)


def surface(name, group, unit):
    m = np.load(work / (name + ".npy"))[::-1]
    ny, nx = m.shape
    x0, y0, x1, y1 = plan[name]["bounds"]
    y, x = np.mgrid[:ny, :nx].astype("f")
    u, v = (x + 0.5) / nx, (y + 0.5) / ny
    verts = (
        np.stack([x0 + u * (x1 - x0), y0 + v * (y1 - y0), m], 2).reshape(-1, 3) / unit
    )
    uv = np.stack([u, v], 2).reshape(-1, 2)
    i = np.arange(nx * ny, dtype="i4").reshape(ny, nx)[:-1, :-1]
    faces = np.stack([i, i + 1, i + nx + 1, i + nx], 2).reshape(-1, 4)
    mesh(
        "Planalto" if name == "detail" else "Atlantic shelf",
        verts,
        faces,
        [cartography("shelf" if name == "brazil" else "detail")],
        group,
        uv,
    )


def insert():
    model = np.load(work / "insert.npz")
    verts = model["vertices"]
    x0, y0, x1, y1 = plan["brazil"]["bounds"]
    uv = (verts[:, :2] - [x0, y0]) / [x1 - x0, y1 - y0]
    mesh(
        "Brasil • cut relief",
        verts / 100,
        model["faces"],
        [cartography("brazil")],
        national,
        uv,
    )
    rim = model["outline"] / 100
    base = rim.copy()
    base[:, 2] = -0.1
    n = len(rim)
    i = np.arange(n)
    j = (i + 1) % n
    side = rim_mat(bronze)
    mesh(
        "Bronze edge",
        np.vstack([rim, base]),
        np.stack([i, j, j + n, i + n], 1),
        [side],
        national,
    )
    curve("Coast • gilt wire", rim, rim_mat(brass), 0.037, national, True, res=1)
    curve(
        "Coast • etched lower rail",
        rim - [0, 0, 0.38],
        side,
        0.034,
        national,
        True,
        res=1,
    )


surface("brazil", national, 100)
insert()
surface("detail", local, 10)


def keyed(ob, attr, value, frame):
    setattr(ob, attr, value)
    ob.keyframe_insert(attr, frame=frame)


def show(ob, start, stop=288):
    for field in ("hide_render", "hide_viewport"):
        if start > 1:
            keyed(ob, field, True, start - 1)
        keyed(ob, field, False, start)
        if stop < 288:
            keyed(ob, field, False, stop)
            keyed(ob, field, True, stop + 1)


def sun(name, direction, power, color, shadow):
    d = bpy.data.lights.new(name, "SUN")
    d.energy, d.color, d.angle, d.use_shadow = power, color, 0.046, shadow
    ob = add(name, d, rig)
    ob.location = Vector(direction) * 20
    ob.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()


sun("West • warm key", (-0.88, 0.27, 0.51), 4.15, (1, 0.93, 0.81), True)
sun("Ocean • cool fill", (0.68, -0.3, 0.76), 0.78, (0.51, 0.83, 1), False)
cam = add("Dolly • two scales", bpy.data.cameras.new("62 mm"), rig)
scene.camera = cam
cam.data.lens = 62
cam.data.clip_end = 440
widths = {}


def pose(f, centre, width, tilt, yaw):
    angle = radians(yaw)
    elev = radians(tilt)
    direction = Vector((sin(angle) * cos(elev), -cos(angle) * cos(elev), sin(elev)))
    right = Vector((cos(angle), sin(angle), 0))
    focus = width * cam.data.lens / cam.data.sensor_width
    aim = Vector(centre) - right * (0.162 * width)
    if f >= 121:
        aim -= Vector((-sin(angle), cos(angle), 0)) * 2.15
    dof = cam.data.dof
    dof.use_dof = True
    dof.aperture_blades = 7
    keyed(dof, "focus_distance", focus, f)
    keyed(dof, "aperture_fstop", (32 if f < 121 else 17) / width, f)
    keyed(cam, "location", aim + direction * focus, f)
    keyed(cam, "rotation_euler", (-direction).to_track_quat("-Z", "Y").to_euler(), f)
    widths[f] = width


for f in range(1, 121):
    t = (f - 1) / 119
    t = 0.17 * t + 0.83 * t**2.6
    pose(f, (5.2 * t, -1.8 - 5.65 * t, 0.83), 89 - 64 * t, 56 + 7 * t, -4 - 9 * t)
for f in range(121, 289):
    t = (f - 121) / 167
    t = 1 - (1 - t) ** 1.53
    pose(f, (1.5 + 0.6 * t, -1.6, 1), 71 - 6 * t, 44 + 11 * t, -53 - 14 * t)


def lathe(name, profile, group, parent=None, n=48):
    steps = np.arange(n) * 2 * pi / n
    cosine, sine = np.cos(steps), np.sin(steps)
    shell = np.array(
        [np.column_stack([r * cosine, r * sine, np.full(n, z)]) for r, z, m in profile]
    )
    a = np.arange(n * (len(profile) - 1))
    b = a // n * n + (a + 1) % n
    ob = mesh(
        name,
        shell.reshape(-1, 3),
        np.stack((a, b, b + n, a + n), 1),
        country_mats if group == national else pin_mats,
        group,
    )
    ob.data.polygons.foreach_set(
        "material_index", np.repeat([m for r, z, m in profile[:-1]], n).astype("i4")
    )
    ob.parent = parent
    return ob


def circle(z=0, n=128):
    a = np.arange(n) * 2 * pi / n
    return np.column_stack([np.cos(a), np.sin(a), np.full(n, z)])


def point_light(name, parent, group, power, size):
    d = bpy.data.lights.new(name, "POINT")
    d.color = (1, 0.108, 0.018)
    d.energy = power
    d.shadow_soft_size = size
    d.use_shadow = False
    return add(name, d, group, parent)


def pin(entry, index, f0, group, accent=False):
    name = f"{index} • " + entry["city"]
    country = group == national
    stop = 120 if country else 288
    anchor = add(name, None, group)
    anchor["store_id"] = entry["id"]
    center = Vector(entry["point"]) / (100 if country else 10)
    center.z += 0.14 if country else 1.0
    anchor.location = center
    face = 3 if accent else 5
    components = []
    body = lathe(
        "Cabochon • " + name,
        [
            (0.001, -1.89, 0),
            (0.12, -1.89, 1),
            (0.15, -0.74, 1),
            (0.81, -0.53, 0),
            (0.97, -0.4, 1),
            (1, -0.23, 1),
            (0.99, -0.16, 2),
            (0.98, -0.12, 0),
            (0.99, -0.055, 2),
            (0.95, 0.02, 2),
            (0.8, 0.045, 1),
            (0.76, 0.041, face),
            (0.7, 0.19, face),
            (0.55, 0.34, face),
            (0.38, 0.42, face),
            (0.17, 0.46, face),
            (0.001, 0.465, face),
        ],
        group,
        anchor,
    )
    components.append(body)
    if not country:
        components.append(
            lathe(
                "Compass • " + name,
                [
                    (1.13, -0.32, 1),
                    (1.29, -0.32, 1),
                    (1.31, -0.27, 2),
                    (1.29, -0.23, 1),
                    (1.11, -0.23, 0),
                    (1.13, -0.32, 0),
                ],
                group,
                anchor,
            )
        )
        ticks = []
        for i in range(36):
            a = 2 * pi * i / 36
            ticks.append(
                np.array(
                    [
                        [r * cos(a), r * sin(a), -0.255]
                        for r in (1.42, 1.8 if i % 9 == 0 else 1.57)
                    ]
                )
            )
        components.append(
            curve("Graduations • " + name, ticks, brass, 0.021, group, parent=anchor)
        )
    if accent:
        flare = point_light(
            "Red spill • " + name, anchor, group, 9 if country else 246, 0.47
        )
        flare.location.z = 0.44
        components.append(flare)
    for ob in components:
        show(ob, f0, stop)
    for f in range(f0, stop + 1):
        dt = f - f0
        size = 0.00465 * widths[f] if country else (0.81 if accent else 0.63)
        scale = size * (1 + 0.33 * np.exp(-dt / 4.2))
        keyed(anchor, "scale", (scale,) * 3, f)
    for pulse in [f0, 239] if index == "end" else [f0]:
        count = 14 if country else 22
        echo = curve(
            "Echo • " + name,
            circle(),
            country_mats[4] if country else beacon,
            0.04,
            group,
            True,
            anchor,
        )
        show(echo, pulse, min(stop, pulse + count - 1))
        for dt in range(count):
            t = dt / count
            keyed(echo, "scale", (1.64 + 2.25 * (2 * t - t * t),) * 3, pulse + dt)
            keyed(echo.data, "bevel_depth", 0.055 * (1 - t) ** 1.5, pulse + dt)
    return center


for ob in list(national.objects):
    show(ob, 1, 120)
for ob in list(local.objects):
    show(ob, 121)
for i, p in enumerate(plan["brazil"]["stores"]):
    pin(p, i + 1, 4 + i * 3, national, True)
trio = plan["detail"]["trio"]
arrival = 201
centres = {
    k: pin(trio[k], k, arrival if k == "extra" else 121, local, k == "extra")
    for k in trio
}


def arc(leg, a, b, height):
    xy = np.asarray(leg["xy"]) / 10
    s = np.linspace(0, 1, len(xy))
    z = centres[a].z * (1 - s) + centres[b].z * s + 4 * height * s * (1 - s)
    return np.column_stack([xy, z])


legs = plan["detail"]["routes"]
old = arc(legs[0], "start", "end", 0.85)
dashes = curve(
    "Before • 257.98 km", [old[k : k + 6] for k in range(8, 233, 8)], dash, 0.055, local
)
show(dashes, 121)


def draw(name, pts, start, end):
    wire = curve(name, pts, filament(), 0.134, local, res=4)
    show(wire, start + 1)
    comet = lathe(
        "Ember • " + name,
        [(sin(i * pi / 24), -cos(i * pi / 24), 4) for i in range(25)],
        local,
    )
    show(comet, start + 1, end - 1)
    lamp = point_light("Reflection • " + name, comet, local, 680, 0.58)
    show(lamp, start + 1, end - 1)
    for f in range(start, end + 1):
        t = (f - start) / (end - start)
        t -= 0.48 * sin(t * 2 * pi) / (2 * pi)
        keyed(wire.data, "bevel_factor_end", t, f)
        x = t * (len(pts) - 1)
        i = min(int(x), len(pts) - 2)
        keyed(comet, "location", pts[i] + (pts[i + 1] - pts[i]) * (x - i), f)
        keyed(comet, "scale", (0.348,) * 3, f)


draw("A • 248.87 km", arc(legs[1], "start", "extra", 4.12), 155, arrival)
draw("B • 170.79 km", arc(legs[2], "extra", "end", 2.81), arrival + 2, 239)

for f, name in [
    (1, "Brasil"),
    (70, "23"),
    (121, "Two endpoints"),
    (156, "Diversion"),
    (201, "Iguatemi"),
    (239, "Ribeirão Preto"),
]:
    scene.timeline_markers.new(name, frame=f)
tree = bpy.data.node_groups.new("Halation", "CompositorNodeTree")
scene.compositing_node_group = tree
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
layers = tree.nodes.new("CompositorNodeRLayers")
layers.location = (-330, 0)
glare = tree.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Fog Glow"
glare.inputs["Size"].default_value = 0.53
glare.inputs["Strength"].default_value = 0.96
glare.inputs["Threshold"].default_value = 0.93
out = tree.nodes.new("NodeGroupOutput")
out.location = (310, 0)
tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
tree.links.new(glare.outputs["Image"], out.inputs[0])
frames = []
brazil = {
    k: Vector(p["point"]) / 100 + Vector((0, 0, 0.14))
    for k, p in plan["brazil"]["trio"].items()
}
for f in range(1, 289):
    scene.frame_set(f)
    row = {}
    for k, p in (brazil if f < 121 else centres).items():
        x, y, z = world_to_camera_view(scene, cam, p)
        row[k] = [round(3840 * x, 2), round(2160 * (1 - y), 2)]
    frames.append(row)
(work / "labels.json").write_text(json.dumps(frames, indent=2))
for f in (1, 120, 121, 201, 288):
    print(f, frames[f - 1], flush=True)
scene.frame_set(254)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                space.params.directory = b" " * 256
                space.params.directory = b"//"
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(work / "shot.blend"), compress=True)
if args.preview:
    r.resolution_percentage = args.scale
    scene.eevee.taa_render_samples = args.samples
    for f in args.preview:
        scene.frame_set(f)
        r.filepath = str(work / f"test_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
