"""Icefield • packed relief, illuminated survey cabinet and three hand-timed tracings."""

import json
import random
import sys
from math import cos, pi, sin
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Use a fresh background Blender with --factory-startup")
folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
survey = json.loads((folder / "survey.json").read_text())
poses = json.loads((folder / "camera.json").read_text())
anchors = np.array(survey["anchors"])
names = list("ABCDEFGH") + ["J1", "J2"]
frames = range(1, 769)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Ísland | The nine turns"
scene.frame_start, scene.frame_end = 1, 768
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.compression = 12
scene.render.filepath = "//frames/shot_"
scene.render.use_stamp_filename = False
scene.eevee.taa_render_samples = 16
scene.eevee.use_fast_gi = True
scene.eevee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
scene.eevee.fast_gi_distance = 0.43
scene.eevee.fast_gi_ray_count = 2
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.world = bpy.data.worlds.new("Blue hour")
scene.world.color = (0.126, 0.184, 0.274)
scene.view_settings.exposure = 0.34
scene["metres_per_unit"] = 1000
scene["attribution"] = survey["credit"]
scene["geography"] = (
    "ÍslandsDEM v1.0 and IS 50V • Náttúrufræðistofnun • CC BY 4.0 • cropped, exaggerated, coloured"
)
scene["routes_sha256"] = survey["source"]
R = random.Random(20568)
tau = 2 * pi


