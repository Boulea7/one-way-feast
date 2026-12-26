"""Build the self-contained EEVEE supper table and its animated portrait lens."""

import argparse
import csv
import hashlib
import random
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from motion import CENTER, FPS, LAST, PLATE_TOP, pose  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("destination", type=Path)
parser.add_argument("--atlas", type=Path)
parser.add_argument("--proof", action="store_true", help="Save, reopen and check the 4K scene before previewing")
parser.add_argument("--preview", nargs="+", type=int, choices=range(1, LAST + 1))
parser.add_argument("--width", type=int, default=960)
parser.add_argument("--samples", type=int, default=6)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
out = args.destination.resolve()
out.mkdir(parents=True, exist_ok=True)
atlas_file = args.atlas or out.parent / "globe" / "atlas.png"
stores_file = HERE.parents[1] / "data" / "stores.csv"
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Start in a fresh background process with --factory-startup.")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Finale · A table for one"
scene.frame_start, scene.frame_end = 1, LAST
render = scene.render
render.engine = "BLENDER_EEVEE"
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage = 100
render.fps, render.fps_base = FPS, 1
render.threads_mode, render.threads = "FIXED", 2
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.color_depth = "8"
render.image_settings.compression = 12
render.use_stamp_filename = False
render.use_motion_blur = True
render.motion_blur_shutter = 0.29
render.filepath = "//frames/shot_"
scene.eevee.taa_render_samples = 28
scene.eevee.motion_blur_steps = 1
scene.eevee.shadow_ray_count = 4
scene.eevee.shadow_step_count = 8
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Blue hour")
scene.world.color = (0.05, 0.082, 0.16)


def collection(name):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


earth = collection("01 · Night atlas")
china = collection("02 · Bone china")
silver = collection("03 · Flatware")
stage = collection("04 · Slate and stars")
rig = collection("05 · Camera and light")


