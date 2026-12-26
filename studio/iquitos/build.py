"""Build a geographic approach and a river journey. Run in a fresh background Blender."""

import argparse
import json
import random
import sys
from math import cos, pi, radians, sin, tau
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
scene.name = "Iquitos • Beyond the road"
scene.render.engine = "BLENDER_EEVEE"
scene.frame_start, scene.frame_end = 1, 384
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 100
r.fps = 24
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.compression = 12
r.filepath = "//frames/shot_"
r.use_stamp_filename = False
scene.eevee.taa_render_samples = 12
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("Midnight")
scene.world.color = (0.084, 0.13, 0.19)
scene["cartography"] = (
    "Natural Earth • shaded relief, map units, lakes, rivers, first-order boundaries. Sculptural heights."
)
scene["route_credit"] = "© OpenStreetMap contributors · ODbL 1.0 | See NOTICE.txt"

scene["min_between_km"] = plan["km"]


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


national = collection("01 • Peru")
local = collection("02 • River")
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
    b.inputs["Roughness"].default_value = 0.53 if name == "Peru" else 0.68
    b.inputs["Specular IOR Level"].default_value = 0.16 if name == "Peru" else 0.1
    b.inputs["Emission Strength"].default_value = 0.39 if name == "Peru" else 0.27
    t.links.new(tex.outputs[0], b.inputs["Base Color"])
    t.links.new(tex.outputs[0], b.inputs["Emission Color"])
    if name == "Peru":
        horizon(t, b, out)
    else:
        t.links.new(b.outputs[0], out.inputs[0])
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
    lower[0].position = 0.10
    lower[0].color = (0.035, 0.035, 0.035, 1)
    lower[1].position = 0.22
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


def keyed(ob, attr, value, frame):
    setattr(ob, attr, value)
    ob.keyframe_insert(attr, frame=frame)


def show(ob, start, stop=384):
    for field in ("hide_render", "hide_viewport"):
        if start > 1:
            keyed(ob, field, True, start - 1)
        keyed(ob, field, False, start)
        if stop < 384:
            keyed(ob, field, False, stop)
            keyed(ob, field, True, stop + 1)


def sun(name, direction, power, color, shadow):
    d = bpy.data.lights.new(name, "SUN")
    d.energy, d.color, d.angle, d.use_shadow = power, color, 0.046, shadow
    ob = add(name, d, rig)
    ob.location = Vector(direction) * 20
    ob.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    return ob


keylight = sun("West • warm key", (-0.88, 0.35, 0.60), 3.75, (1, 0.93, 0.81), True)
fill = sun("Ocean • cool fill", (0.68, -0.3, 0.76), 0.78, (0.51, 0.83, 1), False)
cam = add("Dolly • two scales", bpy.data.cameras.new("54–68 mm"), rig)
scene.camera = cam
cam.data.lens = 62
cam.data.clip_end = 530
widths = {}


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
        pin_mats,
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


midnight = enamel(
    "Deep blue enamel", (0.008, 0.024, 0.044), 0.46, 0.33, (0.002, 0.005, 0.011)
)
satin = enamel("Satin bronze", (0.62, 0.36, 0.112), 0.72, 0.3, (0.055, 0.026, 0.006))
silver = enamel("Blued steel", (0.18, 0.28, 0.34), 0.7, 0.28, (0.015, 0.032, 0.05))
cyan = enamel("Blue cabochon", (0.02, 0.53, 0.67), 0.25, 0.21, (0.01, 0.71, 0.91))
ink = enamel("Velvet", (0.005, 0.011, 0.023), 0.05, 0.68, (0.001, 0.003, 0.011))
pin_mats.extend([midnight, satin, silver, cyan, ink])


def horizon(t, b, out):
    # Atmospheric limb on the spherical surface.
    geo = node(t, "NewGeometry", -1020, -665)
    dot = node(t, "VectorMath", -774, -665)
    dot.operation = "DOT_PRODUCT"
    t.links.new(geo.outputs["Incoming"], dot.inputs[0])
    # Radial normals keep the atmospheric veil continuous above the ridges.
    sphere = node(t, "VectorMath", -1340, -870)
    sphere.operation = "ADD"
    sphere.inputs[1].default_value = (0, 0, 63.710088)
    normal = node(t, "VectorMath", -1060, -920)
    normal.operation = "NORMALIZE"
    t.links.new(geo.outputs["Position"], sphere.inputs[0])
    t.links.new(sphere.outputs[0], normal.inputs[0])
    t.links.new(normal.outputs[0], dot.inputs[1])
    ramp = node(t, "ValToRGB", -532, -712)
    e = ramp.color_ramp.elements
    e[0].color = (1, 1, 1, 1)
    e[1].color = (0, 0, 0, 1)
    e[1].position = 0.24
    t.links.new(dot.outputs["Value"], ramp.inputs[0])
    sky = node(t, "Emission", -140, -620)
    sky.inputs["Color"].default_value = (0.035, 0.242, 0.52, 1)
    mix = node(t, "MixShader", 75, -250)
    t.links.new(ramp.outputs[0], mix.inputs[0])
    t.links.new(b.outputs[0], mix.inputs[1])
    t.links.new(sky.outputs[0], mix.inputs[2])
    screen_fade(t, mix, out)


def night():

    t = scene.world.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputWorld")
    out.location = (620, 0)
    tc = node(t, "TexCoord", -820)
    field = node(t, "TexVoronoi", -558)
    field.inputs["Scale"].default_value = 166.0
    t.links.new(tc.outputs["Normal"], field.inputs[0])
    ramp = node(t, "ValToRGB", -278)
    e = ramp.color_ramp.elements
    e[0].color = (0.28, 0.43, 0.71, 1)
    e[1].position = 0.065
    e[1].color = (0.0015, 0.005, 0.014, 1)
    t.links.new(field.outputs["Distance"], ramp.inputs[0])
    background = node(t, "Background", 124)
    t.links.new(ramp.outputs[0], background.inputs[0])
    t.links.new(background.outputs[0], out.inputs[0])


night()


def pose(f, width, elevation, spin, lens, dx, dy, height):
    a, e = radians(spin), radians(elevation)
    right = Vector((cos(a), sin(a), 0))
    north = Vector((-sin(a), cos(a), 0))
    direction = -north * cos(e) + Vector((0, 0, sin(e)))
    focus = width * lens / cam.data.sensor_width
    aim = Vector((0, 0, height)) - right * dx * width - north * dy * width
    keyed(cam.data, "lens", lens, f)
    keyed(cam, "location", aim + direction * focus, f)
    keyed(cam, "rotation_euler", (-direction).to_track_quat("-Z", "Y").to_euler(), f)
    dof = cam.data.dof
    dof.use_dof = True
    dof.aperture_blades = 7
    keyed(dof, "focus_distance", focus, f)
    keyed(dof, "aperture_fstop", (47 if f < 145 else 28) / width, f)
    widths[f] = width


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def relief(name, parent=None):
    verts = np.load(work / (name + ".npy"))
    ny, nx = verts.shape[:2]
    y, x = np.mgrid[:ny, :nx].astype("f")
    uv = np.stack([x / (nx - 1), y / (ny - 1)], 2).reshape(-1, 2)
    i = np.arange(nx * ny, dtype="i4").reshape(ny, nx)[:-1, :-1]
    poly = np.stack([i, i + 1, i + nx + 1, i + nx], -1).reshape(-1, 4)
    body = mesh(
        "Relief • " + name,
        verts.reshape(-1, 3),
        poly,
        [cartography(name)],
        national if name == "Peru" else local,
        uv,
    )
    body.parent = parent
    return body


