"""Build the continental shot and paired switch dials. Run in a fresh background Blender."""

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
scene.name = "Switches • Plains & Lakes"
scene.render.engine = "BLENDER_EEVEE"
scene.frame_start, scene.frame_end = 1, 336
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

scene["min_between_km"] = plan["km"]
scene["rewired_legs"] = 9


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


national = collection("01 • North America")
local = collection("02 • Survey table")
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
    b.inputs["Roughness"].default_value = 0.53 if name == "USA" else 0.68
    b.inputs["Specular IOR Level"].default_value = 0.16 if name == "USA" else 0.1
    b.inputs["Emission Strength"].default_value = 0.39 if name == "USA" else 0.27
    t.links.new(tex.outputs[0], b.inputs["Base Color"])
    t.links.new(tex.outputs[0], b.inputs["Emission Color"])
    if name == "USA":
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


def keyed(ob, attr, value, frame):
    setattr(ob, attr, value)
    ob.keyframe_insert(attr, frame=frame)


def show(ob, start, stop=336):
    for field in ("hide_render", "hide_viewport"):
        if start > 1:
            keyed(ob, field, True, start - 1)
        keyed(ob, field, False, start)
        if stop < 336:
            keyed(ob, field, False, stop)
            keyed(ob, field, True, stop + 1)


def sun(name, direction, power, color, shadow):
    d = bpy.data.lights.new(name, "SUN")
    d.energy, d.color, d.angle, d.use_shadow = power, color, 0.046, shadow
    ob = add(name, d, rig)
    ob.location = Vector(direction) * 20
    ob.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()


sun("West • warm key", (-0.88, 0.35, 0.60), 3.75, (1, 0.93, 0.81), True)
sun("Ocean • cool fill", (0.68, -0.3, 0.76), 0.78, (0.51, 0.83, 1), False)
cam = add("Dolly • two scales", bpy.data.cameras.new("54–68 mm"), rig)
scene.camera = cam
cam.data.lens = 62
cam.data.clip_end = 440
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


def point_light(name, parent, group, power, size):
    d = bpy.data.lights.new(name, "POINT")
    d.color = (1, 0.108, 0.018)
    d.energy = power
    d.shadow_soft_size = size
    d.use_shadow = False
    return add(name, d, group, parent)


midnight = enamel(
    "Deep blue enamel", (0.008, 0.024, 0.044), 0.46, 0.33, (0.002, 0.005, 0.011)
)
satin = enamel("Satin bronze", (0.62, 0.36, 0.112), 0.72, 0.3, (0.055, 0.026, 0.006))
silver = enamel("Blued steel", (0.18, 0.28, 0.34), 0.7, 0.28, (0.015, 0.032, 0.05))
cyan = enamel("Blue cabochon", (0.02, 0.53, 0.67), 0.25, 0.21, (0.01, 0.71, 0.91))
ink = enamel("Velvet", (0.005, 0.011, 0.023), 0.05, 0.68, (0.001, 0.003, 0.011))
pin_mats.extend([midnight, satin, silver, cyan, ink])
orange = filament()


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
    keyed(dof, "aperture_fstop", (47 if f < 193 else 28) / width, f)
    widths[f] = width


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


for f in range(1, 193):
    t = (f - 1) / 191
    m = 1 - (1 - t) ** 2.6
    pose(
        f,
        66.0 - 37 * m - 4 * t,
        43.0 + 11 * m,
        -4 + 21 * m + 6 * t,
        54.0 + 4 * t,
        0.143,
        0.032,
        0.32,
    )
for f in range(193, 337):
    t = (f - 193) / 143
    m = 1 - (1 - t) ** 1.55
    pose(f, 73 - 5 * m, 50 + 16 * m, 3 - 5 * m, 68.0, 0.146, 0.017, 0.22)