def group(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def add(name, data, parent=None):
    ob = bpy.data.objects.new(name, data)
    collection.objects.link(ob)
    ob.parent = parent
    return ob


def mesh(name, vertices, faces, mats, ids=None, parent=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    for m in mats:
        data.materials.append(m)
    if ids is not None:
        data.polygons.foreach_set("material_index", np.asarray(ids, dtype="i4"))
    if smooth:
        data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    return add(name, data, parent)


def node(tree, kind, x=0, y=0):
    n = tree.nodes.new("ShaderNode" + kind)
    n.location = (x, y)
    return n


def connect(tree, a, b):
    tree.links.new(a, b)


def base(name, color=(0.03, 0.055, 0.085)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    t = m.node_tree
    bs = t.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.location = (320, 0)
    t.nodes.get("Material Output").location = (690, 0)
    return m, t, bs


def enamel(name, color, metal=0.1, rough=0.32, emit=(0, 0, 0), coat=0.23):
    m, _t, b = base(name, color)
    for k, val in [
        ("Metallic", metal),
        ("Roughness", rough),
        ("Coat Weight", coat),
        ("Emission Color", (*emit, 1)),
        ("Emission Strength", 1.0),
    ]:
        b.inputs[k].default_value = val
    return m


def lamp(name, rgb):
    m, t, b = base(name, tuple(min(c, 1) for c in rgb))
    t.nodes.remove(b)
    e = node(t, "Emission", 320)
    e.inputs["Color"].default_value = (*rgb, 1)
    connect(t, e.outputs[0], t.nodes.get("Material Output").inputs[0])
    return m


def math_node(tree, kind, a, b, x, y):
    n = node(tree, "Math", x, y)
    n.operation = kind
    for k, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            connect(tree, v, n.inputs[k])
    return n.outputs[0]


def tint(tree, src, color, x, y):
    n = node(tree, "VectorMath", x, y)
    n.operation = "SCALE"
    n.inputs[0].default_value = color
    connect(tree, src, n.inputs["Scale"])
    return n.outputs[0]


def sum_rgb(tree, a, b, x, y):
    n = node(tree, "VectorMath", x, y)
    n.operation = "ADD"
    connect(tree, a, n.inputs[0])
    connect(tree, b, n.inputs[1])
    return n.outputs[0]


def ramp(tree, src, stops, x, y):
    n = node(tree, "ValToRGB", x, y)
    items = n.color_ramp.elements
    items.remove(items[1])
    for j, (factor, color) in enumerate(stops):
        e = items.new(factor) if j else items[0]
        e.position = factor
        e.color = (*color, 1)
    connect(tree, src, n.inputs[0])
    return n.outputs[0]


def trace(name, pts, mat, radius=0.04, closed=False, parent=None, res=2):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_resolution = res
    data.bevel_depth = radius
    data.bevel_factor_mapping_end = "SPLINE"
    data.use_fill_caps = True
    spl = data.splines.new("POLY")
    spl.points.add(len(pts) - 1)
    co = np.ones((len(pts), 4), dtype="f4")
    co[:, :3] = pts
    spl.points.foreach_set("co", co.ravel())
    spl.use_cyclic_u = closed
    data.materials.append(mat)
    return add(name, data, parent)


def lathe(name, profile, mats, parent=None, n=36):
    verts = [(r * cos(tau * k / n), r * sin(tau * k / n), z) for r, z, i in profile for k in range(n)]
    faces = []
    ids = []
    for j in range(len(profile) - 1):
        for k in range(n):
            a = j * n + k
            b = j * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
            ids.append(profile[j][2])
    return mesh(name, verts, faces, mats, ids, parent, True)


def key(ob, attr, f, val):
    setattr(ob, attr, val)
    ob.keyframe_insert(attr, frame=f)


def size(ob, f, s):
    key(ob, "scale", f, (s,) * 3)


def visible(ob, f, state):
    for name in ("hide_viewport", "hide_render"):
        key(ob, name, f, not state)


def sun(name, vec, energy, color, shadow=True):
    data = bpy.data.lights.new(name, "SUN")
    ob = add(name, data)
    ob.location = Vector(vec) * 80
    ob.rotation_euler = Vector(vec).to_track_quat("Z", "Y").to_euler()
    data.energy = energy
    data.color = color
    data.angle = 0.16
    data.use_shadow = shadow
    return ob


def lens():
    ob = add("Moving survey lens", bpy.data.cameras.new("49 mm | wide detail"))
    ob.data.lens = poses[0]["lens"]
    ob.data.clip_start = 0.015
    ob.data.clip_end = 950
    ob.data.dof.use_dof = True
    ob.data.dof.aperture_blades = 8
    for f, p in enumerate(poses, 1):
        key(ob, "location", f, p["eye"])
        key(ob, "rotation_euler", f, p["rot"])
        key(ob.data.dof, "focus_distance", f, p["d"])
        key(ob.data.dof, "aperture_fstop", f, 4.0 / p["w"])
    return ob


def print_mat():
    m, t, b = base("Cartography | frost and harbour lights")

    def texture(name, y, raw=False):
        texture = node(t, "TexImage", -1200, y)
        data = (folder / (name + ".png")).read_bytes()
        img = bpy.data.images.new(name, width=1, height=1)
        img.source = "FILE"
        img.filepath = "//" + name + ".png"
        if raw:
            img.colorspace_settings.name = "Non-Color"
        img.pack(data=data, data_len=len(data))
        texture.image = img
        texture.extension = "EXTEND"
        return texture.outputs[0]

    albedo = texture("snow", 540)
    ambient = texture("night", 130, True)
    connect(t, albedo, b.inputs["Base Color"])
    sep = node(t, "SeparateColor", -865, 75)
    connect(t, ambient, sep.inputs[0])
    road = tint(t, sep.outputs[0], (0.69, 0.34, 0.11), -651, 190)
    shore = tint(t, sep.outputs[1], (0.025, 0.21, 0.38), -651, 10)
    lights = sum_rgb(t, road, shore, -385, 135)
    fill = node(t, "VectorMath", -510, 427)
    fill.operation = "SCALE"
    connect(t, albedo, fill.inputs[0])
    fill.inputs["Scale"].default_value = 0.32
    connect(t, sum_rgb(t, lights, fill.outputs[0], -110, 240), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    rough = math_node(t, "MULTIPLY", sep.outputs[2], -0.38, -520, -230)
    connect(t, math_node(t, "ADD", rough, 0.67, -310, -230), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.24
    bump = node(t, "Bump", -60, -280)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.038
    connect(t, albedo, bump.inputs["Height"])
    connect(t, bump.outputs[0], b.inputs["Normal"])
    return m


def terrain():
    z = np.load(folder / "height.npy")[::-1].copy()
    ny, nx = z.shape
    v, u = np.mgrid[:ny, :nx].astype("f4")
    x, y = survey["left"] + u * 0.1, -survey["top"] + v * 0.1
    # Rounded boundary in map space. Only the outer six kilometres are retessellated.
    inset = 5.0 - np.sqrt(np.maximum(0.0, 25.0 - np.maximum(0.0, np.abs(y) - 24.0) ** 2))
    x -= np.sign(x) * inset * np.clip((np.abs(x) - 46.0) / 6.0, 0.0, 1.0)
    u = np.clip((x + 52.0) * 10.0, 0.0, nx - 1)
    i = u.astype("i4")
    rows = v.astype("i4")
    z = z[rows, i] * (1 - (u - i)) + z[rows, np.minimum(i + 1, nx - 1)] * (u - i)
    xyz = np.stack([x, y, z], axis=2).astype("f4")
    ids = np.arange(nx * ny, dtype="i4").reshape(ny, nx)[:-1, :-1].copy()
    loops = np.stack([ids, ids + 1, ids + nx + 1, ids + nx], axis=2).ravel()
    geo = bpy.data.meshes.new("100 m | ISN93 Lambert")
    geo.vertices.add(nx * ny)
    geo.vertices.foreach_set("co", xyz.ravel())
    geo.loops.add(len(loops))
    geo.loops.foreach_set("vertex_index", loops)
    geo.polygons.add(ids.size)
    geo.polygons.foreach_set("loop_start", np.arange(0, len(loops), 4, dtype="i4"))
    geo.polygons.foreach_set("use_smooth", np.ones(ids.size, dtype=bool))
    geo.update(calc_edges=True)
    uv = geo.uv_layers.new(name="ISN93")
    uv.data.foreach_set(
        "uv", np.stack([u.ravel()[loops] / (nx - 1), v.ravel()[loops] / (ny - 1)], axis=1).ravel()
    )
    geo.materials.append(print_mat())
    ob = add("Reykjanes | Ísland • raised survey", geo)
    ob["vertical_exaggeration"] = survey["lift"]
    return np.concatenate((xyz[0, :-1], xyz[:-1, -1], xyz[-1, :0:-1], xyz[:0:-1, 0]))


def glacier():
    m, t, b = base("Firn | compressed air and blue seams")
    coord = node(t, "TexCoord", -1410, 280)
    anis = node(t, "VectorMath", -1220, 280)
    anis.operation = "MULTIPLY"
    anis.inputs[1].default_value = (84, 52, 2.1)
    connect(t, coord.outputs["Generated"], anis.inputs[0])
    noise = node(t, "TexNoise", -1010, 280)
    noise.inputs["Scale"].default_value = 1.9
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = 0.63
    connect(t, anis.outputs[0], noise.inputs[0])
    sep = node(t, "SeparateXYZ", -980, 10)
    connect(t, coord.outputs["Generated"], sep.inputs[0])
    combined = math_node(
        t,
        "ADD",
        math_node(t, "MULTIPLY", sep.outputs["Z"], 0.45, -745, -35),
        math_node(t, "MULTIPLY", noise.outputs[0], 0.68, -745, 260),
        -522,
        120,
    )
    col = ramp(
        t,
        combined,
        [
            (0.2, (0.005, 0.031, 0.063)),
            (0.37, (0.008, 0.089, 0.135)),
            (0.46, (0.017, 0.28, 0.355)),
            (0.535, (0.044, 0.46, 0.52)),
            (0.62, (0.155, 0.69, 0.74)),
            (0.82, (0.69, 0.93, 0.98)),
        ],
        -286,
        180,
    )
    connect(t, col, b.inputs["Base Color"])
    connect(t, col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.72
    b.inputs["Metallic"].default_value = 0.32
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 0.52
    bump = node(t, "Bump", -175, -226)
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.24
    connect(t, noise.outputs[0], bump.inputs["Height"])
    connect(t, bump.outputs[0], b.inputs["Normal"])
    return m


def layers(edge):
    n = len(edge)
    direction = edge[:, :2] - np.clip(edge[:, :2], (-47, -24), (47, 24))
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)

    def band(name, profile, mats):
        faces = []
        verts = []
        ids = []
        for j, (z, r, idx) in enumerate(profile):
            h = edge[:, 2] if z is None else np.full(n, z)
            verts.extend(np.column_stack((edge[:, :2] + direction * r, h)).tolist())
            if j < len(profile) - 1:
                for i in range(n):
                    a = j * n + i
                    b = j * n + (i + 1) % n
                    faces.append((a, b, b + n, a + n))
                    ids.append(idx)
        return mesh(name, verts, faces, mats, ids, smooth=True)

    band(
        "Glacier • cutaway",
        [(-4.58, -0.1, 0), (-4.4, 0, 0), (-0.29, 0, 0), (-0.12, 0.0, 0), (None, 0, 0)],
        [glacier()],
    )
    band(
        "Basalt • satin bezel",
        [
            (-6.35, -0.9, 0),
            (-6.17, -0.2, 0),
            (-6.11, 0.08, 1),
            (-5.90, 0.2, 1),
            (-5.81, 0.2, 0),
            (-5.74, 0.2, 0),
            (-4.84, 0.2, 0),
            (-4.75, 0.21, 1),
            (-4.56, 0.21, 1),
            (-4.45, 0.14, 1),
            (-4.42, -0.1, 0),
        ],
        [ink, brass],
    )
    for label, z, radius, mat in [
        ("Shelf light", -4.30, 0.063, arctic),
        ("Waterline", -0.17, 0.055, arctic),
        ("Tarnished gold", -5.38, 0.047, gilt),
    ]:
        pts = edge.copy()
        pts[:, 2] = z
        if z < -4.5:
            pts[:, :2] += direction * 0.21
        trace(label, pts, mat, radius, True, res=1)
    for i in range(3):
        pts = edge.copy()
        s = np.arange(n) * tau / n
        pts[:, 2] = (
            -1.25
            - i * 1.03
            + 0.215 * np.sin(14 * s + i * 0.38)
            + 0.14 * np.sin(27 * s + i * 0.14)
            + 0.028 * np.sin(178 * s)
        )
        trace("Strata | " + str(i + 1), pts, ice_line, 0.036, True, res=0)


def stars():
    # Small grains of refracted light behind the floating section.
    stars = [
        (
            R.uniform(-170, 170),
            R.uniform(-120, 400),
            R.uniform(-46, -10),
            R.uniform(0.028, 0.125),
            R.randrange(3),
        )
        for _ in range(750)
    ]
    points("Night | stars", stars, [arctic, glint, dim])
    m, t, b = base("Winter night | midnight blue")
    t.nodes.remove(b)
    tex = node(t, "TexCoord", -910, 12)
    n = node(t, "TexNoise", -681, 0)
    n.inputs["Scale"].default_value = 4
    n.inputs["Detail"].default_value = 2.0
    connect(t, tex.outputs["Generated"], n.inputs[0])
    col = ramp(
        t,
        n.outputs[0],
        [(0.21, (0.003, 0.007, 0.021)), (0.47, (0.007, 0.018, 0.046)), (0.84, (0.017, 0.073, 0.117))],
        -425,
        0,
    )
    e = node(t, "Emission", 30)
    connect(t, col, e.inputs[0])
    connect(t, e.outputs[0], t.nodes.get("Material Output").inputs[0])
    mesh(
        "Winter night",
        [(-650, -550, -77), (650, -550, -77), (650, 650, -77), (-650, 650, -77)],
        [(0, 1, 2, 3)],
        [m],
    )


def points(name, sites, mats):
    verts = []
    faces = []
    idx = []
    for x, y, z, r, i in sites:
        a = len(verts)
        verts.extend(
            [(x + r, y, z), (x, y + r, z), (x - r, y, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
        )
        for k in range(4):
            faces.extend([(a + k, a + (k + 1) % 4, a + 4), (a + (k + 1) % 4, a + k, a + 5)])
            idx.extend([i, i])
    return mesh(name, verts, faces, mats, idx)


def town():
    verts = []
    faces = []
    idx = []
    mats = [ink, enamel("Harbour | blue slate", (0.065, 0.17, 0.214)), red, snow, brass, glint, dim]
    for x, y, z in np.load(folder / "villages.npy").astype(float).tolist():
        if min((x - q[0]) ** 2 + (y - q[1]) ** 2 for q in anchors) < 0.042:
            continue
        if abs(x) > 15 and R.random() < 0.54:
            continue
        a = R.choice([0.15, 0.78, 1.24, -0.58]) + R.uniform(-0.18, 0.18)
        s = R.uniform(0.014, 0.033)
        h = s * R.uniform(1.63, 2.7)
        c, d = s * cos(a), s * sin(a)
        i = len(verts)
        body = R.choice((0, 1, 1, 1, 1, 1, 1, 2, 3, 3))
        roof = R.choice((0, 1, 1, 1, 1, 1, 1, 2, 3, 3, 3))

        def v(u, v, w, x=x, y=y, z=z, c=c, d=d):
            verts.append((x + u * c - v * d, y + u * d + v * c, z + w))

        for elev in (-0.19, h):
            for u, k in [(-1.45, -1), (1.45, -1), (1.45, 1), (-1.45, 1)]:
                v(u, k, elev)
        for u in (-1.45, 1.45):
            v(u, 0, h + s * 0.94)
        for j in range(4):
            faces.append(tuple(i + k for k in (j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j)))
            idx.append(body)
        for js, choice in [
            ((4, 5, 9, 8), roof),
            ((6, 7, 8, 9), roof),
            ((5, 6, 9), body),
            ((7, 4, 8), body),
        ]:
            faces.append(tuple(i + k for k in js))
            idx.append(choice)
        for u in (-0.71, 0.68):
            j = len(verts)
            for dx, dz in ((-0.24, 0.34), (0.24, 0.34), (0.24, 0.78), (-0.24, 0.78)):
                v(u + dx, -1.013, h * dz)
            faces.append((j, j + 1, j + 2, j + 3))
            idx.append(R.choice([5, 6, 6, 6]))
        if (x - 4.0) ** 2 + (y - 12.87) ** 2 < 11 or (x + 4.85) ** 2 + (y - 8.56) ** 2 < 13:
            # Window lights, doors, eaves and flues on the close-up cottages.
            def quad(a, b, c, d, material, v=v):
                j = len(verts)
                for local in (a, b, c, d):
                    v(*local)
                faces.append((j, j + 1, j + 2, j + 3))
                idx.append(material)

            for side in (-1, 1):
                e = 1.02 * side
                quad(
                    (-0.245, e, -0.01),
                    (0.245, e, -0.01),
                    (0.245, e, h * 0.65),
                    (-0.245, e, h * 0.65),
                    0,
                )
                for u in (-0.71, 0.68):
                    if side == 1:
                        quad(
                            (u - 0.22, e, h * 0.31),
                            (u + 0.22, e, h * 0.31),
                            (u + 0.22, e, h * 0.72),
                            (u - 0.22, e, h * 0.72),
                            6,
                        )
                    e2 = 1.035 * side
                    quad(
                        (u - 0.031, e2, h * 0.32),
                        (u + 0.031, e2, h * 0.32),
                        (u + 0.031, e2, h * 0.79),
                        (u - 0.031, e2, h * 0.79),
                        0,
                    )
                e = 1.134 * side
                quad(
                    (-1.57, e, h - 0.096 * s),
                    (1.57, e, h - 0.096 * s),
                    (1.57, 0.0, h + s),
                    (-1.57, 0.0, h + s),
                    roof,
                )
                quad(
                    (-1.57, e, h - 0.096 * s),
                    (1.57, e, h - 0.096 * s),
                    (1.57, e, h - 0.20 * s),
                    (-1.57, e, h - 0.20 * s),
                    3,
                )
                for k in (-1.0, 1.0):
                    a = 1.469 * side
                    quad(
                        (a, k * 0.45 - 0.19, h * 0.35),
                        (a, k * 0.45 + 0.19, h * 0.35),
                        (a, k * 0.45 + 0.19, h * 0.72),
                        (a, k * 0.45 - 0.19, h * 0.72),
                        6,
                    )
            chimney = [(0.64, 0.18), (0.94, 0.18), (0.94, 0.49), (0.64, 0.49)]
            for k in range(4):
                a, b = chimney[k], chimney[(k + 1) % 4]
                quad((*a, h), (*b, h), (*b, h + 1.39 * s), (*a, h + 1.39 * s), 0)
            quad(*[(*a, h + 1.4 * s) for a in chimney], 3)
    mesh("Harbours | painted houses", verts, faces, mats, idx)
    lights = [
        (x, y, z + 0.026, R.uniform(0.005, 0.015), R.choice([0, 0, 0, 1, 2]))
        for x, y, z in np.load(folder / "lanterns.npy").astype(float).tolist()
    ]
    points("Along the roads", lights, [dim, glint, arctic])


def glow():
    t = bpy.data.node_groups.new("Frost | halation", "CompositorNodeTree")
    scene.compositing_node_group = t
    t.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = t.nodes.new("CompositorNodeRLayers")
    layers.location = (-360, 0)
    glare = t.nodes.new("CompositorNodeGlare")
    for k, v in [("Type", "Fog Glow"), ("Size", 0.41), ("Strength", 0.51), ("Threshold", 1.35)]:
        glare.inputs[k].default_value = v
    out = t.nodes.new("NodeGroupOutput")
    out.location = (280, 0)
    connect(t, layers.outputs["Image"], glare.inputs[0])
    connect(t, glare.outputs[0], out.inputs[0])


def save():
    scene.frame_set(649)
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
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "shot.blend"), compress=True)


def circle(name, r, z, mat, wire, parent=None):
    return trace(
        name,
        [(r * cos(i * tau / 80), r * sin(i * tau / 80), z) for i in range(80)],
        mat,
        wire,
        True,
        parent,
        1,
    )


def bell(dt, duration):
    return max(0.0, 1.0 - abs(dt) / duration) ** 2


def fade(t):
    v = min(1.0, max(0.0, t))
    return v * v * (3.0 - 2.0 * v)


def echoes(label, point, beat, mat, span=18, ratio=1.0, z=0.11):
    ob = circle(label, 1.0, 0.0, mat, 0.04)
    ob.location = (*point[:2], point[2] + z)
    visible(ob, beat - 1, False)
    visible(ob, beat, True)
    visible(ob, beat + span, False)
    for dt in range(min(span, 769 - beat)):
        f = beat + dt
        w = poses[f - 1]["w"]
        u = dt / span
        radius = ratio * (0.026 + w * 0.0063) * (1.36 + 3.85 * (1.0 - (1 - u) ** 2))
        size(ob, f, radius)
        key(ob.data, "bevel_depth", f, 0.085 * (1 - u) ** 1.72 + 0.001)


def lighthouse(i):
    name = names[i]
    point = anchors[i]
    root = add(name + " • beacon", None)
    root.location = point
    root["store_id"] = survey["ids"][i]
    root.empty_display_size = 0.26
    mats = [ink, brass, snow, red, gilt, hot]
    profile = [
        (0.001, -0.4, 0),
        (0.85, -0.4, 0),
        (0.98, -0.04, 1),
        (1, 0.035, 1),
        (0.97, 0.13, 0),
        (0.9, 0.2, 0),
        (0.8, 0.24, 4),
        (0.76, 0.31, 4),
        (0.66, 0.36, 2),
        (0.59, 0.66, 3),
        (0.515, 1.0, 2),
        (0.437, 1.32, 0),
        (0.68, 1.34, 1),
        (0.72, 1.41, 4),
        (0.7, 1.5, 0),
        (0.5, 1.54, 5),
        (0.48, 1.58, 5),
        (0.48, 2.13, 5),
        (0.59, 2.15, 1),
        (0.65, 2.18, 4),
        (0.65, 2.23, 3),
        (0.56, 2.33, 3),
        (0.35, 2.54, 3),
        (0.2, 2.61, 1),
        (0.09, 2.65, 1),
        (0.08, 2.79, 4),
        (0.12, 2.83, 4),
        (0.105, 2.94, 4),
        (0.001, 3.0, 4),
    ]
    lathe(name + " • enamel lantern", profile, mats, root)
    circle(name + " • rim", 0.96, 0.16, hot, 0.047, root)
    for j in range(6):
        x, y = 0.49 * cos(tau * j / 6), 0.49 * sin(tau * j / 6)
        trace(name + " • mullion", [(x, y, 1.53), (x, y, 2.145)], brass, 0.034, parent=root, res=0)
    if name == "D":
        circle("D • brass handrail", 0.706, 1.76, gilt, 0.023, root)
        circle("D • sill", 0.704, 1.58, brass, 0.02, root)
        for j in range(12):
            x, y = 0.696 * cos(tau * j / 12), 0.696 * sin(tau * j / 12)
            trace("D • balcony", [(x, y, 1.45), (x, y, 1.765)], brass, 0.022, parent=root, res=1)
        for j in range(8):
            a = tau * j / 8.0
            trace(
                "D • roof seam",
                [
                    (r * cos(a), r * sin(a), z)
                    for r, z in ((0.65, 2.23), (0.56, 2.34), (0.35, 2.55), (0.2, 2.62), (0.082, 2.66))
                ],
                brass,
                0.011,
                parent=root,
                res=1,
            )
    d = bpy.data.lights.new(name + " • reflected light", "POINT")
    d.color = (1.0, 0.53, 0.19)
    d.use_shadow = False
    light = add(name + " • reflected light", d, root)
    light.location = (0, 0, 1.87)
    beats = []
    for rule, path in survey["paths"].items():
        f = path["beats"][path["order"].index(name)]
        beats.append(f)
        echoes(name + " | " + rule, point, f, pulses[rule])
    scales = []
    for f, p in enumerate(poses, 1):
        w = p["w"]
        accent = sum(bell(f - k - 2, 10) for k in beats)
        radius = min(0.78, 0.037 + w * 0.00625)
        s = radius * (1 + 0.51 * accent) * fade((f - beats[0] + 4) / 6)
        if name == "D":
            s *= 1 - 0.27 * fade((f - 373) / 11) * (f <= 384)
        if name in "EH":
            s *= 1 - 0.20 * fade((f - 684) / 28)
        size(root, f, max(1e-5, s))
        if f % 3 == 1 or f in (384, 385):
            key(d, "energy", f, 48 * s * s * (1.0 + accent))
            key(d, "shadow_soft_size", f, s * 0.83)
        scales.append(s)
    return scales


def wire_mat(name, colors):
    m, t, b = base(name, colors[0][1])
    t.nodes.remove(b)
    n = node(t, "LayerWeight", -441, 0)
    n.inputs["Blend"].default_value = 0.5
    out = ramp(t, n.outputs["Facing"], colors, -168, 0)
    e = node(t, "Emission", 200)
    connect(t, out, e.inputs[0])
    connect(t, e.outputs[0], t.nodes.get("Material Output").inputs[0])
    return m


def cord(pts):
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]


def piece(pts, dist, v):
    x = v * dist[-1]
    j = max(0, min(len(pts) - 2, int(np.searchsorted(dist, x, "right")) - 1))
    q = (x - dist[j]) / (dist[j + 1] - dist[j])
    return pts[j] + q * (pts[j + 1] - pts[j]), (j + q) / (len(pts) - 1)


def pen(rule, path):
    end = {"globe": 193, "baseline": 433, "strict": 769}[rule]
    bead = lathe(
        rule + " • travelling star",
        [(sin(k * pi / 16), -cos(k * pi / 16), 0) for k in range(17)],
        [hot],
        n=24,
    )
    visible(bead, path["beats"][0] - 1, False)
    visible(bead, path["beats"][0], True)
    visible(bead, path["beats"][-1] + 1, False)
    for j, leg in enumerate(path["legs"]):
        start, stop = path["beats"][j : j + 2]
        pts = np.array(leg["xyz"])
        dist = cord(pts)
        ob = trace(rule + " | " + leg["pair"], pts, wires[rule], 0.052, res=4)
        ob.data.bevel_factor_mapping_end = "SEGMENTS"
        ob["km"] = leg["km"]
        visible(ob, start, False)
        visible(ob, start + 1, True)
        visible(ob, end, False)
        for f in range(start, end):
            p = poses[f - 1]
            w = p["w"]
            r = 0.0024 + 0.00211 * w
            if rule == "globe":
                r *= 0.798
            fadeout = fade((end - f) / 10) if end < 769 else 1.0
            if rule == "strict":
                r *= 1.0 - 0.35 * fade((f - 690) / 33)
            key(ob.data, "bevel_depth", f, r * fadeout + 0.00005)
            if f <= stop:
                q = (f - start) / (stop - start)
                progress = q - 0.41 * sin(tau * q) / tau
                pos, v = piece(pts, dist, progress)
                key(ob.data, "bevel_factor_end", f, v)
                key(bead, "location", f, pos)
                size(bead, f, r * (2.7 + 1.05 * sin(pi * q)))
                trail[f - 1] = [float(k) for k in pos]
        if rule != "globe":
            arrows(rule, leg, pts, dist, start, stop, end)


def arrow(name, mat):
    # A raised two-colour chevron, its bearing is measured in the image plane.
    verts = []
    faces = []
    for i, (radius, z) in enumerate(((1.15, 0.0), (0.73, 0.02))):
        j = len(verts)
        verts.extend(
            [
                (radius * x, radius * y, z)
                for x, y in [
                    (-0.87, -0.86),
                    (-0.16, -0.86),
                    (1.0, 0),
                    (-0.16, 0.86),
                    (-0.87, 0.86),
                    (0.21, 0),
                ]
            ]
        )
        faces.extend([(j, j + 1, j + 2, j + 5), (j + 5, j + 2, j + 3, j + 4)])
    return mesh(name, verts, faces, [ink, mat], [0, 0, 1, 1])


def arrows(rule, leg, pts, dist, start, stop, end):
    # Spacing follows route distance. Fewer chevrons survive a pull-back.
    n = max(1, round(dist[-1] / 2.65))
    for j in range(n):
        u = (j + 0.5) / n
        pos, _ = piece(pts, dist, u)
        clearance = float(np.min(np.linalg.norm(anchors[:8, :2] - pos[:2], axis=1)))
        ob = arrow(rule + " | " + leg["pair"] + " bearing", pulses[rule])
        f0 = round(start + (stop - start) * u) + 3
        visible(ob, f0 - 1, False)
        visible(ob, f0, True)
        visible(ob, end, False)
        step = 0.025 / dist[-1]
        a, _ = piece(pts, dist, u - step)
        b, _ = piece(pts, dist, u + step)
        tangent = Vector(b - a)
        last = None
        for f in sorted({*range(f0, end, 4), end - 1, 384, 385}):
            if not f0 <= f < end:
                continue
            p = poses[f - 1]
            w = p["w"]
            # A short moving stream before the second departure emphasizes the old bearing.
            q = u
            if rule == "baseline" and f >= 385 and dist[-1] > 25.0:
                q = u + (0.9 * (f - 385) / 48.0 - 0.31) / n
                q = min(0.985, q)
                pos, _ = piece(pts, dist, q)
                spread = 0.28 / dist[-1]
                a, _ = piece(pts, dist, max(0, q - spread))
                b, _ = piece(pts, dist, min(1, q + spread))
                tangent = Vector(b - a)
                clearance = float(np.min(np.linalg.norm(anchors[:8, :2] - pos[:2], axis=1)))
            eye = Vector(p["eye"])
            toward = (eye - Vector(pos)).normalized()
            normal = toward.cross(tangent).normalized()
            along = normal.cross(toward)
            rot = (
                Matrix([along, normal, toward]).transposed().to_euler("XYZ", last)
                if last
                else Matrix([along, normal, toward]).transposed().to_euler()
            )
            last = rot
            s = (0.0064 * w + 0.005) * fade((f - f0) / 5) * fade((end - f) / 9)
            s *= fade((clearance / w - 0.009) * 90.0)
            if j % 3 != 1 and n > 1:
                s *= fade((44 - w) / 14)
            if j % 6 != 1 and n > 3:
                s *= fade((84 - w) / 18)
            if rule == "baseline" and f >= 385:
                s *= 1.0 + 0.30 * fade((f - 385) / 9)
            if rule == "strict":
                s *= 1 - fade((f - 691) / 24)
            key(ob, "location", f, Vector(pos) + toward * (w * 0.0038 + 0.009))
            key(ob, "rotation_euler", f, rot)
            size(ob, f, max(s, 0.00001))


def crossing(i, beat):
    point = anchors[i]
    label = names[i]
    h = 0.071
    spot = add(label + " • returned to", None)
    spot.location = (*point[:2], point[2] + h)
    circle(label + " • outer metal", 1.0, 0.0, ink, 0.142, spot)
    circle(label + " • vermilion lens", 1.0, 0.093, rose, 0.103, spot)
    circle(label + " • light edge", 1.176, 0.04, rose, 0.026, spot)
    lathe(
        label + " • ruby",
        [(sin(t * pi / 20) * 0.31, -cos(t * pi / 20) * 0.31, 0) for t in range(21)],
        [rose],
        spot,
    )
    for j in range(4):
        a = tau * j / 4
        trace(
            label + " • reticle",
            [(r * cos(a), r * sin(a), 0.1) for r in (0.80, 1.24)],
            rose,
            0.057,
            parent=spot,
        )
    echoes(label + " • once", point, beat, rose, 21, 1.31, h)
    echoes(label + " • twice", point, 757, rose, 18, 1.61, h)
    for f in range(beat - 4, 769):
        w = poses[f - 1]["w"]
        s = (
            (0.0124 * w + 0.023)
            * fade((f - beat + 4) / 6)
            * (1 + 0.41 * bell(f - beat - 2, 10) + 0.32 * bell(f - 757, 9))
        )
        size(spot, f, max(0.00001, s))
    visible_marker = [f >= beat for f in frames]
    return visible_marker


def write_labels():
    xy = []
    visible_rows = []
    dots = []
    usable = []
    terrain = scene.objects["Reykjanes | Ísland • raised survey"]
    tree = BVHTree.FromObject(terrain, bpy.context.evaluated_depsgraph_get())
    for f in frames:
        scene.frame_set(f)

        def pixel(pt):
            x, y, _d = world_to_camera_view(scene, scene.camera, Vector(pt))
            return [round(x * 3840, 2), round((1 - y) * 2160, 2)]

        row = []
        visibility = []
        safe = []
        for i, anchor in enumerate(anchors):
            pt = anchor.copy()
            pt[2] += scales[i][f - 1] * 1.84 if i < 8 else 0.071
            x, y = pixel(pt)
            row.append([x, y])
            on = scales[i][f - 1] > 0.0001 if i < 8 else scales[i][f - 1]
            ray = Vector(pt) - scene.camera.location
            clear = bool(
                on
                and 0 < x < 3840
                and 0 < y < 2160
                and (scene.camera.matrix_world.inverted() @ Vector(pt)).z < 0
                and tree.ray_cast(
                    scene.camera.location, ray.normalized(), max(0.001, ray.length - 0.003)
                )[0]
                is None
            )
            visibility.append(clear)
            safe.append(clear and 110 < x < 3730 and 135 < y < 1770 and (x > 1200 or y > 825))
        xy.append(row)
        visible_rows.append(visibility)
        usable.append(safe)
        dots.append(pixel(trail[f - 1]) if trail[f - 1] is not None else None)
    data = {
        "size": [3840, 2160],
        "fps": 24,
        "names": names,
        "xy": xy,
        "visible": visible_rows,
        "label_ok": usable,
        "tip": dots,
        "clips": [[1, 384, 12], [385, 768, 48]],
        "beats": {
            k: {"order": v["order"], "frames": v["beats"], "km": v["km"]}
            for k, v in survey["paths"].items()
        },
        "crossings": [709, 733, 757],
        "safe": [[140, 165, 1140, 770], [420, 1820, 3420, 2050]],
        "note": "1-based local frames. xy[f-1][index] in upper-left UHD pixels, projected lens centres and J1/J2 crosshairs.",
    }
    (folder / "labels.json").write_text(json.dumps(data, separators=(",", ":")))


def compass():
    # A brass grid-north rose mounted over open water. The map itself stays unobstructed.
    root = add("Grid north | pocket compass", None)
    root.location = (-27.0, 5.35, 0.045)
    metal = enamel("Compass | etched bronze", (0.42, 0.19, 0.032), 0.46, 0.26, (0.225, 0.113, 0.031))
    pearl = enamel("Compass | mother of pearl", (0.33, 0.49, 0.48), 0.57, 0.25, (0.125, 0.2, 0.19))
    for r, wire, material in [
        (2.74, 0.037, metal),
        (2.58, 0.014, metal),
        (1.96, 0.017, metal),
        (1.72, 0.021, pearl),
        (0.50, 0.026, metal),
    ]:
        circle("Horizon", r, 0, material, wire, root)
    faces = []
    verts = []
    idx = []
    for j in range(72):
        a = tau * j / 72
        h = 0.38 if j % 9 == 0 else (0.23 if j % 3 == 0 else 0.106)
        k = len(verts)
        for radius, da in [(2.58, -0.006), (2.58, 0.006), (2.58 - h, 0.006), (2.58 - h, -0.006)]:
            verts.append((radius * cos(a + da), radius * sin(a + da), 0.031))
        faces.append((k, k + 1, k + 2, k + 3))
        idx.append(0)
    for j in range(8):
        a = tau * j / 8
        h = 3.33 if j == 2 else (2.28 if j % 2 == 0 else 1.32)
        k = len(verts)
        for r, u, z in ((0.0, 0, 0.18), (0.44, 0.32, 0.10), (h, 0, 0.063), (0.44, -0.32, 0.10)):
            verts.append((r * cos(a) - u * sin(a), r * sin(a) + u * cos(a), z))
        faces.extend([(k, k + 2, k + 1), (k, k + 3, k + 2)])
        idx.extend([2 if j == 2 else 1, 0])
    mesh("Compass | wind rose", verts, faces, [metal, pearl, red], idx, root)
    lathe(
        "Compass | polar jewel",
        [(0.32, 0.14, 0), (0.31, 0.22, 0), (0.24, 0.24, 1), (0.15, 0.34, 1), (0.001, 0.38, 0)],
        [metal, pearl],
        root,
    )


def repeated_pass(i, beat):
    """Reprise each pass over a junction, in traversal order along the strict polyline."""
    point = anchors[i]
    passes = []
    for leg in survey["paths"]["strict"]["legs"]:
        pts = np.array(leg["xyz"])
        idx = np.flatnonzero(np.linalg.norm(pts[:, :2] - point[:2], axis=1) < 1.0e-6)
        for j in idx:
            dist = cord(pts)
            passes.append((pts, dist, dist[j]))
    assert len(passes) == 2
    for k, (pts, dist, target) in enumerate(passes):
        ob = lathe(
            names[i] + " • visit " + str(k + 1),
            [(sin(j * pi / 16), -cos(j * pi / 16), 0) for j in range(17)],
            [hot],
            n=20,
        )
        center = beat + 3 + 10 * k
        visible(ob, center - 9, False)
        visible(ob, center - 8, True)
        visible(ob, center + 9, False)
        for f in range(center - 8, center + 9):
            t = (f - center) / 8.0
            pos, _ = piece(pts, dist, np.clip((target + t * 0.69) / dist[-1], 0, 1))
            pos[2] += 0.061
            key(ob, "location", f, pos)
            size(ob, f, 0.057 * fade((1 - abs(t)) * 2.5) + 0.00001)
            ob["arrival"] = center


def navigation():
    global pulses, wires, hot, rose, scales, trail, collection
    hot = lamp("Beacon | halogen", (13.0, 7.5, 2.4))
    rose = lamp("Junction | rose", (3.7, 0.024, 0.01))
    pulses = {
        "globe": lamp("Moon | warm ivory", (4.3, 3.66, 2.31)),
        "baseline": lamp("Reykjanes | amber", (3.36, 0.88, 0.018)),
        "strict": lamp("Northern lights | mint", (0.027, 3.2, 1.95)),
    }
    wires = {
        "globe": wire_mat(
            "Great circle | white gold",
            [
                (0.0, (5.0, 4.25, 2.6)),
                (0.21, (3.0, 2.15, 0.96)),
                (0.44, (1.5, 0.95, 0.35)),
                (0.53, (0.78, 0.43, 0.16)),
                (1.0, (0.31, 0.16, 0.06)),
            ],
        ),
        "baseline": wire_mat(
            "By road | amber",
            [
                (0.0, (3.41, 0.82, 0.02)),
                (0.23, (2.7, 0.60, 0.008)),
                (0.38, (1.95, 0.42, 0.009)),
                (0.48, (0.82, 0.195, 0.01)),
                (1.0, (0.39, 0.084, 0.006)),
            ],
        ),
        "strict": wire_mat(
            "No edge twice | mint",
            [
                (0.0, (0.024, 3.14, 1.84)),
                (0.23, (0.009, 2.46, 1.51)),
                (0.38, (0.001, 1.38, 0.91)),
                (0.48, (0.004, 0.62, 0.37)),
                (1.0, (0.002, 0.24, 0.14)),
            ],
        ),
    }
    trail = [None] * 768
    scales = [lighthouse(i) for i in range(8)]
    for rule, path in survey["paths"].items():
        collection = group("03 • " + rule)
        for station, f in zip(path["order"], path["beats"]):
            scene.timeline_markers.new(rule + " • " + station, frame=f)
        pen(rule, path)
    collection = group("04 • Returning to the junction")
    for i, f in ((8, 709), (9, 733)):
        scene.timeline_markers.new(names[i], frame=f)
        scales.append(crossing(i, f))
        repeated_pass(i, f)
    scene.timeline_markers.new("Twice", frame=757)
    write_labels()


collection = group("00 • Camera and light")
scene.camera = lens()
sun("North Atlantic", (-0.65, 0.55, 0.57), 1.97, (1, 0.84, 0.675))
sun("Blue hour", (0.47, -0.75, 0.81), 0.88, (0.4, 0.71, 1), False)
ink = enamel("Basalt | black enamel", (0.009, 0.029, 0.055), 0.50, 0.28)
brass = enamel("Beaten copper", (0.81, 0.33, 0.094), 0.74, 0.26, (0.132, 0.049, 0.007))
gilt = enamel("Gilt brass", (0.9, 0.535, 0.17), 0.68, 0.25, (0.35, 0.15, 0.03))
red = enamel("Vermilion | fired glass", (0.75, 0.041, 0.012), 0.27, 0.19, (0.17, 0.008, 0.002))
snow = enamel("Porcelain | snow", (0.80, 0.84, 0.81), 0.12, 0.24)
arctic = lamp("Cold | polar star", (0.54, 1.65, 2.2))
glint = lamp("Warm | car lights", (2.75, 1.32, 0.41))
dim = lamp("Warm | kettle", (1.12, 0.45, 0.14))
ice_line = lamp("Firn | seam", (0.093, 0.47, 0.56))
collection = group("01 • Land and water")
edge = terrain()
layers(edge)
stars()
town()
compass()
collection = group("02 • Navigation")
navigation()
glow()
save()