def pulse(name, parent, group, frame, start, finish, duration, mat, thickness):
    echo = curve(name, circle(), mat, thickness, group, True, parent)
    show(echo, frame, frame + duration - 1)
    for i in range(duration):
        t = i / duration
        keyed(
            echo, "scale", (start + (finish - start) * (2 * t - t * t),) * 3, frame + i
        )
        keyed(echo.data, "bevel_depth", thickness * (1 - t) ** 1.4, frame + i)


show(keylight, 1, 144)
show(fill, 1, 144)
show(relief("Peru"), 1, 144)
for f in range(1, 145):
    t = (f - 1) / 143
    dolly = 1 - (1 - t) ** 3.5
    pose(
        f,
        70 - 53 * dolly - 4.5 * t,
        48.0 + 9 * dolly,
        5 + 28 * dolly + 7 * t,
        52 + 5 * t,
        0.15,
        0.029,
        0.38,
    )


def landmark(key, index):
    anchor = add(key, None, national)
    anchor["store_id"] = plan["ids"][index]
    anchor.location = plan["Peru"]["points"][key]
    sign = 3 if index else 5
    pin = lathe(
        "Lamp • " + key,
        [
            (0.001, -4, 0),
            (0.15, -4, 8),
            (0.14, -0.58, 1),
            (0.79, -0.44, 7),
            (1, -0.24, 2),
            (0.99, -0.11, 7),
            (0.94, 0.02, 2),
            (0.8, 0.057, 1),
            (0.76, 0.061, sign),
            (0.68, 0.26, sign),
            (0.46, 0.418, sign),
            (0.16, 0.46, sign),
            (0.001, 0.478, sign),
        ],
        national,
        anchor,
    )
    start = 38 if index else 23
    show(pin, start, 144)
    ring = curve(
        "Compass • " + key, circle() * 1.46, brass, 0.045, national, True, anchor
    )
    show(ring, start, 144)
    pulse("Locate • " + key, anchor, national, start, 1.8, 3.8, 22, beacon, 0.085)
    for f in range(start, 145):
        radius = min(0.29, widths[f] * 0.0068) * (1 + 0.35 * np.exp(-(f - start) / 4))
        keyed(anchor, "scale", (radius,) * 3, f)
    return anchor


lamps = {k: landmark(k, i) for i, k in enumerate(plan["pair"])}
path = np.array(plan["Peru"]["measure"])
t = np.linspace(0, 1, len(path))
path[:, 2] += 2.45 * t * (1 - t)
for n in range(12, 389, 13):
    segment = curve(f"Separation • {n}", path[n : n + 9], brass, 0.0175, national)
    show(
        segment, next(f for f in range(49, 104) if ease((f - 49) / 54) >= n / 400), 144
    )
pulse("Arrival", lamps["Iquitos"], national, 103, 1.9, 4.4, 22, beacon, 0.083)

# The following mesh helpers are adapted from studio/nighttrain.
rng = random.Random(533)
group = local


def item(name, data=None, loc=(0, 0, 0), parent=None):
    ob = add(name, data, group, parent)
    ob.location = loc
    return ob


def rgb(hexcode):
    def channel(pair):
        x = int(pair, 16) / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return tuple(channel(hexcode[k : k + 2]) for k in (0, 2, 4))


def paint(name, color, rough=0.4, metal=0, emit=0, grain=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(color), 1)
    nt = mat.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = mat.diffuse_color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = mat.diffuse_color
        p.inputs["Emission Strength"].default_value = emit
    if grain:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.location = (-970, 0)
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.location = (-720, 0)
        n.inputs["Scale"].default_value = grain
        n.inputs["Detail"].default_value = 2
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-430, 0)
        bump.inputs["Strength"].default_value = 0.19
        bump.inputs["Distance"].default_value = 0.14 / grain
        nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return mat


# One mesh per editable physical assembly, with separate material slots.
class Parts:
    def __init__(self):
        self.v, self.f, self.indices, self.mats = [], [], [], []

    def face(self, ids, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        self.f.append(tuple(ids))
        self.indices.append(self.mats.index(mat))

    def lathe(self, levels, mats, caps=True):
        a = len(self.v)
        n = len(levels[0])
        if caps:
            self.face(reversed(range(a, a + n)), mats[0])
        for level, ring in enumerate(levels):
            self.v.extend(ring)
            if level:
                for i in range(n):
                    j = (i + 1) % n
                    self.face((a + i, a + j, a + n + j, a + n + i), mats[level - 1])
                a += n
        if caps:
            self.face(range(a, a + n), mats[-1])

    def box(self, mat, xyz, size, angle=0):
        x, y, z = xyz
        u, v, w = (s / 2 for s in size)
        self.lathe(
            [
                [
                    (
                        x + a * cos(angle) - b * sin(angle),
                        y + a * sin(angle) + b * cos(angle),
                        z + h,
                    )
                    for a, b in [(-u, -v), (u, -v), (u, v), (-u, v)]
                ]
                for h in (-w, w)
            ],
            [mat],
        )

    def rod(self, mat, p, q, r, r2=None, n=10):
        a, b = Vector(p), Vector(q)
        ax = (b - a).normalized()
        cross = (0, 0, 1) if abs(ax.z) < 0.9 else (0, 1, 0)
        u = Vector(cross).cross(ax).normalized()
        v = ax.cross(u)
        ring = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n)]
        self.lathe(
            [
                [c + d * s for d in ring]
                for c, s in [(a, r), (b, r if r2 is None else r2)]
            ],
            [mat],
        )

    def pole(self, mat, xy, z1, z2, r, r2=None, n=10):
        self.rod(mat, (*xy, z1), (*xy, z2), r, r2, n)

    def rock(self, mat, xyz, size):
        x, y, z = xyz
        rx, ry, rz = size
        levels = []
        a = rng.random() * tau
        for h, scale in [(-0.65, 0.7), (0, 1), (0.58, 0.77), (0.89, 0.34)]:
            a += 0.24
            levels.append(
                [
                    (
                        x + rx * scale * cos(a + i * tau / 7),
                        y + ry * scale * sin(a + i * tau / 7),
                        z + rz * h,
                    )
                    for i in range(7)
                ]
            )
        self.lathe(levels, [mat] * 3)

    def finish(self, name, bevel=0, parent=None, loc=(0, 0, 0), segments=2):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.update()
        ob = item(name, mesh, loc, parent)
        if bevel:
            b = ob.modifiers.new("Edge glints", "BEVEL")
            b.segments = segments
            b.width = bevel
            b.use_clamp_overlap = False
            b.harden_normals = True
            b.angle_limit = 0.62
            ob.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        return ob