def relief(name, parent=None):
    verts = np.load(work / (name + ".npy"))
    ny, nx = verts.shape[:2]
    y, x = np.mgrid[:ny, :nx].astype("f")
    uv = np.stack([x / (nx - 1), y / (ny - 1)], 2).reshape(-1, 2)
    i = np.arange(nx * ny, dtype="i4").reshape(ny, nx)[:-1, :-1]
    if name != "USA":
        # The rim of the bezel conceals the cut and clamps the plate in place.
        i = i[
            (x[:-1, :-1] - (nx - 2) * 0.5) ** 2 + (y[:-1, :-1] - (ny - 2) * 0.5) ** 2
            < ((nx - 1) / 2) ** 2
        ]
        radius = np.linalg.norm(verts[:, :, :2], axis=2)
        verts[:, :, 2] = np.minimum(
            verts[:, :, 2], 0.045 + 0.88 * np.maximum(0, 8.80 - radius)
        )
    poly = np.stack([i, i + 1, i + nx + 1, i + nx], -1).reshape(-1, 4)
    body = mesh(
        "Relief • " + name,
        verts.reshape(-1, 3),
        poly,
        [cartography(name)],
        national if name == "USA" else local,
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


def station(key, parent, group, p, local_plate):
    d = plan["stations"][key]
    label = f"{key} • {d['city']}"
    anchor = add(label, None, group, parent)
    anchor.location = p
    anchor["store_id"] = d["id"]
    anchor["seq"] = int(key)
    focal = key in plan["pair"]
    glass = 3 if not local_plate and focal else 5
    shell = lathe(
        "Stop • " + label,
        [
            (0.001, -4.9 if not local_plate else -2.0, 0),
            (0.18, -4.9 if not local_plate else -2.0, 8),
            (0.21, -0.68, 1),
            (0.78, -0.5, 7),
            (0.99, -0.34, 8),
            (1, -0.18, 2),
            (0.987, -0.1, 7),
            (0.98, -0.025, 2),
            (0.9, 0.04, 8),
            (0.8, 0.06, 1),
            (0.76, 0.055, glass),
            (0.71, 0.17, glass),
            (0.6, 0.3, glass),
            (0.42, 0.394, glass),
            (0.16, 0.45, glass),
            (0.001, 0.46, glass),
        ],
        group,
        anchor,
    )
    if local_plate:
        anchor.scale = (0.424,) * 3
        show(shell, 193)
        pulse("Relay • " + key, anchor, group, 280, 1.12, 2.28, 20, beacon, 0.09)
    else:
        seq = plan["groups"]["OK" if key in plan["groups"]["OK"] else "WI_MI"]
        start = (21 if key in plan["groups"]["OK"] else 41) + seq.index(key) * 2
        show(shell, start, 192)
        for f in range(start, 193):
            r = min(0.163, widths[f] * 0.0041) * (1.25 if focal else 1)
            keyed(anchor, "scale", (r * (1 + 0.46 * np.exp(-(f - start) / 4)),) * 3, f)
        if focal:
            pulse("Locate • " + key, anchor, group, start, 1.2, 5.2, 22, beacon, 0.09)
            pulse(
                "Caliper • " + key,
                anchor,
                group,
                72 if key == "1963" else 144,
                1.42,
                4.7,
                19,
                beacon,
                0.10,
            )
            ring = curve(
                "Target • " + key, circle() * 1.64, brass, 0.067, group, True, anchor
            )
            show(ring, start, 192)
    return anchor


def measure():
    # A measuring arc, deliberately different from the new links on the dials.
    line = np.asarray(plan["USA"]["measure"])
    t = np.linspace(0, 1, len(line))
    line[:, 2] += 4 * t * (1 - t) * 1.05
    right = np.array([line[-1, 1] - line[0, 1], line[0, 0] - line[-1, 0], 0])
    right /= np.linalg.norm(right)

    def position(x):
        return np.array([np.interp(x, t, v) for v in line.T])

    wire = curve("Caliper • rail", line, brass, 0.028, national)
    show(wire, 73, 192)
    spark = lathe(
        "Caliper • carriage",
        [(sin(i * pi / 22), -cos(i * pi / 22), 4) for i in range(23)],
        national,
    )
    spark.scale = (0.1,) * 3
    show(spark, 73, 143)
    for f in range(72, 145):
        x = ease((f - 72) / 72)
        keyed(wire.data, "bevel_factor_end", x, f)
        keyed(spark, "location", position(x), f)
    for km in range(25, 925, 25):
        big = km % 100 == 0
        s = km / plan["km"]
        p = position(s)
        r = 0.147 if big else 0.069
        tick = curve(
            f"Caliper • {km} km",
            np.stack([p - right * r, p + right * r]),
            beacon if big else brass,
            0.014 if big else 0.01,
            national,
        )
        show(tick, next(f for f in range(73, 145) if ease((f - 72) / 72) >= s), 192)
    return line[len(line) // 2]


show(relief("USA"), 1, 192)
north_pins = {
    k: station(k, None, national, p, False) for k, p in plan["USA"]["points"].items()
}
midpoint = measure()


def block(name, p, d, mat, parent=None, rounding=0.0):
    corners = np.array(
        [
            [-1, -1, -1],
            [1, -1, -1],
            [1, 1, -1],
            [-1, 1, -1],
            [-1, -1, 1],
            [1, -1, 1],
            [1, 1, 1],
            [-1, 1, 1],
        ]
    )
    faces = np.array(
        [
            [0, 3, 2, 1],
            [4, 5, 6, 7],
            [0, 1, 5, 4],
            [1, 2, 6, 5],
            [2, 3, 7, 6],
            [3, 0, 4, 7],
        ]
    )
    ob = mesh(name, corners * d * 0.5, faces, [mat], local, smooth=False)
    ob.parent = parent
    ob.location = p
    if rounding:
        mod = ob.modifiers.new("Soft edge", "BEVEL")
        mod.width = rounding
        mod.segments = 3
    return ob


def desk():
    dark.node_tree.nodes.get("Principled BSDF").inputs[
        "Coat Weight"
    ].default_value = 0.0
    t = ink.node_tree
    b = t.nodes.get("Principled BSDF")
    b.inputs["Specular IOR Level"].default_value = 0.018
    b.inputs["Coat Weight"].default_value = 0.0
    tc = node(t, "TexCoord", -886)
    noise = node(t, "TexNoise", -668)
    noise.inputs["Scale"].default_value = 6.2
    noise.inputs["Detail"].default_value = 2.0
    t.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = node(t, "ValToRGB", -363)
    ramp.color_ramp.elements[0].color = (0.0009, 0.003, 0.009, 1)
    ramp.color_ramp.elements[1].color = (0.0027, 0.013, 0.027, 1)
    t.links.new(noise.outputs[0], ramp.inputs["Fac"])
    t.links.new(ramp.outputs[0], b.inputs["Base Color"])
    block("Desk", (0, 0, -2.26), (140, 110, 0.4), ink)
    # Engraved, brushed steel sleepers cut into a dark blue bed.
    for y in [-6.8, -4.9, 4.9, 6.8]:
        block(
            "Track • sleeper bed",
            (0, y, -1.76),
            (140, 0.67, 0.45),
            midnight,
            rounding=0.065,
        )
        block("Track • rail", (0, y, -1.43), (140, 0.175, 0.28), silver, rounding=0.038)
        block("Track • bevel", (0, y + 0.02, -1.275), (140, 0.07, 0.03), satin)
    for x in range(-46, 40, 2):
        for y in (-5.85, 5.85):
            block("Sleeper", (x, y, -1.996), (0.56, 3.49, 0.13), dark, rounding=0.06)
    for x in range(-46, 40, 4):
        for y in [-7.29, -4.38, 4.38, 7.29]:
            lathe(
                "Bolt",
                [
                    (0.11, -1.95, 0),
                    (0.11, -1.83, 9),
                    (0.09, -1.805, 9),
                    (0.001, -1.805, 9),
                ],
                local,
                n=8,
            ).location = (x, y, 0)


def lamp(name, origin, target, color, power, size):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "RECTANGLE"
    light.size = size
    light.size_y = 1.6
    light.color = color
    light.energy = power
    light.use_shadow = False
    ob = add(name, light, local)
    ob.location = origin
    ob.rotation_euler = (
        (Vector(target) - Vector(origin)).to_track_quat("-Z", "Y").to_euler()
    )


def dial(name, offset_x):
    body = add(name, None, local)
    body.location = (offset_x, 0, 0)
    lathe(
        "Fluted case • " + name,
        [
            (0.001, -1.62, 0),
            (9.71, -1.62, 1),
            (9.92, -1.55, 8),
            (10.02, -1.42, 7),
            (10.08, -1.3, 1),
            (10.08, -1.21, 7),
            (10.03, -1.17, 7),
            (10.03, -0.71, 1),
            (10.09, -0.66, 8),
            (10.09, -0.49, 1),
            (10.05, -0.43, 7),
            (10.03, -0.06, 8),
            (9.99, 0.08, 8),
            (9.92, 0.19, 8),
            (9.76, 0.255, 1),
            (9.64, 0.26, 7),
            (9.58, 0.235, 7),
            (9.08, 0.235, 8),
            (9.025, 0.286, 8),
            (8.906, 0.295, 2),
            (8.854, 0.26, 1),
            (8.84, 0.06, 0),
            (8.84, -0.44, 7),
            (0.001, -0.44, 7),
        ],
        local,
        body,
        240,
    )
    ticks = []
    flutes = []
    for i in range(240):
        a = 2 * pi * i / 240
        vec = np.array([sin(a), cos(a), 0.0])
        r = 9.136 if i % 20 == 0 else (9.229 if i % 5 == 0 else 9.375)
        ticks.append(np.stack([r * vec + [0, 0, 0.25], 9.51 * vec + [0, 0, 0.25]]))
        flutes.append(
            np.stack([10.03 * vec + [0, 0, -1.13], 10.03 * vec + [0, 0, -0.73]])
        )
    curve("Compass • markings", ticks, brass, 0.015, local, parent=body, res=1)
    curve("Machined grooves", flutes, satin, 0.037, local, parent=body, res=1)
    # Four small tie-plates bind each dial to the same two tracks.
    for x in (-1, 1):
        for y in (-1, 1):
            base = block(
                "Saddle",
                (x * 8.4, y * 5.8, -1.085),
                (1.68, 2.75, 0.39),
                midnight,
                body,
                0.15,
            )
            block("Shoe", (0, 0, 0.22), (1.45, 2.55, 0.15), satin, base, 0.065)
            block("Inset shoe", (0, 0, 0.31), (1.195, 2.22, 0.062), dark, base, 0.061)
            for offset in (-0.83, 0.83):
                screw = lathe(
                    "Tie bolt",
                    [
                        (0.16, 0.33, 8),
                        (0.167, 0.42, 8),
                        (0.118, 0.47, 1),
                        (0.001, 0.47, 1),
                    ],
                    local,
                    base,
                    6,
                )
                screw.location = (x * 0.23, offset, 0)
    crown = mesh(
        "North",
        np.array(
            [[-0.21, 9.35, 0.32], [0, 8.74, 0.32], [0.21, 9.35, 0.32], [0, 9.23, 0.51]]
        ),
        np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3], [2, 1, 0]]),
        [red],
        local,
        smooth=False,
    )
    crown.parent = body
    for i in range(8):
        a = (i + 0.5) * pi / 4
        screw = lathe(
            "Fastener",
            [(0.195, 0.08, 0), (0.18, 0.256, 9), (0.114, 0.30, 9), (0.002, 0.30, 9)],
            local,
            body,
            32,
        )
        screw.location = (9.78 * cos(a), 9.78 * sin(a), 0)
        screw.rotation_euler.z = i * 1.121
        block("Slot", (0, 0, 0.307), (0.21, 0.043, 0.014), midnight, screw)
    # A thin live rim travels around each instrument when the exchange closes.
    ring = curve(
        name + " • Closed circuit",
        circle(0.346, 240) * [9.575, 9.575, 1],
        beacon,
        0.045,
        local,
        True,
        body,
    )
    show(ring, 280, 319)
    for f in range(280, 321):
        t = (f - 280) / 40
        keyed(ring.data, "bevel_depth", 0.006 + 0.042 * sin(pi * t) ** 2, f)
    relief(name, body)
    return body


