"""Run with blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- DIR SIZE SAMPLES."""

import math
import random
import sys
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path

import bpy
from mathutils import Euler, Vector, noise

opts = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
out, size, n = (
    Path(opts[0] if opts else ".").resolve(),
    int(opts[1] if len(opts) > 1 else 1800),
    int(opts[2] if len(opts) > 2 else 32),
)
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(439)
rand = rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = n
s.cycles.max_bounces = 5
s.cycles.use_denoising = True
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = 0.025
s.render.threads_mode = "FIXED"
s.render.threads = 2
s.render.resolution_x = s.render.resolution_y = size
s.render.resolution_percentage = 100
s.render.film_transparent = True
s.render.use_stamp_filename = False
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGBA"
s.render.fps = 24
s.frame_end = 72
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = bpy.data.worlds.new("Porcelain studio")
s.world.color = (0.46, 0.49, 0.61)
bpy.context.preferences.filepaths.save_version = 0


def rgb(h):
    return tuple((x / 255) ** 2.2 for x in bytes.fromhex(h)) + (1,)


def material(name, base, rough=0.45, alt=None, freq=6, grain=0, coat=0):
    m = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgb(base)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = coat

    def texture(scale, y):
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.location = (-700, y)
        t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = 3.8
        t.inputs["Roughness"].default_value = 0.63
        return t.outputs["Fac"]

    if alt:
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.location = (-420, 240)
        for e, c, f in zip(r.color_ramp.elements, [base, alt], [0.29, 0.72]):
            e.color = rgb(c)
            e.position = f
        nt.links.new(texture(freq, 300), r.inputs["Fac"])
        nt.links.new(r.outputs[0], p.inputs["Base Color"])
    if grain:
        b = nt.nodes.new("ShaderNodeBump")
        b.location = (-370, -170)
        b.inputs["Distance"].default_value = grain
        b.inputs["Strength"].default_value = 0.38
        nt.links.new(texture(62, -130), b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def add(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data)
    collection.objects.link(o)
    o.parent = parent
    return o


def group(name):
    c = bpy.data.collections.new(name)
    s.collection.children.link(c)
    return c


def base(name, x):
    o = add(name)
    o.location.x = x
    o.empty_display_type = "CIRCLE"
    o.empty_display_size = 1.6
    for f, a in [(1, 0), (19, pi / 2), (37, pi), (55, 1.5 * pi), (73, tau)]:
        o.rotation_euler.z = a
        o.keyframe_insert(data_path="rotation_euler", frame=f)
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = "LINEAR"
    o.rotation_euler.z = 0
    return o


def mesh(name, verts, faces, m, smooth=True, sub=0, parent=None):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    o = add(name, d, parent or root)
    d.materials.append(m)
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(faces))
    if sub:
        mod = o.modifiers.new("Soft silhouette", "SUBSURF")
        mod.levels = mod.render_levels = sub
    return o