class Kit(Parts):
    def ball(self, mat, xyz, scale, n=16):
        x, y, z = xyz
        a, b, c = scale
        levels = []
        for i in range(9):
            angle = pi * 0.49 * (i / 4 - 1)
            levels.append(
                [
                    (
                        x + a * cos(angle) * cos(tau * j / n),
                        y + b * cos(angle) * sin(tau * j / n),
                        z + c * sin(angle),
                    )
                    for j in range(n)
                ]
            )
        self.lathe(levels, [mat] * 8)

    def profile(self, mat, xyz, profile, n=32):
        x, y, z = xyz
        self.lathe(
            [
                [
                    (x + r * cos(tau * j / n), y + r * sin(tau * j / n), z + h)
                    for j in range(n)
                ]
                for h, r in profile
            ],
            [mat] * (len(profile) - 1),
        )

    def rounded(self, mat, xyz, size, r):
        x, y, z = xyz
        w, d, h = size
        outline = []
        for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(9):
                a = pi / 2 * (i + j / 8)
                outline.append(
                    (
                        x + sx * (w / 2 - r) + r * cos(a),
                        y + sy * (d / 2 - r) + r * sin(a),
                    )
                )
        self.lathe(
            [[(u, v, t) for u, v in outline] for t in (z - h / 2, z + h / 2)], [mat]
        )


def fog(mat):
    # Shift the depth interval with the descending camera so the canopy stays legible.
    tree = mat.node_tree
    m = tree.nodes.get("BsdfPrincipled") or tree.nodes.get("Principled BSDF")
    out = tree.nodes.get("Material Output")
    out.location = (860, 0)
    cam_info = node(tree, "CameraData", -690, 480)
    depth = node(tree, "MapRange", -432, 495)
    depth.interpolation_type = "SMOOTHSTEP"
    for f, a, b in [
        (145, 89, 240),
        (205, 54, 177),
        (264, 22, 106),
        (265, 12, 96),
        (384, 12, 96),
    ]:
        for i, val in ((1, a), (2, b)):
            keyed(depth.inputs[i], "default_value", val, f)
    haze = node(tree, "Emission", 63, 484)
    haze.inputs["Color"].default_value = (*rgb("FFC284"), 1)
    mix = node(tree, "MixShader", 575, 200)
    tree.links.new(cam_info.outputs["View Distance"], depth.inputs[0])
    tree.links.new(depth.outputs[0], mix.inputs[0])
    tree.links.new(m.outputs[0], mix.inputs[1])
    tree.links.new(haze.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs[0])
    return mat


def pigment(name, value, rough=0.56, metal=0.02, emit=0.12):
    mat = paint(name, value, rough, metal, emit)
    mat.node_tree.nodes.get("Principled BSDF").inputs[
        "Specular IOR Level"
    ].default_value = 0.17
    return fog(mat)


def palette(label, values, emit=0.158):
    return [pigment(label + " • " + c, c, emit=emit) for c in values.split()]


leaf = palette(
    "Canopy", "084B45 116852 3D7A42 679843 296E44 477D38 1E5943 889B42 9DAC43"
)
bank = palette("Alluvium", "2D5140 50672B 9B713C D7AA69")
wood = palette("Timber", "392733 734235 9D5740 B77349")
stucco = palette("Riverside", "F6DBAC F6BB69 D66140 9CCCB7 6CACB0 EFE2BF C4885F", 0.30)
tile = palette("Clay", "923938 D9623B AF4932 DF8B42 40647B 30645D", 0.25)
teal = pigment("Petrol enamel", "126575", 0.25, 0.38, 0.19)
mid = pigment("Ultramarine", "132F48", 0.29, 0.21, 0.12)
glass = pigment("Cabin glass", "1A4759", 0.17, 0.52, 0.24)
copper = pigment("Brass", "F0AE44", 0.27, 0.57, 0.18)
linen = pigment("Ivory", "FFF1CF", 0.39, 0.05, 0.36)
scarlet = pigment("Signal red", "D63522", 0.27, 0.15, 0.33)
lit = pigment("Warm windows", "FFAF51", 0.31, 0.18, 1.8)
pale = pigment("Mist", "FFD793", 0.54, 0.08, 0.65)
shade = pigment("Near black", "142638")
land = np.load(work / "river.npy")


def ground(x, y):
    j = min(949, max(0, round((x + 105) * 5)))
    i = min(949, max(0, round((y + 98) * 5)))
    return tuple(land[i, j, 2:])


def riverbed():
    points = land[:, :, :3]
    edge = land[:-1, :-1, 3]
    i = np.arange(950**2, dtype="i4").reshape(950, 950)[:-1, :-1]
    visible = edge > -0.56
    i = i[visible]
    faces = np.stack([i, i + 1, i + 951, i + 950], 1)
    ob = mesh("Forest floor", points.reshape(-1, 3), faces, bank, group)
    mats = np.select([edge < 0.19, edge < 0.62, edge < 1.3], [3, 2, 1], default=0)
    ob.data.polygons.foreach_set("material_index", mats[visible].astype("i4"))


forest = collection("03 • Canopy")
settlement = collection("04 • Port of Iquitos")
fleet = collection("05 • Riverboats")
flight = collection("06 • Aviators")
stage = collection("07 • Dawn")
group = forest
riverbed()


def palm(p, x, y, z, h):
    lean = rng.random() * tau

    def trunk(t):
        u = 0.155 * h * t * t
        return Vector((x + u * cos(lean), y + u * sin(lean), z + t * h))

    for j in range(5):
        p.rod(
            wood[1 + (j % 2)],
            trunk(j / 5),
            trunk((j + 1) / 5),
            (0.036 - 0.003 * j) * h,
            (0.033 - 0.003 * j) * h,
            6,
        )
    root = trunk(1)
    for j in range(10):
        a = j * 2.4 + lean
        u = Vector((cos(a), sin(a), 0))
        v = Vector((-sin(a), cos(a), 0))
        drop = rng.uniform(0.07, 0.49)
        tip = rng.uniform(0.36, 0.60) * h
        frond = leaf[rng.choice([1, 2, 4, 5, 7, 8])]
        start = len(p.v)
        for k in range(9):
            t = k / 8
            mid = (
                root + u * t * tip + Vector((0, 0, h * (0.42 * t - drop * 1.8 * t * t)))
            )
            width = (
                h * 0.084 * (0.28 + 0.72 * sin(pi * t) ** 0.74) * (1 if k % 2 else 0.77)
            )
            if k == 8:
                width = h * 0.002
            p.v.extend(
                [
                    mid - v * width - Vector((0, 0, width * 0.75)),
                    mid,
                    mid + v * width - Vector((0, 0, width * 0.75)),
                ]
            )
            if k:
                i = start + 3 * k
                for q in [i, i + 1]:
                    p.face(
                        (q - 3, q, q + 1, q - 2), frond if q == i else leaf[(j % 4) + 1]
                    )
    for j in range(3):
        p.rock(
            wood[0],
            root + Vector((0.08 * h * cos(j * 2), 0.08 * h * sin(j * 2), -0.07 * h)),
            (0.045 * h,) * 3,
        )


def town_zone(x, y):
    return ((x - 19) / 13) ** 2 + ((y - 5) / 19) ** 2 < 1