def route(name, body):
    for op in ("remove", "add"):
        old = op == "remove"
        for j, (leg, coords) in enumerate(
            zip(plan["changes"][name][op], plan[name][op])
        ):
            pts = np.array(coords)
            t = np.linspace(0, 1, len(pts))
            # Raise above the terrain while keeping both ends on the exact pin centres.
            pts[:, 2] = pts[0, 2] * (1 - t) + pts[-1, 2] * t + 4 * t * (1 - t) * 0.68
            label = f"{op} • {leg[0]}–{leg[1]}"
            wire = curve(
                label,
                pts,
                dash if old else orange,
                0.087 if old else 0.132,
                local,
                parent=body,
                res=4,
            )
            wire["first"], wire["last"] = leg
            show(wire, 193 if old else 241, 239 if old else 336)
            start, stop = (216, 240) if old else (240, 280)
            if not old:
                spark = lathe(
                    "Relay tip • " + name,
                    [(sin(i * pi / 20), -cos(i * pi / 20), 4) for i in range(21)],
                    local,
                    body,
                )
                spark.scale = (0.18,) * 3
                show(spark, 241, 279)
            for f in range(start, stop + 1):
                x = (f - start) / (stop - start)
                x = 0.25 * x + 0.75 * ease(x)
                keyed(wire.data, "bevel_factor_end", 1 - x if old else x, f)
                if not old:
                    keyed(spark, "location", [np.interp(x, t, v) for v in pts.T], f)