def add(group, name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.parent = parent
    return obj


def mesh(group, name, vertices, faces, material, parent=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    data.materials.append(material)
    if smooth:
        data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    return add(group, name, data, parent)


def srgb(hex_code):
    return tuple((a / 255) ** 2.2 for a in bytes.fromhex(hex_code)) + (1.0,)


def metal(name, tint, metallic, roughness, coat=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = srgb(tint)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Coat Weight"].default_value = coat
    return m


def emissive(name, color, strength):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    tree = m.node_tree
    tree.nodes.clear()
    glow = node(tree, "Emission", -120, 20)
    glow.inputs["Color"].default_value = m.diffuse_color
    glow.inputs["Strength"].default_value = strength
    tree.links.new(glow.outputs[0], node(tree, "OutputMaterial", 150, 20).inputs[0])
    return m


def node(tree, kind, x, y):
    n = tree.nodes.new("ShaderNode" + kind)
    n.location = x, y
    return n


def feed(tree, inp, data):
    if isinstance(data, bpy.types.NodeSocket):
        tree.links.new(data, inp)
    else:
        inp.default_value = data


def vector(tree, op, a, b, x, y):
    n = node(tree, "VectorMath", x, y)
    n.operation = op
    feed(tree, n.inputs[0], a)
    if b is not None:
        feed(tree, n.inputs[3 if op == "SCALE" else 1], b)
    return n.outputs["Value" if op in {"LENGTH", "DOT_PRODUCT", "DISTANCE"} else "Vector"]


def ramp(tree, value, keys, x, y):
    n = node(tree, "ValToRGB", x, y)
    n.color_ramp.interpolation = "EASE"
    colors = n.color_ramp.elements
    colors.remove(colors[1])
    for i, (position, color) in enumerate(keys):
        e = colors.new(position) if i else colors[0]
        e.position = position
        e.color = srgb(color) if isinstance(color, str) else (*color, 1)
    feed(tree, n.inputs[0], value)
    return n.outputs[0]


def mix(tree, mode, a, b, factor, x, y):
    n = node(tree, "MixRGB", x, y)
    n.blend_type = mode
    for i, value in enumerate([factor, a, b]):
        feed(tree, n.inputs[i], value)
    return n.outputs[0]


def bump(tree, p, height, strength, distance, x, y):
    n = node(tree, "Bump", x, y)
    n.inputs["Strength"].default_value = strength
    n.inputs["Distance"].default_value = distance
    feed(tree, n.inputs["Height"], height)
    feed(tree, p.inputs["Normal"], n.outputs[0])


def noise(tree, vector_input, scale, x, y):
    n = node(tree, "TexNoise", x, y)
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 2
    feed(tree, n.inputs[0], vector_input)
    return n.outputs[0]


atlas = bpy.data.images.new("Natural Earth · shaded relief", width=1, height=1)
atlas.source = "FILE"
atlas.filepath = "//atlas.png"
atlas_bytes = atlas_file.read_bytes()
atlas.pack(data=atlas_bytes, data_len=len(atlas_bytes))
scene["atlas_sha256"] = hashlib.sha256(atlas_bytes).hexdigest()
scene["stores_sha256"] = hashlib.sha256(stores_file.read_bytes()).hexdigest()

axis = add(earth, "Obliquity")
axis.location = CENTER
axis.rotation_euler.y = radians(-12)
globe = add(earth, "Sidereal turn", parent=axis)


def globe_material():
    mat = metal("Pelagic enamel", "1b4364", 0.055, 0.33, 0.046)
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    p.inputs["Specular IOR Level"].default_value = 0.19
    p.inputs["Coat Roughness"].default_value = 0.25
    tex = node(tree, "TexImage", -1280, 340)
    tex.image = atlas
    color = tex.outputs[0]
    rgb = vector(tree, "MULTIPLY", color, (0.89, 1.42, 1.85), -925, 280)
    feed(tree, p.inputs["Base Color"], rgb)
    # A thin blue limb sits above a dimly emissive relief. The reflected
    # soft boxes stay separate in the enamel's specular and coat lobes.
    edge = node(tree, "LayerWeight", -1260, -80)
    scatter = ramp(tree, edge.outputs["Facing"], [
        (0, (0, 0, 0)), (0.44, (0, 0.006, 0.018)), (0.76, (0.012, 0.10, 0.23)),
        (0.93, (0.12, 0.64, 1.42)), (1.0, (1.14, 3.1, 4.3)),
    ], -940, -90)
    # Suppress atmosphere where the porcelain occludes the sky. The lower
    # arc now rolls into the contact shadow instead of glowing through it.
    world = node(tree, "NewGeometry", -1700, -420)
    coord = node(tree, "SeparateXYZ", -1490, -460)
    feed(tree, coord.inputs[0], world.outputs["Position"])
    cover = ramp(tree, coord.outputs["Z"], [
        (0.16, "030508"), (0.32, "203e50"), (0.62, "c0e7ff"), (0.79, "ffffff"),
    ], -1180, -510)
    scatter = mix(tree, "MULTIPLY", scatter, cover, 1.0, -635, -20)
    luminous = mix(tree, "ADD", scatter, rgb, 0.48, -360, 190)
    feed(tree, p.inputs["Emission Color"], luminous)
    p.inputs["Emission Strength"].default_value = 1.0
    bump(tree, p, color, 0.36, 0.011, -470, -390)
    return mat


def xyz(lat, lon, radius=1):
    lat, lon = radians(lat), radians(lon)
    return (radius * sin(lon) * cos(lat), -radius * cos(lon) * cos(lat), radius * sin(lat))


def build_globe():
    nx, ny = 640, 320
    points = [xyz(j * 180 / ny - 90, i * 360 / nx - 180)
              for j in range(ny + 1) for i in range(nx + 1)]
    faces = [(k, k + 1, k + nx + 2, k + nx + 1)
             for j in range(ny) for i in range(nx) for k in [j * (nx + 1) + i]]
    sphere = mesh(earth, "Natural Earth · 1:10m", points, faces, globe_material(), globe)
    data = sphere.data
    uv = data.uv_layers.new()
    indices = np.empty(len(data.loops), dtype=np.int32)
    data.loops.foreach_get("vertex_index", indices)
    coords = np.column_stack(((indices % (nx + 1)) / nx, (indices // (nx + 1)) / ny))
    uv.data.foreach_set("uv", coords.astype(np.float32).ravel())
    grid = bpy.data.curves.new("Gold wire · 30°", "CURVE")
    grid.dimensions = "3D"
    grid.bevel_depth = 0.00032
    grid.bevel_resolution = 1
    grid.materials.append(emissive("Electrum inlay", (1, 0.61, 0.21), 0.68))
    add(earth, "Graticule", grid, globe)
    for i in range(11):
        if i < 5:
            line = [xyz(30 * (i - 2), j / 2, 1.00016) for j in range(720)]
        else:
            line = [xyz(j / 2, 30 * (i - 5), 1.00016) for j in range(720)]
        spline = grid.splines.new("POLY")
        spline.points.add(len(line) - 1)
        spline.points.foreach_set("co", [v for point in line for v in (*point, 1)])
        spline.use_cyclic_u = True


def build_lights_map():
    # Each pin is tangent to the surface. Collocated shops retain individual
    # polygons. The very small height offset prevents coplanar depth fighting.
    groups = {"mcd": [], "kfc": []}
    with stores_file.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            groups[row["brand"]].append((float(row["lat"]), float(row["lon"])))
    for brand, name, tint in [
        ("mcd", "McDonald’s", (1, 0.56, 0.025)),
        ("kfc", "KFC", (1, 0.021, 0.008)),
    ]:
        locations = groups[brand]
        unit = np.array([xyz(lat, lon) for lat, lon in locations])
        east = np.cross((0, 0, 1), unit)
        east /= np.linalg.norm(east, axis=1, keepdims=True)
        north = np.cross(unit, east)
        angles = (np.arange(6) * pi / 3)[:, None]
        disc = east[:, None] * np.cos(angles) + north[:, None] * np.sin(angles)
        center = unit * (1.00052 if brand == "mcd" else 1.00054)
        points = (center[:, None] + 0.00136 * disc).reshape(-1, 3)
        faces = np.arange(len(points)).reshape(-1, 6)
        mat = emissive(f"{name} · light", tint, 2.3)
        obj = mesh(earth, name, points.tolist(), faces.tolist(), mat, globe, False)
        obj["brand"] = brand
        obj["stores"] = len(locations)
        obj.visible_shadow = False


def scalar(tree, mode, a, b, x, y):
    n = node(tree, "Math", x, y)
    n.operation = mode
    feed(tree, n.inputs[0], a)
    if b is not None:
        feed(tree, n.inputs[1], b)
    return n.outputs[0]


def porcelain():
    mat = metal("Ivory · celadon glaze", "fff4df", 0.02, 0.265, 0.26)
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    p.inputs["Coat Roughness"].default_value = 0.23
    p.inputs["Specular IOR Level"].default_value = 0.32
    # Analytic reflection of the underside of the sphere in the level well.
    # This keeps the continents in register even when they are off camera.
    source = node(tree, "NewGeometry", -3650, 260)
    pos = source.outputs["Position"]
    rel = vector(tree, "SUBTRACT", pos, CENTER, -3400, 450)
    incident = vector(tree, "SCALE", source.outputs["Incoming"], -1, -3400, 150)
    ray = vector(tree, "REFLECT", incident, (0, 0, 1), -3200, 140)
    c = vector(tree, "DOT_PRODUCT", rel, ray, -2960, 350)
    closest = vector(tree, "SCALE", ray, c, -2740, 160)
    closest = vector(tree, "SUBTRACT", rel, closest, -2510, 360)
    radius = vector(tree, "LENGTH", closest, None, -2280, 360)
    squared = scalar(tree, "MULTIPLY", radius, radius, -2080, 380)
    half = scalar(tree, "SUBTRACT", 1, squared, -1890, 380)
    half = scalar(tree, "SQRT", half, None, -1690, 380)
    offset = vector(tree, "SCALE", ray, half, -1490, 400)
    point = vector(tree, "SUBTRACT", closest, offset, -1300, 430)
    # Rotate the world-space hit back to the atlas's equatorial frame.
    inverse = node(tree, "VectorRotate", -890, 390)
    inverse.rotation_type = "EULER_XYZ"
    inverse.invert = True
    feed(tree, inverse.inputs[0], point)
    inverse.inputs["Rotation"].default_value = (0, axis.rotation_euler.y, 0)
    turn = node(tree, "VectorRotate", -680, 390)
    turn.rotation_type = "Z_AXIS"
    feed(tree, turn.inputs[0], inverse.outputs[0])
    # Blender's equirectangular environment is centered on +X with -Y east.
    flip = vector(tree, "MULTIPLY", turn.outputs[0], (1, -1, 1), -455, 390)
    reflected = node(tree, "TexEnvironment", -245, 390)
    reflected.image = atlas
    feed(tree, reflected.inputs[0], flip)
    mask = ramp(tree, radius, [
        (0.1, "dddddd"), (0.91, "bbbbbb"), (0.975, "939393"), (1, "020202"),
    ], -1300, -200)
    radial = vector(tree, "DISTANCE", pos, (0, 0, PLATE_TOP), -2600, -330)
    glaze = ramp(tree, radial, [
        (0, "010409"), (0.25, "0d1b2e"), (0.59, "6badd5"), (0.94, "fff3df"),
    ], -900, -190)
    p.location = (520, 80)
    tree.nodes.get("Material Output").location = (830, 80)
    soft = vector(tree, "SCALE", reflected.outputs[0], 0.35, 70, 475)
    tint = mix(tree, "MIX", glaze, soft, mask, 150, 210)
    feed(tree, p.inputs["Base Color"], tint)
    mist = mix(tree, "MULTIPLY", mask, reflected.outputs[0], 1.0, 150, -110)
    feed(tree, p.inputs["Emission Color"], mist)
    p.inputs["Emission Strength"].default_value = 0.225
    grain = noise(tree, pos, 89, -580, -580)
    bump(tree, p, grain, 0.085, 0.0011, 90, -490)
    for frame in range(1, LAST + 1):
        turn.inputs["Angle"].default_value = pi / 2 + pose(frame)[8]
        turn.inputs["Angle"].keyframe_insert("default_value", frame=frame)
    return mat


gold = metal("Gilt · 24 carat", "ffbe60", 0.88, 0.205, 0.14)
steel = metal("Champagne steel", "f4e5cb", 0.88, 0.21, 0.09)
edge = metal("Knife · honed edge", "f2f4f8", 0.95, 0.125)


def lathe(name, profile, mat, steps=384):
    points = [(r * cos(2 * pi * j / steps), r * sin(2 * pi * j / steps), z)
              for r, z in profile for j in range(steps)]
    faces = []
    for i in range(len(profile) - 1):
        for j in range(steps):
            a = steps * i + j
            b = steps * i + (j + 1) % steps
            faces.append((a, a + steps, b + steps, b))
    return mesh(china, name, points, faces, mat)


def build_plate():
    body = [
        (0, PLATE_TOP), (0.8, PLATE_TOP), (0.92, 0.1608), (0.98, 0.164),
        (1.0, 0.167), (1.025, 0.173), (1.05, 0.181), (1.1, 0.203),
        (1.16, 0.225), (1.23, 0.243), (1.32, 0.26), (1.395, 0.269),
        (1.45, 0.274), (1.473, 0.276), (1.487, 0.275), (1.496, 0.27),
        (1.501, 0.262), (1.502, 0.252), (1.499, 0.243), (1.495, 0.236),
        (1.482, 0.228), (1.465, 0.222), (1.36, 0.204), (1.28, 0.189),
        (1.18, 0.168), (1.11, 0.144), (1.01, 0.102), (0.951, 0.086),
        (0.89, 0.074), (0.775, 0.065), (0.752, 0.056), (0.741, 0.044),
        (0.735, 0.009), (0.731, 0.003), (0.721, 0.001), (0.689, 0.001),
        (0.682, 0.003), (0.675, 0.01), (0.67, 0.041), (0.66, 0.051),
        (0.64, 0.055), (0, 0.055),
    ]
    lathe("Hand-thrown porcelain · foot, well and lip", body, porcelain())
    lathe("Water gilding · lip", [
        (1.457, 0.2752), (1.461, 0.276), (1.479, 0.277), (1.486, 0.2765),
        (1.496, 0.271), (1.502, 0.262), (1.503, 0.251), (1.502, 0.248),
    ], gold)
    lathe("Hairline · lip", [(1.418, 0.272), (1.425, 0.2728)], gold)
    lathe("Hairline · well", [(1.043, 0.1802), (1.052, 0.1827)], gold)
    # The tiny minute marks are a terrestrial scale carried onto the rim.
    points, faces = [], []
    for i in range(180):
        a = 2 * pi * i / 180
        length = 0.064 if i % 15 == 0 else 0.034 if i % 5 == 0 else 0.016
        width = 0.0023 if i % 5 == 0 else 0.0013
        k = len(points)
        for delta, s in [(length, -1), (0, -1), (0, 1), (length, 1)]:
            r = 1.403 - delta
            points.append((r * cos(a + s * width), r * sin(a + s * width),
                           0.2709 - delta * 0.115))
        faces.append((k, k + 1, k + 2, k + 3))
    mesh(china, "Graduated edge", points, faces, gold)


def forge(name, parent, profile, mat=steel, power=0.64):
    # Sections are y, half-width, height, half-thickness, and lateral offset.
    # A superellipse catches a long highlight on the flat and on both bevels.
    points, faces = [], []
    steps = 24
    for row in profile:
        y, w, z, h = row[:4]
        x = row[4] if len(row) > 4 else 0
        for j in range(steps):
            a = 2 * pi * j / steps
            u, v = cos(a), sin(a)
            points.append((x + w * np.sign(u) * abs(u) ** power, y,
                           z + h * np.sign(v) * abs(v) ** power))
    for i in range(len(profile) - 1):
        for j in range(steps):
            a = steps * i + j
            b = steps * i + (j + 1) % steps
            faces.append((a, a + steps, b + steps, b))
    faces += [tuple(range(steps)), tuple(reversed(range(len(points) - steps, len(points))))]
    obj = mesh(silver, name, points, faces, mat, parent)
    sub = obj.modifiers.new("Polish", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    return obj


def build_flatware():
    for knife, x, title in [(False, -1.71, "Dinner fork"), (True, 1.706, "Table knife")]:
        parent = add(silver, title)
        parent.location = (x, 0.043, 0)
        parent.rotation_euler.z = radians(0.8 if knife else -0.8)
        handle = [
            (-1.30, 0.008, 0.041, 0.007), (-1.294, 0.045, 0.041, 0.022),
            (-1.272, 0.078, 0.041, 0.032), (-1.231, 0.089, 0.041, 0.039),
            (-1.15, 0.09, 0.042, 0.042), (-0.98, 0.086, 0.047, 0.042),
            (-0.68, 0.075, 0.060, 0.037), (-0.4, 0.06, 0.075, 0.033),
            (-0.16, 0.046, 0.085, 0.029), (0, 0.044, 0.087, 0.027),
            (0.065, 0.045, 0.087, 0.027), (0.071, 0.045, 0.087, 0.026),
        ]
        forge("Handle", parent, handle, power=0.86)
        for y, width in [(-1.18, 0.091), (0.061, 0.046)]:
            z, thickness = (0.0418, 0.042) if y < 0 else (0.087, 0.028)
            forge("Gilt ferrule", parent, [
                (y + offset, width * scale, z, thickness * scale)
                for offset, scale in [(-0.015, 0.99), (-0.012, 1.015), (0.012, 1.015), (0.015, 1)]
            ], gold, 0.86)
        if knife:
            blade = [
                (0.066, 0.045, 0.087, 0.025, 0), (0.085, 0.05, 0.088, 0.022, -0.005),
                (0.10, 0.063, 0.088, 0.019, -0.018), (0.116, 0.085, 0.087, 0.015, -0.04),
                (0.15, 0.086, 0.086, 0.015, -0.041), (0.40, 0.084, 0.071, 0.014, -0.038),
                (0.84, 0.083, 0.039, 0.014, -0.035), (1.18, 0.081, 0.015, 0.013, -0.032),
                (1.26, 0.078, 0.012, 0.012, -0.029), (1.34, 0.062, 0.018, 0.011, -0.014),
                (1.40, 0.043, 0.025, 0.009, 0.002), (1.43, 0.025, 0.03, 0.006, 0.018),
                (1.44, 0.009, 0.032, 0.003, 0.03),
            ]
            forge("Forged blade", parent, blade, steel, 0.73)
            forge("Bevel", parent, [(y, 0.006, z + h * 0.32, h * 0.32, x - w + 0.005)
                                     for y, w, z, h, x in blade[3:]], edge)
        else:
            forge("Fork · shoulder", parent, [
                (0.066, 0.045, 0.087, 0.025), (0.105, 0.044, 0.087, 0.024),
                (0.27, 0.04, 0.088, 0.024), (0.45, 0.043, 0.087, 0.022),
                (0.56, 0.056, 0.076, 0.019), (0.622, 0.084, 0.055, 0.018),
                (0.695, 0.111, 0.029, 0.017), (0.765, 0.126, 0.018, 0.016),
                (0.80, 0.127, 0.016, 0.015), (0.808, 0.127, 0.016, 0.015),
            ])
            for i in range(4):
                offset = (i - 1.5) * 0.064
                forge(f"Tine {i + 1}", parent, [
                    (0.78, 0.032, 0.017, 0.015, offset), (0.817, 0.031, 0.016, 0.015, offset),
                    (0.84, 0.023, 0.017, 0.015, offset), (0.864, 0.021, 0.019, 0.015, offset),
                    (0.99, 0.019, 0.035, 0.013, offset), (1.18, 0.014, 0.082, 0.011, offset),
                    (1.26, 0.011, 0.11, 0.008, offset), (1.3, 0.005, 0.124, 0.004, offset),
                ])


def build_stage():
    # A single curved sweep gives the low opening angle a horizonless sky.
    arc = np.linspace(0, pi / 2, 64)
    yz = [(-14, 0), (-3, 0), (2.6, 0)]
    yz += [(4 + 4 * sin(a), 4 - 4 * cos(a)) for a in arc]
    yz += [(8, 18), (8, 38)]
    vertices = [(x, y, z) for y, z in yz for x in (-32, 32)]
    faces = [(i, i + 1, i + 3, i + 2) for i in range(0, 2 * len(yz) - 2, 2)]
    mat = metal("Ink · satin slate", "071329", 0, 0.46)
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    p.inputs["Specular IOR Level"].default_value = 0.125
    pos = node(tree, "TexCoord", -1900, 210).outputs["Object"]
    grain = noise(tree, pos, 105, -1370, -480)
    bump(tree, p, grain, 0.18, 0.0027, -400, -460)
    falloff = vector(tree, "DISTANCE", pos, (1.2, 4.5, 2.1), -1550, 10)
    falloff = scalar(tree, "MULTIPLY", falloff, 0.17, -1320, 80)
    blue = ramp(tree, falloff, [
        (0, "034578"), (0.52, "082c54"), (0.85, "071429"), (1, "030813"),
    ], -890, 90)
    feed(tree, p.inputs["Emission Color"], blue)
    p.inputs["Emission Strength"].default_value = 0.7
    # Broad contact attenuation supports the soft area-light shadows.
    ground = vector(tree, "LENGTH", pos, None, -1560, 370)
    ground = scalar(tree, "MULTIPLY", ground, 0.55, -1280, 420)
    color = ramp(tree, ground, [
        (0, "01040a"), (0.52, "020510"), (0.84, "061329"), (1, "061126"),
    ], -830, 480)
    feed(tree, p.inputs["Base Color"], color)
    mesh(stage, "Midnight sweep", vertices, faces, mat)
    rng = random.Random(2401)
    for count, size, intensity in [(1350, 0.0032, 3), (155, 0.005, 8)]:
        pts, polys = [], []
        for _ in range(count):
            x, y, z = rng.uniform(-6, 6), rng.uniform(2.7, 6.6), rng.uniform(2.6, 8)
            radius = size * rng.uniform(0.38, 1.5)
            k = len(pts)
            pts.extend([(x + radius * cos(j * pi / 3), y, z + radius * sin(j * pi / 3))
                        for j in range(6)])
            polys.append(tuple(range(k, k + 6)))
        mat = emissive("Starlight", (0.44, 0.74, 1.0), intensity)
        dust = mesh(stage, "Dust · high sky", pts, polys, mat, smooth=False)
        dust.visible_shadow = False


def light(name, position, target, energy, size, color, shadow=True):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy = energy
    data.color = color
    data.use_shadow = shadow
    obj = add(rig, name, data)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def key(item, frame, *properties):
    for name in properties:
        item.keyframe_insert(data_path=name, frame=frame)


def build_camera():
    camera = add(rig, "Pull back · 48 to 76 mm", bpy.data.cameras.new("Table portrait"))
    scene.camera = camera
    camera.data.dof.use_dof = True
    camera.data.dof.aperture_blades = 9
    camera.data.clip_start = 0.035
    camera.data.clip_end = 90
    for frame in range(1, LAST + 1):
        position, rotation, bank, lens, sx, sy, focus, aperture, longitude = pose(frame)
        globe.rotation_euler.z = -longitude
        camera.location = position
        camera.rotation_euler = rotation
        camera.rotation_euler.rotate_axis("Z", bank)
        camera.data.lens = lens
        camera.data.shift_x = sx
        camera.data.shift_y = sy
        camera.data.dof.focus_distance = focus
        camera.data.dof.aperture_fstop = aperture
        key(globe, frame, "rotation_euler")
        key(camera, frame, "location", "rotation_euler")
        key(camera.data, frame, "lens", "shift_x", "shift_y", "dof.focus_distance", "dof.aperture_fstop")
    for item in [globe, camera, camera.data]:
        for layer in item.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = "LINEAR"
    scene.timeline_markers.new("East Asia", frame=1)
    scene.timeline_markers.new("A table for one", frame=49)


def halation():
    tree = bpy.data.node_groups.new("Glints on enamel", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.location = (-360, 0)
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Size"].default_value = 0.38
    glare.inputs["Threshold"].default_value = 1.07
    glare.inputs["Strength"].default_value = 0.46
    output = tree.nodes.new("NodeGroupOutput")
    output.location = (310, 0)
    tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], output.inputs[0])


def save_scene():
    scene.frame_set(94)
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
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    assert atlas.packed_file and atlas.packed_files[0].filepath == "//atlas.png"
    assert not bpy.data.libraries
    assert not [path for path in bpy.utils.blend_paths() if path and not path.startswith("//")]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "shot.blend"), compress=True)


build_globe()
build_lights_map()
build_plate()
build_flatware()
build_stage()
build_camera()
light("Key · parchment", (-3.9, -2.5, 5.8), CENTER, 410, (3.8, 3.1), (1, 0.79, 0.61))
light("Apricot rim", (-2.6, 3, 4.4), CENTER, 585, (2.7, 1.2), (1, 0.52, 0.19))
light("Blue rim", (4.4, 2.6, 4.8), CENTER, 780, (1.4, 3.2), (0.20, 0.52, 1))
light("Window", (3.7, -2.5, 4), CENTER, 160, (3.2, 3.9), (0.62, 0.84, 1))
light("Ceiling bounce", (0.2, -5, 2.4), CENTER, 63, (5.3, 3.2), (1, 0.88, 0.78), False)
halation()
if args.proof:
    import runpy

    save_scene()
    bpy.ops.wm.open_mainfile(filepath=str(out / "shot.blend"))
    runpy.run_path(str(HERE / "verify.py"), run_name="__main__")
    scene = bpy.context.scene
    render = scene.render

if args.preview:
    target_dir = out / "preview"
    target_dir.mkdir(exist_ok=True)
    render.resolution_x, render.resolution_y = args.width, round(args.width * 9 / 16)
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        render.filepath = str(target_dir / f"key_{frame:04d}.png")
        print("PREVIEW", frame, flush=True)
        bpy.ops.render.render(write_still=True)
elif not args.proof:
    save_scene()