def forest_belt():
    p = Kit()
    batch = 0
    for y in np.arange(-70, 89, 2.15):
        for x in np.arange(-98, 79, 2.16):
            u, v = x + rng.uniform(-0.95, 0.95), y + rng.uniform(-0.92, 0.92)
            z, d = ground(u, v)
            if d < 0.28 or town_zone(u, v):
                continue
            radius = rng.uniform(1.17, 2.18)
            h = radius * rng.uniform(0.98, 1.79)
            if d < 1.3:
                radius *= 0.69
                h *= 0.72
            p.pole(wood[0], (u, v), z - 0.28, z + h, 0.18, 0.09, 5)
            c = rng.choice([0, 1, 2, 3, 4, 5, 6])
            p.rock(leaf[c], (u, v, z + h), (radius, radius * 0.94, radius * 0.81))
            if abs(u) < 45 and v < 45:
                for a in (rng.random() * tau, rng.random() * tau):
                    rr = radius * 0.67
                    p.rock(
                        leaf[min(c + rng.randrange(3), 8)],
                        (u + rr * cos(a), v + rr * sin(a), z + h + 0.28),
                        (rr, rr, rr * 0.84),
                    )
            if len(p.f) > 38000:
                batch += 1
                p.finish(f"Rainforest • {batch}")
                p = Kit()
    if p.f:
        p.finish("Rainforest • edge")
    p = Kit()
    for _ in range(3700):
        x, y = rng.uniform(-32, 38), rng.uniform(-42, 34)
        z, d = ground(x, y)
        if 0.05 < d < 2.4 and not town_zone(x, y):
            if rng.random() < 0.35:
                palm(p, x, y, z - 0.16, rng.uniform(1.12, 3.87))
            else:
                p.rock(rng.choice(leaf), (x, y, z + 0.26), (0.66, 0.66, 0.61))
        if len(p.f) > 34000:
            p.finish("Palms")
            p = Kit()
    if p.f:
        p.finish("Understory")


forest_belt()


def understory():
    # A broken line of riverbank plants hides the stepped edge of the canopy.
    p = Kit()
    floral = random.Random(291)
    for j in range(3700):
        y = rng.uniform(-17, 19)
        x = rng.uniform(-14, -2)
        z, d = ground(x, y)
        if -0.28 < d < 0.7:
            rr = rng.uniform(0.079, 0.26)
            p.rock(rng.choice(bank), (x, y, z + 0.008), (rr, rr * 0.76, rr * 0.57))
        if d < -0.2 or d > 1.17:
            continue
        size = rng.uniform(0.25, 0.94)
        for _ in range(8):
            a = rng.random() * tau
            u = Vector((cos(a), sin(a), 0))
            v = Vector((-sin(a), cos(a), 0))
            root = Vector((x, y, z - 0.078))
            reach = size * rng.uniform(0.37, 0.76)
            rise = size * rng.uniform(0.39, 0.82)
            i = len(p.v)
            for k in range(5):
                t = k / 4
                pos = (
                    root
                    + u * (reach * t * t)
                    + Vector((0, 0, rise * (1.28 * t - 0.54 * t * t)))
                )
                w = sin(t * pi) * size * 0.079
                p.v.extend([pos - v * w, pos + Vector((0, 0, w * 0.7)), pos + v * w])
                if k:
                    i += 3
                    p.face((i - 3, i, i + 1, i - 2), leaf[4])
                    p.face((i - 2, i + 1, i + 2, i - 1), leaf[7])
        if j % 4 == 0:
            tip = Vector((x, y, z + floral.uniform(0.39, 0.81)))
            p.rod(leaf[1], (x, y, z - 0.07), tip, 0.012, 0.008, 5)
            for n in range(6):
                a = 2.4 * n
                c = tip - Vector((0, 0, n * 0.044))
                p.rod(
                    scarlet if n % 3 else copper,
                    c,
                    c + Vector((0.078 * cos(a), 0.078 * sin(a), 0.098)),
                    0.034,
                    0.006,
                    6,
                )
    p.finish("Heliconia • riparian leaves")


understory()

group = settlement


def roof(p, x, y, z, w, d, h, color):
    i = len(p.v)
    p.v.extend(
        [
            (x - w, y - d, z),
            (x + w, y - d, z),
            (x + w, y + d, z),
            (x - w, y + d, z),
            (x - w * 0.66, y, z + h),
            (x + w * 0.66, y, z + h),
        ]
    )
    for face in [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]:
        p.face([i + k for k in face], color)


def house(p, x, y, w, d, h, z):
    p.box(rng.choice(stucco), (x, y, z + h * 0.5), (w, d, h))
    p.box(linen, (x, y, z + h - 0.055), (w + 0.06, d + 0.06, 0.075))
    roof(p, x, y, z + h, w * 0.56, d * 0.59, 0.26, rng.choice(tile))
    for side in (-1, 1):
        for i in (-1, 1):
            p.box(
                lit if rng.random() < 0.13 else mid,
                (x + side * w * 0.501, y + i * d * 0.26, z + h * 0.62),
                (0.03, 0.23, 0.31),
            )
            p.box(
                lit if rng.random() < 0.16 else shade,
                (x + i * w * 0.28, y + side * d * 0.501, z + h * 0.62),
                (0.21, 0.03, 0.33),
            )
    p.box(wood[1], (x, y - d * 0.505, z + 0.32), (0.24, 0.03, 0.64))


def city():
    p = Kit()
    for i in range(14):
        for j in range(17):
            x = 7.22 + i * 1.94
            y = -12.1 + j * 2.05
            z, d = ground(x, y)
            if not town_zone(x, y) or d < 1.4 or (10 < x < 17 and -5 < y < 4):
                continue
            h = rng.uniform(0.74, 1.56)
            if i % 4 == 0:
                h *= 1.42
            house(p, x, y, rng.uniform(1.28, 1.65), rng.uniform(1.4, 1.86), h, z - 0.11)
            if rng.random() < 0.28:
                palm(p, x + 0.89, y - 0.93, z - 0.11, rng.uniform(1.6, 3.2))
    p.finish("Iquitos • painted roofs")
    p = Kit()
    p.box(stucco[0], (14.3, 0.4, 1.53), (3.5, 4.2, 2.3))
    roof(p, 14.3, 0.4, 2.65, 1.9, 2.25, 0.68, tile[0])
    for x in (12.84, 15.76):
        p.box(stucco[1], (x, -1.7, 2.3), (1, 1, 3.84))
        for h in [2.58, 3.14, 4.2]:
            p.box(linen, (x, -1.7, h), (1.12, 1.12, 0.108))
        for i in (-1, 1):
            p.box(mid, (x + i * 0.505, -1.7, 3.67), (0.04, 0.44, 0.71))
            p.box(mid, (x, -1.7 + i * 0.505, 3.67), (0.44, 0.04, 0.71))
        p.pole(teal, (x, -1.7), 4.2, 5.41, 0.72, 0.078, 6)
        p.pole(copper, (x, -1.7), 5.36, 5.87, 0.04)
        p.rod(copper, (x - 0.16, -1.7, 5.72), (x + 0.16, -1.7, 5.72), 0.036)
    p.box(wood[0], (14.3, -1.72, 1.17), (0.76, 0.069, 1.47))
    p.finish("Plaza • bell towers")
    p = Kit()
    for j in range(19):
        y = -13 + j * 1.3
        x = np.flatnonzero(land[round((y + 98) * 5), 525:, 3] > 0.1)[0] / 5 - 0.59
        for dx in [-0.48, 0.48]:
            for dy in [-0.51, 0.51]:
                p.pole(wood[1], (x + dx, y + dy), -0.25, 0.87, 0.05)
        p.box(wood[3], (x, y, 0.73), (1.48, 1.26, 0.13))
        house(p, x, y, 1.1, 1.08, 0.78, 0.78)
    for y in (-11.6, -6.74, -1.16, 4.16, 9.9):
        for i in range(24):
            x = 5.9 + 0.174 * i
            p.box(wood[2 + i % 2], (x, y, 0.383), (0.17, 0.79, 0.094))
            if i % 5 == 0:
                for k in [-0.37, 0.37]:
                    p.pole(wood[0], (x, y + k), -0.21, 0.63, 0.069)
        for h in [-1, 1]:
            p.pole(copper, (6.12, y + h * 0.31), 0.53, 1.22, 0.025)
            p.ball(lit, (6.12, y + h * 0.31, 1.24), (0.066, 0.066, 0.144), 8)
    p.finish("Stilt houses and docks")
    p = Kit()
    for x, y in [
        (10.5, -5.4),
        (11.2, -3.9),
        (11.3, -2),
        (10.84, 0.6),
        (11.5, 2.2),
        (10.7, 4.2),
        (10.64, 5.5),
        (10.54, 7.2),
        (11, 8.8),
        (10.98, 9.3),
    ]:
        palm(p, x, y, 0.27, rng.uniform(2.65, 4.4))
    p.finish("Palms • waterfront")