desk()
lamp("Brass kicker", (-13, 14, 7), (-7, 0, -1), (1, 0.58, 0.18), 1660, 21.0)
lamp("Baltic rim", (11, 12, 7), (9, 0, -1), (0.35, 0.75, 1), 1280, 19.0)
lamp("Front", (4, -15, 4), (0, 0, -1), (0.43, 0.76, 1), 1110, 30.0)
bodies = {name: dial(name, x) for name, x in [("OK", -10.875), ("WI_MI", 10.875)]}
for ob in local.objects:
    if not ob.animation_data:
        show(ob, 193)
dial_pins = {}
for name, body in bodies.items():
    dial_pins.update(
        {k: station(k, body, local, p, True) for k, p in plan[name]["points"].items()}
    )
    route(name, body)

for f, label in [
    (1, "Heartland"),
    (21, "Plains"),
    (41, "Lakes"),
    (72, "Measure"),
    (144, "929.687 km"),
    (193, "Survey table"),
    (217, "Release"),
    (241, "Rewire"),
    (280, "Connected"),
]:
    scene.timeline_markers.new(label, frame=f)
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


def project(point):
    x, y, _z = world_to_camera_view(scene, cam, Vector(point))
    return [round(x * 3840, 2), round((1 - y) * 2160, 2)]


frames = []
for f in range(1, 337):
    scene.frame_set(f)
    pins = north_pins if f < 193 else dial_pins
    row = {
        "points": {k: project(ob.matrix_world.translation) for k, ob in pins.items()}
    }
    for key in plan["pair"]:
        row[key] = row["points"][key]
    if f < 193:
        row["measure"] = project(midpoint)
    for region, group in plan["groups"].items():
        if f < 193:
            row[region] = (
                np.mean([row["points"][k] for k in group], axis=0).round(2).tolist()
            )
        else:
            row[region] = project(bodies[region].location)
    frames.append(row)
    if f in (1, 64, 144, 192, 193, 280, 336):
        print(f, {k: v for k, v in row.items() if k != "points"}, flush=True)
(work / "labels.json").write_text(json.dumps(frames, separators=(",", ":")))
scene.frame_set(307)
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