def lathe(name, profile, mat, adjust=None, steps=128, sub=1, closed=False):
    v, f = [], []
    for j, (r, z) in enumerate(profile):
        for i in range(steps):
            a = tau * i / steps
            R, Z = adjust(a, r, z, j) if adjust else (r, z)
            v.append((R * cos(a), R * sin(a), Z))
    # Smooth in profile space to avoid high-valence subdivision at the caps.
    if sub and not closed:
        import numpy as np

        values = np.asarray(v).reshape(-1, steps, 3)
        for _ in range(sub + 1):
            lo, hi = values[:-1], values[1:]
            values = np.stack(
                [lo * 0.75 + hi * 0.25, lo * 0.25 + hi * 0.75], axis=1
            ).reshape(-1, steps, 3)
        v = values.reshape(-1, 3).tolist()
        sub = 0
    for j in range(len(v) // steps if closed else len(v) // steps - 1):
        for i in range(steps):
            a, b = j * steps + i, j * steps + (i + 1) % steps
            f.append((a, b, (b + steps) % len(v), (a + steps) % len(v)))
    if not closed:
        f.extend([tuple(reversed(range(steps))), tuple(range(len(v) - steps, len(v)))])
    return mesh(name, v, f, mat, sub=sub)


def torus(title, r, z, width, m):
    return lathe(
        title,
        [
            (r + width * cos(tau * i / 16), z + width * sin(tau * i / 16))
            for i in range(16)
        ],
        m,
        sub=0,
        closed=True,
    )


def puff(v, f, pos, sc, rot, seg=12, L=7, deform=None):
    start = len(v)

    def point(u):
        return Vector(pos) + rot @ Vector([u[k] * sc[k] for k in range(3)])

    for j in range(1, L):
        b = -pi / 2 + pi * j / L
        for i in range(seg):
            a = tau * i / seg
            u = Vector((cos(a) * cos(b), sin(a) * cos(b), sin(b)))
            v.append(point(deform(u) if deform else u))
    v.extend(
        [
            point(deform(u) if deform else u)
            for u in [Vector((0, 0, -1)), Vector((0, 0, 1))]
        ]
    )
    for j in range(L - 1):
        for i in range(seg):
            a = start + j * seg + i
            b = start + j * seg + (i + 1) % seg
            if j == 0:
                f.append((b, a, len(v) - 2))
            if j == L - 2:
                f.append((a, b, len(v) - 1))
            else:
                f.append((a, b, b + seg, a + seg))


def rot(*xyz):
    return Euler(xyz).to_matrix()


brioche = material("Egg wash · toasted honey", "ae460e", 0.36, "ffb444", 4, 0.011, 0.16)
bread = material("Baked bun shoulder", "d97518", 0.44, "ffc86c", 9, 0.012)
sesame = material("Sesame · ivory", "ffdfa0", 0.41)
meat = material("Maillard crust", "351208", 0.43, "984320", 14, 0.052, 0.19)
leaf = material("Butterhead · lime", "328413", 0.36, "b4e82b", 5, 0.009, 0.1)
tomato = material("Vine tomato", "ba1006", 0.29, "ff3516", 6, 0.004, 0.24)
cheese = material("Cheddar", "ffa006", 0.34, "ffcb17", 4, 0.004, 0.14)
mayo = material("Aioli", "fff0bb", 0.28, coat=0.2)
pickle = material("Cornichon", "325a06", 0.3, "b5c02c", 5, 0.009, 0.21)
onion = material("Red onion", "96286c", 0.32, "f6b8ec", 6, 0.005)
collection = group("01 · Double sesame")
root = base("Turntable • brioche", -2.65)
lathe(
    "Lower bun",
    [
        (0.12, 0.02),
        (1.01, 0.02),
        (1.15, 0.06),
        (1.235, 0.18),
        (1.22, 0.31),
        (1.15, 0.37),
        (0.2, 0.37),
    ],
    bread,
)


def lettuce(z, p):
    def wave(a, r, h, i):
        t = (r / 1.39) ** 4
        return r + t * (
            0.09 * sin(7 * a + p) + 0.05 * sin(13 * a) + 0.02 * cos(41 * a)
        ), h + t * (
            0.058 * sin(8 * a + p)
            + 0.035 * sin(19 * a)
            + 0.02 * cos(37 * a + p)
            + 0.014 * sin(71 * a)
        )

    lathe(
        "Frilled butterhead",
        [
            (0.18, z),
            (0.89, z),
            (1.21, z + 0.04),
            (1.375, z - 0.06),
            (1.4, z - 0.02),
            (1.25, z + 0.105),
            (0.93, z + 0.08),
            (0.18, z + 0.07),
        ],
        leaf,
        wave,
        320,
        2,
    )


def slice_round(title, h, r, d, m, p):
    def wav(a, R, z, i):
        t = R / r
        return R + t * (
            0.021 * sin(7 * a + p) + 0.01 * sin(15 * a) + 0.008 * sin(27 * a + p)
        ), z + t * 0.019 * cos(5 * a + p)

    lathe(
        title,
        [
            (0.12, h),
            (0.9 * r, h),
            (r, h + 0.018),
            (r, h + d * 0.6),
            (r * 0.98, h + d),
            (0.89 * r, h + d),
            (0.16, h + d),
        ],
        m,
        wav,
    )


def patty(h, p):
    def grill(a, r, z, j):
        u = Vector((cos(a) * r, sin(a) * r, z))
        return r + r * (
            0.024 * sin(5 * a + p)
            + 0.047 * noise.noise(u * 7)
            + 0.023 * noise.noise(u * 16)
        ), z + 0.049 * noise.noise(u * 6)

    lathe(
        "Flame-grilled patty",
        [(0.1, h), (0.94, h), (1.17, h + 0.02), (1.24, h + 0.064)]
        + [(1.265, h + 0.08 + 0.015 * i) for i in range(10)]
        + [(1.2, h + 0.28), (1, h + 0.3), (0.1, h + 0.3)],
        meat,
        grill,
        280,
    )


def melt(h, p):
    def drape(a, r, z, j):
        R = r / ((cos(a + p) ** 12 + sin(a + p) ** 12) ** (1 / 12))
        d = max(0, R - 1.237)
        return R - 0.57 * d * d, h + 0.062 + z - 2.6 * d * d + 0.018 * sin(5 * a + p)

    lathe(
        "Soft cheddar corners",
        [
            (0.2, 0),
            (0.9, 0),
            (1.165, 0),
            (1.17, 0.04),
            (1.145, 0.054),
            (0.96, 0.054),
            (0.18, 0.054),
        ],
        cheese,
        drape,
        192,
        2,
    )


lettuce(0.34, 0.2)
patty(0.47, 1)
melt(0.752, 0.34)
for i in range(3):
    ring = torus("Onion curl", 0.705, 0.84, 0.051, onion)
    ring.location = (0.47 * cos(i * tau / 3), 0.47 * sin(i * tau / 3), i * 0.01)
patty(0.87, 4)
melt(1.15, 1.16)
slice_round("Tomato", 1.258, 1.224, 0.15, tomato, 3)
lettuce(1.426, 2.4)
for i in range(7):
    a = i * tau / 7
    piece = lathe(
        "Dill slice",
        [(0.05, 0), (0.33, 0), (0.39, 0.02), (0.39, 0.1), (0.33, 0.105), (0.04, 0.105)],
        pickle,
        lambda a, r, z, j: (r + 0.021 * cos(16 * a), z),
    )
    piece.location = (0.816 * cos(a), 0.816 * sin(a), 1.46)
    piece.rotation_euler = (0.042 * cos(a), 0.081 * sin(a), a)


def drip(a, r, z, j):
    t = sum(exp(-90 * (1 - cos(a - w))) for w in [-1.18, 0.27, 1.6, 3.55])
    return r + 0.068 * t * r, z - 0.135 * t * r**3


lathe(
    "Aioli ribbons",
    [(0.14, 1.51), (1.12, 1.51), (1.19, 1.55), (1.14, 1.625), (0.2, 1.64)],
    mayo,
    drip,
)
lathe(
    "Soft crumb",
    [(0.1, 1.57), (1.2, 1.57), (1.27, 1.63), (1.245, 1.74), (0.3, 1.78)],
    bread,
)
lathe(
    "Glazed sesame crown",
    [(0.12, 1.65), (1.18, 1.65), (1.28, 1.68)]
    + [(1.28 * cos(t * pi / 48), 1.69 + 0.75 * sin(t * pi / 48)) for t in range(1, 24)],
    brioche,
)
v, f = [], []
spots = []
for i in range(600):
    a, b = rand(0, tau), math.acos(rand(0.25, 1))
    pos = Vector((1.28 * sin(b) * cos(a), 1.28 * sin(b) * sin(a), 1.69 + 0.75 * cos(b)))
    if any((pos - q).length < 0.127 for q in spots):
        continue
    spots.append(pos)
    normal = Vector(
        (pos.x / 1.28**2, pos.y / 1.28**2, (pos.z - 1.69) / 0.75**2)
    ).normalized()
    puff(
        v,
        f,
        pos + normal * 0.009,
        (0.064, 0.028, 0.021),
        normal.to_track_quat("Z", "Y").to_matrix() @ rot(0, 0, rand(0, tau)),
    )
    if len(spots) >= 108:
        break
mesh("Hand-scattered sesame", v, f, sesame)
collection = group("02 · Crispy bucket")
root = base("Turntable • chicken", 2.65)
white = material("Cream paper", "ffefd7", 0.47, grain=0.002)
red = material("Vermilion letterpress", "dd140d", 0.4, grain=0.002, coat=0.1)
rim = material("Rolled paper", "fffaeb", 0.34, grain=0.004)
crust = material("Double-fried batter", "89370c", 0.51, "fa9c27", 7, 0.037, 0.065)
crumbs = [
    material("Flake " + str(i), c, 0.49, d, 21, 0.024, 0.07)
    for i, (c, d) in enumerate(
        [("a43a07", "e78212"), ("c65409", "ffb742"), ("b94a08", "fca126")]
    )
]
bone = material("Bone · ivory", "f6dfb2", 0.42, "fff7e1", 5, 0.006)
bucket = lathe(
    "Candy stripe carton",
    [
        (0.1, 0.08),
        (0.93, 0.08),
        (0.93, 0.04),
        (0.967, 0.04),
        (0.98, 0.12),
        (1.2, 1.75),
        (1.215, 1.81),
        (1.166, 1.81),
        (0.915, 0.17),
        (0.1, 0.17),
    ],
    white,
    steps=240,
    sub=0,
)
bucket.data.materials.append(red)
for i, face in enumerate(bucket.data.polygons):
    if 4 * 240 <= i < 5 * 240:
        face.material_index = (i // 12) % 2
torus("Rolled rim", 1.196, 1.8, 0.047, rim)
torus("Base seam", 0.955, 0.049, 0.03, white)
torus("Rim shadow line", 1.192, 1.735, 0.009, red)


def chicken(num, pos, axis, w, h, stick):
    pos = Vector(pos)
    axis = Vector(axis).normalized()
    M = axis.to_track_quat("Z", "Y").to_matrix()
    phase = Vector((0, num * 2, 0))

    def shape(u):
        breadth = 1 - (0.36 if stick else 0.1) * u.z
        r = (
            1
            + 0.17 * noise.noise(u * 2.2 + phase)
            + 0.095 * noise.noise(u * 6 + phase)
            + 0.05 * noise.noise(u * 15 + phase)
        )
        return Vector((u.x * breadth, u.y * breadth * 0.91, u.z)) * r

    v, f = [], []
    puff(v, f, pos, (w, w, h), M, 100, 64, shape)
    mesh(f"Crispy piece {num:02d}", v, f, crust)
    if stick:
        v, f = [], []
        for x, y, z, r, t, l in [
            (0, 0, h + 0.08, 0.096, 0.09, 0.28),
            (0.06, 0, h + 0.31, 0.093, 0.107, 0.094),
            (-0.06, 0, h + 0.31, 0.093, 0.107, 0.094),
        ]:
            puff(v, f, pos + M @ Vector((x, y, z)), (r, t, l), M, 28, 16)
        mesh(f"Bone {num:02d}", v, f, bone, sub=1)
    for k, m in enumerate(crumbs):
        v, f = [], []
        for j in range(260):
            a = rand(0, tau)
            b = rand(-1, 0.99)
            u = Vector((sqrt(1 - b * b) * cos(a), sqrt(1 - b * b) * sin(a), b))
            q = shape(u)
            p = pos + M @ Vector((q.x * w, q.y * w, q.z * h))
            if p.z < 1.86 and p.xy.length > 1.04 or p.z < 1.71:
                continue
            r = rand(0.024, 0.076) * (1 if k != 1 else 0.78)
            F = (
                M
                @ u.to_track_quat("Z", "Y").to_matrix()
                @ rot(rand(-1, 1), rand(-1, 1), a * 3)
            )
            puff(
                v,
                f,
                p,
                (r * rand(0.9, 1.7), r * rand(0.49, 0.96), 0.53 * r),
                F,
                6,
                4,
                lambda x: x * rand(0.62, 1.4),
            )
        if f:
            mesh(f"Fried flakes {num:02d}.{k:02d}", v, f, m)


for i, args in enumerate(
    [
        ((-0.69, 0.1, 2.12), (-0.61, 0.04, 0.86), 0.424, 0.71, True),
        ((0.14, 0.65, 2.13), (0.09, 0.63, 0.8), 0.44, 0.66, False),
        ((0.75, 0.21, 2.11), (0.66, 0.24, 0.86), 0.454, 0.64, True),
        ((0.55, -0.495, 1.994), (0.54, -0.53, 0.71), 0.45, 0.51, False),
        ((-0.215, -0.61, 2.015), (-0.08, -0.53, 0.89), 0.48, 0.475, False),
        ((0.03, -0.016, 2.355), (0.06, 0.01, 1), 0.475, 0.64, False),
    ]
):
    chicken(i, *args)
collection = group("03 · Studio")


def aim(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(name, loc, energy, width, hue):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "DISK"
    d.size = width
    d.energy = energy
    d.color = hue
    o = add(name, d)
    o.location = loc
    aim(o, (0, 0, 1.3))


light("Softbox · key", (-4, -5, 8), 880, 5, (1, 0.87, 0.72))
light("Softbox · fill", (5, -5, 4.5), 510, 5, (0.78, 0.88, 1))
light("Halo · amber", (1, 3.5, 6), 1150, 4, (1, 0.72, 0.41))
light("Cold edge", (-5, 1, 3.5), 250, 2, (0.51, 0.7, 1))


def camera(name, x, z, width, offset):
    d = bpy.data.cameras.new(name)
    d.type = "ORTHO"
    d.ortho_scale = width
    o = add(name, d)
    o.location = (x + offset, -10, z + 3.84)
    aim(o, (x, 0, z))
    return o


shots = {
    "burger": camera("Double sesame", -2.65, 1.16, 3.55, 3.1),
    "bucket": camera("Crispy bucket", 2.65, 1.446, 4.10, 3.1),
}
s.camera = camera("Both miniatures", 0, 1.44, 9.25, 0)
s.frame_set(1)
s.render.filepath = "//turntable/"
s.render.resolution_y = round(size * 0.54)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                space.params.directory = b"//"
            if space.type == "VIEW_3D":
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(out / "miniatures.blend"), compress=True)
s.render.resolution_y = size
for title, cam in shots.items():
    s.camera = cam
    s.render.filepath = str(out / (title + ".png"))
    bpy.ops.render.render(write_still=True)