city()

group = fleet


def hull(p, levels, mats):
    rings = []
    for z, w, l in levels:
        rings.append(
            [
                (x * w, y * l, z)
                for x, y in [
                    (-0.22, -1),
                    (0.22, -1),
                    (0.68, -0.85),
                    (1, -0.55),
                    (1, 0.78),
                    (0.81, 0.95),
                    (-0.81, 0.95),
                    (-1, 0.78),
                    (-1, -0.55),
                    (-0.68, -0.85),
                ]
            ]
        )
    p.lathe(rings, mats)


def steamer():
    root = item("Amazonas • passenger launch")
    p = Kit()
    hull(
        p,
        [
            (-0.23, 0.62, 2.37),
            (0.08, 0.86, 2.64),
            (0.21, 0.89, 2.74),
            (0.58, 0.95, 2.89),
            (0.65, 0.96, 2.9),
        ],
        [scarlet, copper, teal, linen],
    )
    p.box(wood[2], (0, 0.32, 0.66), (1.82, 4.49, 0.08))
    p.rounded(linen, (0, 0.18, 1.007), (1.49, 3.9, 0.67), 0.2)
    p.rounded(scarlet, (0, 0.17, 1.36), (1.83, 4.34, 0.108), 0.19)
    p.rounded(wood[3], (0, 0.15, 1.43), (1.8, 4.32, 0.054), 0.21)
    p.rounded(linen, (0, -0.19, 1.774), (1.3, 2.63, 0.7), 0.19)
    p.rounded(teal, (0, -0.2, 2.157), (1.56, 2.9, 0.102), 0.19)
    for side in [-1, 1]:
        for z, width, y in [(0.996, 0.744, -1.784), (1.82, 0.655, -1.52)]:
            for j in [-1, 0, 1]:
                p.box(glass, (j * 0.356, y, z), (0.306, 0.055, 0.35))
            for k in range(6 if z > 1.2 else 9):
                p.box(
                    lit if k in (1, 4) else glass,
                    (side * width, y + 0.34 + k * 0.394, z),
                    (0.026, 0.313, 0.31),
                )
        for k in range(13):
            y = -1.93 + 0.347 * k
            p.pole(linen, (side * 0.86, y), 1.44, 1.76, 0.017, n=6)
        p.rod(copper, (side * 0.86, -1.93, 1.76), (side * 0.86, 2.234, 1.76), 0.029)
        for j in range(6):
            y = -1.35 + j * 0.625
            p.rod(mid, (side * 0.9, y, 0.42), (side * 1.004, y, 0.42), 0.136, 0.136, 16)
            p.rod(wood[0], (side * 0.94, y, 0.64), (side * 0.969, y, 0.47), 0.016)
        p.rod(copper, (side * 0.94, -1.46, 0.63), (side * 0.13, -2.80, 0.78), 0.026)
        p.ball(lit, (side * 0.72, -1.92, 1.39), (0.083, 0.083, 0.087), 10)
    p.pole(mid, (0, 1.53), 1.44, 2.65, 0.245)
    p.pole(scarlet, (0, 1.53), 2.42, 2.61, 0.25)
    p.pole(copper, (0, 1.53), 2.61, 2.69, 0.28)
    p.pole(copper, (0, -0.83), 2.18, 2.81, 0.038)
    p.ball(lit, (0, -0.83, 2.85), (0.082, 0.082, 0.082), 10)
    # Window brasswork, deck rails, shaded eaves and two life preservers.
    p.rounded(teal, (0, 0.158, 0.71), (1.63, 4.001, 0.078), 0.233)
    p.rounded(copper, (0, 0.158, 0.746), (1.65, 4.021, 0.024), 0.233)
    p.rounded(scarlet, (0, -0.15, 1.475), (1.38, 2.78, 0.055), 0.21)
    for side in (-1, 1):
        for z, x, y0, n in [(1.0, 0.766, -1.784, 9), (1.82, 0.679, -1.52, 6)]:
            for j in range(n):
                y = y0 + 0.34 + j * 0.394
                for sign in (-1, 1):
                    p.box(
                        copper, (side * x, y + 0.163 * sign, z), (0.027, 0.021, 0.335)
                    )
                    p.box(
                        copper, (side * x, y, z + 0.159 * sign), (0.026, 0.333, 0.025)
                    )
                p.box(mid, (side * (x + 0.04), y, z + 0.184), (0.109, 0.369, 0.037))
                p.box(copper, (side * (x + 0.017), y, z + 0.05), (0.029, 0.299, 0.014))
        for j in range(7):
            y = -1.51 + 0.499 * j
            p.pole(copper, (side * 0.69, y), 1.452, 2.14, 0.016, n=8)
        for j in range(4):
            a = j / 3
            p.pole(
                copper,
                (side * (0.86 - 0.68 * a), -1.933 - 0.77 * a),
                0.65,
                1.025,
                0.016,
            )
        p.rod(copper, (side * 0.86, -1.933, 1.025), (side * 0.18, -2.703, 1.025), 0.02)
        for j in [0, 1]:
            y = 0.67 + 1.154 * j
            for i in range(24):
                a = tau * i / 24
                b = tau * (i + 1) / 24
                p.rod(
                    linen if i % 6 < 2 else scarlet,
                    (side * 0.902, y + 0.166 * cos(a), 1.649 + 0.166 * sin(a)),
                    (side * 0.902, y + 0.166 * cos(b), 1.649 + 0.166 * sin(b)),
                    0.047,
                    n=8,
                )
        for i in range(6):
            p.rod(
                copper,
                (side * 0.975, -1.35 + i * 0.625, 0.42),
                (side * 1.013, -1.35 + i * 0.625, 0.42),
                0.05,
                n=12,
            )
    p.rod(copper, (-0.18, -2.703, 1.025), (0.18, -2.703, 1.025), 0.02)
    for z, y in [(0.996, -1.817), (1.82, -1.555)]:
        for x in (-0.356, 0, 0.356):
            for sign in (-1, 1):
                p.box(copper, (x + 0.159 * sign, y, z), (0.019, 0.019, 0.36))
                p.box(copper, (x, y, z + 0.178 * sign), (0.333, 0.026, 0.024))
            p.box(copper, (x, y, z + 0.069), (0.306, 0.021, 0.014))
        p.rounded(teal, (0, y, z + 0.201), (1.28, 0.24, 0.041), 0.056)
    p.rod(copper, (-0.16, -0.91, 2.27), (-0.16, -1.23, 2.27), 0.038, 0.087)
    p.pole(mid, (-0.16, -1.05), 2.14, 2.25, 0.025)
    p.finish("River ferry • cabin and deck", 0.007, root)
    for f in range(145, 385):
        t = (f - 145) / 239
        keyed(
            root,
            "location",
            (2.35 + 0.27 * sin(t * 5), 9.0 - 15.81 * t, 0.017 * sin(t * 32)),
            f,
        )
        keyed(
            root,
            "rotation_euler",
            (0.011 * sin(t * 26), 0.017 * cos(t * 38), 0.08 * cos(t * 5)),
            f,
        )
    return root


boat = steamer()


def launch(name, start, angle, k, color):
    root = item(name, loc=start)
    root.scale = (k,) * 3
    root.rotation_euler.z = angle
    p = Kit()
    hull(
        p, [(-0.07, 0.18, 1.23), (0.13, 0.28, 1.56), (0.27, 0.33, 1.59)], [color, linen]
    )
    p.box(wood[1], (0, 0.16, 0.27), (0.55, 2.23, 0.07))
    for side in [-1, 1]:
        for i in (-1, 1):
            p.pole(mid, (side * 0.25, i * 0.73), 0.3, 0.86, 0.023, n=6)
    p.rounded(color, (0, 0, 0.88), (0.72, 1.83, 0.093), 0.065)
    for j in (-0.48, 0.05, 0.49):
        p.box(wood[1], (0, j, 0.366), (0.435, 0.19, 0.094))
        p.ball(stucco[(int(17 * j) % 4)], (0, j, 0.497), (0.134, 0.083, 0.158), 9)
        p.ball(wood[1], (0, j, 0.647), (0.092, 0.087, 0.11), 9)
        for i in [-1, 1]:
            p.rod(wood[1], (0.124 * i, j, 0.55), (0.124 * i, j + 0.137, 0.411), 0.029)
        p.ball(wood[0], (0, j, 0.698), (0.095, 0.091, 0.061), 8)
    p.finish("Canopied boat", 0.009, root)
    return root


for i, y in enumerate([-11.6, -6.74, -1.16, 4.16, 9.9]):
    launch(f"Launch {i}", (6.3, y + 0.95, 0), 0.08, 0.79, scarlet if i % 2 else teal)
canoe = launch("Water taxi", (-2.1, -22, 0), pi, 0.86, scarlet)
for f in range(145, 385):
    t = (f - 145) / 239
    keyed(
        canoe,
        "location",
        (-2.1 + 0.51 * sin(5 * t), -22 + 29 * t, 0.03 * sin(40 * t)),
        f,
    )

group = flight


def bush_plane():
    home = item("Floatplane")
    p = Kit()
    shape = [
        (-3, 0.07, 0.10, 0.22),
        (-2.7, 0.13, 0.18, 0.19),
        (-0.94, 0.394, 0.41, 0.06),
        (0.74, 0.44, 0.49, 0.015),
        (1.21, 0.405, 0.38, -0.018),
        (1.86, 0.365, 0.341, -0.026),
        (2.07, 0.333, 0.302, -0.024),
    ]
    rings = [
        [(x, ry * cos(j * tau / 24), z + rz * sin(j * tau / 24)) for j in range(24)]
        for x, ry, rz, z in shape
    ]
    p.lathe(rings, [scarlet, linen, linen, linen, scarlet, copper])
    for side in [-1, 1]:
        p.rod(
            scarlet,
            (-2.72, 0.131 * side, 0.152),
            (0.95, 0.435 * side, -0.014),
            0.061,
            0.078,
        )
        p.rod(
            copper,
            (-2.78, 0.132 * side, 0.217),
            (0.91, 0.438 * side, 0.089),
            0.024,
            0.036,
        )
        for k in range(4):
            x = -0.78 + k * 0.382
            p.box(glass, (x, (0.36 + 0.03 * k) * side, 0.213), (0.325, 0.048, 0.246))
        p.rod(teal, (0.72, 0.36 * side, 0.40), (1.13, 0.29 * side, 0.054), 0.126, 0.124)
        p.rod(copper, (0.22, 0.32 * side, -0.25), (-0.21, 2.58 * side, 0.48), 0.036)
        p.rod(copper, (0.31, 0.32 * side, -0.22), (0.72, 2.45 * side, 0.48), 0.027)
        for x in (-0.66, 0.72):
            p.rod(glass, (x, 0.23 * side, -0.31), (x + 0.04, 0.73 * side, -1.02), 0.054)
        p.ball(linen, (0.12, 0.73 * side, -1.045), (1.89, 0.178, 0.18), 18)
        p.rod(teal, (-1.46, 0.77 * side, -1.081), (1.73, 0.77 * side, -1.02), 0.066)
        p.rounded(scarlet, (-2.38, 0.90 * side, 0.229), (0.59, 0.82, 0.083), 0.15)
        p.rounded(scarlet, (0.06, 3.68 * side, 0.487), (1.09, 0.77, 0.14), 0.19)
        p.ball(lit, (0.10, 4.054 * side, 0.51), (0.095, 0.062, 0.066), 10)
    p.rounded(linen, (-2.36, 0, 0.22), (0.68, 2.1, 0.11), 0.16)
    p.rounded(linen, (0.063, 0, 0.49), (1.146, 7.1, 0.16), 0.25)
    p.lathe(
        [
            [
                (x, y, z)
                for x, y in [(-2.95, -0.059), (xt, -0.059), (xt, 0.059), (-2.95, 0.059)]
            ]
            for xt, z in [(-1.96, 0.205), (-2.55, 1.128)]
        ],
        [scarlet],
    )
    for side in [-1, 1]:
        p.rod(mid, (-0.66, 0.75 * side, -1.062), (-0.66, 0, -1.062), 0.035)
        p.rod(mid, (0.72, 0.75 * side, -1.062), (0.72, 0, -1.062), 0.035)
        p.rod(scarlet, (-1.28, 0.86 * side, -1.018), (1.43, 0.86 * side, -1.0), 0.046)
    p.rod(copper, (2.0, 0, 0), (2.27, 0, 0), 0.13, 0.044)
    # Vertical windscreen divider, domed spinner and float tips.
    p.rod(glass, (0.816, -0.309, 0.39), (0.816, 0.309, 0.39), 0.048)
    p.ball(copper, (2.20, 0, 0), (0.119, 0.143, 0.143), 12)
    p.finish("High-wing monoplane • pontoons", 0.018, home)
    p = Kit()
    for a in range(3):
        v = Vector((0, sin(tau * a / 3), cos(tau * a / 3)))
        p.rod(mid, v * 0.05, v * 0.81, 0.038, 0.071, 8)
        p.rod(copper, v * 0.81, v * 0.94, 0.073, 0.038, 8)
    spinner = p.finish("Propeller", 0.008, home, (2.14, 0, 0))
    for f in range(145, 385):
        t = (f - 320) / 72
        keyed(
            home,
            "location",
            (7 + 44 * t, 9 - 3 * t, 6.73 + 1.1 * t + 0.21 * sin(t * 3.8)),
            f,
        )
        keyed(home, "rotation_euler", (0.22 * sin(t * 3), -0.052, -0.067), f)
        keyed(spinner, "rotation_euler", ((f - 145) * 1.752, 0, 0), f)
    return home


plane = bush_plane()


def flock():
    body = item("Flock")
    for n in range(8):
        bird = item(
            f"Macaw {n + 1}",
            loc=(rng.uniform(-2.1, 1.6), n * 1.3, rng.uniform(-1.2, 0.91)),
            parent=body,
        )
        p = Kit()
        p.ball(scarlet, (0, 0, 0), (0.31, 0.116, 0.119), 10)
        p.ball(copper, (-0.259, 0, 0.051), (0.153, 0.137, 0.141), 10)
        p.ball(mid, (-0.267, -0.122, 0.093), (0.024, 0.021, 0.023), 8)
        p.ball(mid, (-0.267, 0.122, 0.093), (0.024, 0.021, 0.023), 8)
        p.rod(mid, (-0.32, 0, 0.054), (-0.48, 0, -0.015), 0.08, 0.012)
        p.rod(teal, (0.17, 0, 0), (0.77, 0, -0.14), 0.087, 0.016)
        p.finish("Macaw • body", parent=bird)
        for side in [-1, 1]:
            p = Kit()
            p.lathe(
                [
                    [
                        (x, y * side, z)
                        for x, z in [
                            (cx - w, 0.035),
                            (cx + w, 0.035),
                            (cx + w, -0.017),
                            (cx - w, -0.017),
                        ]
                    ]
                    for y, w, cx in [
                        (0, 0.14, 0),
                        (0.39, 0.233, -0.041),
                        (0.72, 0.175, 0.032),
                        (0.98, 0.012, 0.32),
                    ]
                ],
                [scarlet, copper, teal],
            )
            for k in range(5):
                p.rod(
                    teal,
                    (0.04 + 0.033 * k, 0.6 * side, 0),
                    (0.19 + 0.065 * k, (1.11 - 0.045 * k) * side, -0.04),
                    0.05,
                    0.011,
                    5,
                )
            wing = p.finish("Macaw • wing", parent=bird)
            for f in range(145, 265):
                keyed(
                    wing,
                    "rotation_euler",
                    (side * (0.68 * sin(0.933 * f + n * 1.36) + 0.121), 0, 0),
                    f,
                )
        bird.scale = (1.04 + 0.145 * (n % 3),) * 3
    for f in range(145, 265):
        t = (f - 199) / 55
        keyed(body, "location", (-5 - 49 * t, -25 + 4 * t, 19.8 - 10 * t), f)
    return body


birds = flock()

group = stage


def luminous(name, color, power=1):
    m, t, out = material(name)
    e = node(t, "Emission")
    e.inputs["Color"].default_value = (*rgb(color), 1)
    e.inputs["Strength"].default_value = power
    t.links.new(e.outputs[0], out.inputs[0])
    return m


def dawn():
    m, t, out = material("Painted atmosphere")
    tc = node(t, "TexCoord", -790)
    sep = node(t, "SeparateXYZ", -550)
    ramp = node(t, "ValToRGB", -340)
    ramp.color_ramp.interpolation = "EASE"
    for i, (h, c) in enumerate(
        [
            (0.0, "15386C"),
            (0.39, "9D626B"),
            (0.48, "FC9D60"),
            (0.54, "FFD68A"),
            (0.63, "D3817D"),
            (0.84, "437A9A"),
            (1.0, "14375F"),
        ]
    ):
        stop = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(h)
        stop.position = h
        stop.color = (*rgb(c), 1)
    mat = node(t, "Emission", 0)
    t.links.new(tc.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], mat.inputs[0])
    t.links.new(mat.outputs[0], out.inputs[0])
    p = Kit()
    p.lathe(
        [
            [(254 * cos(a * tau / 96), 254 * sin(a * tau / 96), z) for a in range(96)]
            for z in (-177, 177)
        ],
        [m],
        False,
    )
    p.finish("Horizon")
    disc = luminous("Sun • incandescent", "FFF2BC", 2.1)
    center = Vector((155, 172, 49))
    p = Kit()
    p.rod(disc, center, center + center.normalized() * 0.5, 16.65, n=128)
    p.finish("Morning sun")
    p = Kit()
    p.rod(
        disc,
        center * Vector((1, 1, -1)),
        (center + center.normalized() * 0.5) * Vector((1, 1, -1)),
        16.65,
        n=128,
    )
    p.finish("Sun • reflection")
    return center


solar = dawn()


def river():
    mat = paint("Warm jade water", "17676D", 0.294, 0.14, 0.31)
    mat.surface_render_method = "BLENDED"
    t = mat.node_tree
    b = t.nodes.get("Principled BSDF")
    b.inputs["Alpha"].default_value = 0.58
    b.inputs["Specular IOR Level"].default_value = 0.31
    geo = node(t, "NewGeometry", -1250)
    noise = node(t, "TexNoise", -760)
    stretch = node(t, "VectorMath", -1010)
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.62, 4.6, 1.0)
    t.links.new(geo.outputs["Position"], stretch.inputs[0])
    t.links.new(stretch.outputs[0], noise.inputs[0])
    noise.inputs["Scale"].default_value = 2.9
    noise.inputs["Detail"].default_value = 2.3
    bump = node(t, "Bump", -420)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.041
    t.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    # Alternating bands of lower and higher reflectance drift below the specular points.
    alpha = node(t, "MapRange", -420, -480)
    alpha.inputs[1].default_value = 0.29
    alpha.inputs[2].default_value = 0.71
    alpha.inputs[3].default_value = 0.39
    alpha.inputs[4].default_value = 0.83
    t.links.new(noise.outputs["Fac"], alpha.inputs[0])
    t.links.new(alpha.outputs[0], b.inputs["Alpha"])
    noise.noise_dimensions = "3D"
    roll = node(t, "VectorMath", -942, -450)
    roll.operation = "ADD"
    keyed(roll.inputs[1], "default_value", (0.0, 0.0, 0.0), 145)
    keyed(roll.inputs[1], "default_value", (0.46, -0.82, 1.21), 384)
    t.links.new(stretch.outputs[0], roll.inputs[0])
    t.links.new(roll.outputs[0], noise.inputs[0])
    p = Kit()
    p.v = [(-124, -100, 0.0), (107, -100, 0.0), (107, 100, 0), (-124, 100, 0)]
    p.face((0, 1, 2, 3), mat)
    p.finish("Río Amazonas")
    for src in (forest, settlement, fleet, flight):
        ob = item("Mirrored • " + src.name)
        ob.instance_type = "COLLECTION"
        ob.instance_collection = src
        ob.scale.z = -1
    colors = [
        luminous("Glint • " + c, c, k)
        for c, k in [
            ("316370", 1),
            ("39665E", 1),
            ("A9977B", 0.94),
            ("F29B59", 1.15),
            ("FFDA80", 1.8),
        ]
    ]
    for phase in range(3):
        p = Kit()
        for j in range(6000):
            x, y = rng.uniform(-24, 24), rng.uniform(-38, 24)
            if ground(x, y)[1] > 0.17:
                continue
            w = rng.uniform(0.051, 0.33)
            d = rng.uniform(0.009, 0.031)
            z = 0.013 + phase * 0.002
            k = len(p.v)
            p.v.extend([(x - w, y, z), (x, y - d, z), (x + w, y, z), (x, y + d, z)])
            p.face([k, k + 1, k + 2, k + 3], rng.choice(colors[:3]))
        ob = p.finish(f"Ripples {phase}")
        for f in range(145, 385, 3):
            keyed(
                ob,
                "location",
                (0.136 * cos(f * 0.112 + phase * 2), 0.054 * sin(f * 0.16 + phase), 0),
                f,
            )
    return colors


colors = river()
for phase in range(3):
    p = Kit()
    for _ in range(430):
        x, y = rng.gauss(0, 1.32), rng.uniform(-5.8, 10)
        u = rng.uniform(0.02, 0.19)
        v = rng.uniform(0.007, 0.028)
        z = 0.023 + 0.003 * phase
        i = len(p.v)
        p.v.extend([(x - u, y, z), (x, y - v, z), (x + u, y, z), (x, y + v, z)])
        p.face(
            (i, i + 1, i + 2, i + 3),
            rng.choice(colors[3:] if abs(x) < 0.76 else colors[1:4]),
        )
    ob = p.finish("Sun path • " + str(phase))
    for f in range(145, 385, 3):
        eye = Vector(
            (
                -5.12 + 0.65 * (f - 265) / 119,
                -16 - 2 * (f - 265) / 119,
                1.95 - 0.36 * (f - 265) / 119,
            )
        )
        t = eye.z / (eye.z + solar.z)
        keyed(
            ob,
            "location",
            (
                eye.x * (1 - t) + solar.x * t + 0.155 * cos(f * 0.128 + phase * 2),
                eye.y * (1 - t) + solar.y * t + 0.23 * sin(f * 0.164 + phase),
                0,
            ),
            f,
        )

for side in (-1, 1):
    for row in range(3):
        p = Kit()
        for _ in range(210):
            y = rng.uniform(-1.9, 5.6)
            x = side * (0.86 + (y + 1.9) * (0.25 + row * 0.087) + rng.gauss(0, 0.087))
            if y < -0.84:
                x *= 0.82
            z = 0.036 + row * 0.008
            k = len(p.v)
            w = rng.uniform(0.029, 0.105)
            p.v.extend(
                [(x - w, y, z), (x, y - 0.042, z), (x + w, y, z), (x, y + 0.048, z)]
            )
            p.face(
                [k, k + 1, k + 2, k + 3], linen if row == 0 else rng.choice(colors[:3])
            )
        ob = p.finish("Wake", parent=boat)
        for f in range(145, 385, 2):
            keyed(
                ob,
                "location",
                (0.087 * cos(f * 0.24 + row * 2), 0.136 * sin(f * 0.214 + row), 0.023),
                f,
            )

local_key = sun("Apricot key", (0.765, 0.83, 0.54), 6.03, (1, 0.67, 0.29), True)
local_fill = sun("Open sky", (-0.44, -0.66, 0.79), 1.42, (0.53, 0.86, 1), False)
show(local_key, 145)
show(local_fill, 145)
for col in (forest, settlement, fleet, flight, stage):
    for ob in col.objects:
        show(ob, 145)
for ob in flight.objects:
    if ob == birds or ob.parent == birds or ob.parent and ob.parent.parent == birds:
        show(ob, 145, 264)


def look(f, eye, target, lens):
    eye = Vector(eye)
    delta = Vector(target) - eye
    keyed(cam, "location", eye, f)
    keyed(cam, "rotation_euler", delta.to_track_quat("-Z", "Y").to_euler(), f)
    keyed(cam.data, "lens", lens, f)
    keyed(cam.data.dof, "focus_distance", delta.length, f)
    keyed(cam.data.dof, "aperture_fstop", 0.33 if f < 265 else 0.48, f)


for f in range(145, 265):
    t = (f - 145) / 119
    s = 1 - (1 - t) ** 1.46
    look(f, (-16 + 11 * s, -66 + 35 * s, 64 - 54 * s), (-4 + 6 * t, 1, 2.0), 32 + 6 * t)
for f in range(265, 385):
    t = (f - 265) / 119
    look(
        f,
        (-5.12 + 0.65 * t, -16 - 2 * t, 1.95 - 0.36 * t),
        (0.5 + 0.39 * t, -1 - 3 * t, 1.63 + 0.26 * t),
        32 + 2 * t,
    )
for f, name in [
    (1, "South America"),
    (23, "Pucallpa"),
    (38, "Iquitos"),
    (103, "533.136 km"),
    (145, "Amazonas"),
    (265, "Waterline"),
]:
    scene.timeline_markers.new(name, frame=f)
tree = bpy.data.node_groups.new("Halation", "CompositorNodeTree")
scene.compositing_node_group = tree
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
layers = tree.nodes.new("CompositorNodeRLayers")
layers.location = (-330, 0)
glare = tree.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Fog Glow"
glare.inputs["Size"].default_value = 0.46
glare.inputs["Strength"].default_value = 0.65
glare.inputs["Threshold"].default_value = 0.93
out = tree.nodes.new("NodeGroupOutput")
out.location = (310, 0)
tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
tree.links.new(glare.outputs["Image"], out.inputs[0])


def project(point):
    x, y, _z = world_to_camera_view(scene, cam, Vector(point))
    return [round(x * 3840, 2), round((1 - y) * 2160, 2)]


frames = []
for f in range(1, 385):
    scene.frame_set(f)
    if f <= 144:
        row = {k: project(ob.matrix_world.translation) for k, ob in lamps.items()}
        row["measure"] = project(path[200])
    else:
        row = {"boat": project(boat.matrix_world.translation)}
        if f < 265:
            row["birds"] = project(birds.matrix_world.translation)
        else:
            row["plane"] = project(plane.matrix_world.translation)
        row["town"] = project((*plan["town"], 1.2))
        row["sun"] = project(solar)
    frames.append(row)
    if f in [1, 100, 144, 145, 200, 264, 265, 322, 384]:
        print(f, row, flush=True)
(work / "labels.json").write_text(json.dumps(frames, separators=(",", ":")))
scene.frame_set(322)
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
