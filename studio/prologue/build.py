"""Build a self-contained seven-second EEVEE take from the two food collections."""

import argparse
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from motion import DROPS, FPS, LAST, compress, ease, lens, transform  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("destination", type=Path)
parser.add_argument("--preview", nargs="+", type=int, choices=range(1, LAST + 1))
parser.add_argument("--width", type=int, default=960)
parser.add_argument("--samples", type=int, default=6)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
out = args.destination.resolve()
out.mkdir(exist_ok=True, parents=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Prologue • 120 bpm"
scene.frame_start, scene.frame_end = 1, LAST
render = scene.render
render.fps = FPS
render.fps_base = 1
render.engine = "BLENDER_EEVEE"
render.resolution_x = 3840
render.resolution_y = 2160
render.resolution_percentage = 100
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.color_depth = "8"
render.image_settings.compression = 15
render.threads_mode = "FIXED"
render.threads = 2
render.film_transparent = False
render.use_stamp_filename = False
render.use_stamp_date = False
render.use_stamp_render_time = False
render.use_motion_blur = True
render.motion_blur_shutter = 0.32
render.filepath = "//frames/shot_"
scene.eevee.taa_render_samples = 32
scene.eevee.motion_blur_steps = 1
scene.eevee.shadow_ray_count = 4
scene.eevee.shadow_pool_size = "1536"
scene.eevee.shadow_step_count = 8
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0
scene.world = bpy.data.worlds.new("Deep indigo skylight")
scene.world.color = (0.048, 0.067, 0.14)

source = HERE.parent / "food" / "miniatures.blend"
# An ordinary append carries a weak reference to the originating file.
# Copy the two hierarchies locally, then unload the read-only source.
with bpy.data.libraries.load(str(source), link=True) as (available, local):
    local.collections = sorted(n for n in available.collections if n.startswith(("01", "02")))
local_meals = []
materials = {}
for source_group in local.collections:
    group = bpy.data.collections.new(source_group.name)
    scene.collection.children.link(group)
    members = {}
    for original in source_group.objects:
        duplicate = original.copy()
        group.objects.link(duplicate)
        members[original] = duplicate
        if original.type == "MESH":
            duplicate.data = original.data.copy()
            for i, material in enumerate(original.data.materials):
                if material not in materials:
                    materials[material] = material.copy()
                duplicate.data.materials[i] = materials[material]
    for original, duplicate in members.items():
        duplicate.parent = members.get(original.parent)
        duplicate.animation_data_clear()
    local_meals.append(group)
burger, bucket = local_meals
bpy.data.batch_remove(ids=list(bpy.data.libraries))
studio = bpy.data.collections.new("03 · Prologue / studio")
scene.collection.children.link(studio)


def add(name, data=None, collection=studio):
    item = bpy.data.objects.new(name, data)
    collection.objects.link(item)
    return item


def prepare(collection, name, x, y, base, angle):
    root = next(o for o in collection.objects if o.type == "EMPTY")
    root.animation_data_clear()
    root.name = name
    root.location = (x, y, -base)
    root.rotation_euler = (0, 0, radians(angle))
    return root


bread = prepare(burger, "Brioche • impact", 0, 0, 0.02, -20)
carton = prepare(bucket, "Carton", 2.27, 1.75, 0.019, -11)
# Keep the melted corners, their patty, and the onion garnish together.
# Every group has its own center of mass, retaining local source coordinates.
assembly = [
    ("Heel", ("Lower bun",)),
    ("Butterhead", ("Frilled butterhead",)),
    ("First grill", ("Flame-grilled patty", "Soft cheddar corners")),
    ("Second grill", ("Flame-grilled patty.001", "Soft cheddar corners.001", "Onion curl*")),
    ("Tomato", ("Tomato",)),
    ("Pickles", ("Frilled butterhead.001", "Dill slice*")),
    ("Crown", ("Soft crumb", "Glazed sesame crown", "Hand-scattered sesame", "Aioli ribbons")),
]
layers = []
for i, (title, members) in enumerate(assembly):
    layer = add(f"{i + 1:02} • {title}", collection=burger)
    layer.empty_display_type = "PLAIN_AXES"
    layer.empty_display_size = 0.24
    layer.parent = bread
    layers.append(layer)
    for pattern in members:
        matches = [o for o in burger.objects if o.name.startswith(pattern[:-1])] if (
            pattern.endswith("*")
        ) else [burger.objects[pattern]]
        assert matches
        for child in matches:
            child.parent = layer
            child.location.z -= DROPS[i][2]
    scene.timeline_markers.new(title, frame=1 + round(DROPS[i][0] * FPS))
assert all(o.parent in layers for o in burger.objects if o.type == "MESH")


def rgb(code):
    return tuple((v / 255) ** 2.2 for v in bytes.fromhex(code)) + (1,)


def node(tree, name, x, y):
    n = tree.nodes.new("ShaderNode" + name)
    n.location = (x, y)
    return n


def ramp(tree, socket, a, b, x, y):
    n = node(tree, "ValToRGB", x, y)
    for e, (level, value) in zip(n.color_ramp.elements, (a, b)):
        e.position = level
        e.color = rgb(value)
    n.color_ramp.interpolation = "EASE"
    tree.links.new(socket, n.inputs["Fac"])
    return n.outputs[0]


def bump(tree, source, output, amount, width, x, y):
    n = node(tree, "Bump", x, y)
    n.inputs["Distance"].default_value = width
    n.inputs["Strength"].default_value = amount
    if output.links:
        tree.links.new(output.links[0].from_socket, n.inputs["Normal"])
    tree.links.new(source, n.inputs["Height"])
    tree.links.new(n.outputs["Normal"], output)


def finish_food():
    # At macro scale the egg wash and individual toasted seeds need a finer
    # grain than the original turntable, especially along the silhouette.
    seeds = burger.objects["Hand-scattered sesame"]
    # Give each puff a tapered end, a shallow groove and a toasted seam.
    # The source generator writes a regular ring stack of 74 points per seed.
    co = np.empty(3 * len(seeds.data.vertices), dtype=np.float32)
    seeds.data.vertices.foreach_get("co", co)
    for piece in co.reshape(-1, 74, 3):
        center = piece.mean(axis=0)
        normal = piece[-1] - piece[-2]
        normal /= np.linalg.norm(normal)
        axis = piece[36] - piece[42]
        axis /= np.linalg.norm(axis)
        perp = np.cross(axis, normal)
        local = piece - center
        u, v, w = local @ axis, local @ perp, local @ normal
        taper = 1 + 0.35 * u / 0.064
        seam = np.exp(-np.square((v + 0.007) / 0.005)) * np.maximum(w, 0) * 0.26
        piece += np.outer(v * (taper - 1) * 1.22, perp)
        piece += np.outer(w * (taper - 1) - seam - 0.007, normal)
    seeds.data.vertices.foreach_set("co", co)
    seeds.data.update()
    bevel = seeds.modifiers.new("Polished seeds", "SUBSURF")
    bevel.levels = 1
    bevel.render_levels = 2
    mat = seeds.active_material
    nt = mat.node_tree
    bs = nt.nodes.get("Principled BSDF")
    fleck = node(nt, "TexNoise", -680, 240)
    fleck.inputs["Scale"].default_value = 35
    base = ramp(nt, fleck.outputs["Fac"], (0.27, "c08b45"), (0.56, "fff1bc"), -360, 240)
    nt.links.new(base, bs.inputs["Base Color"])
    bump(nt, fleck.outputs["Fac"], bs.inputs["Normal"], 0.27, 0.003, -310, -120)
    bs.inputs["Roughness"].default_value = 0.38

    cap = burger.objects["Glazed sesame crown"]
    nt = cap.active_material.node_tree
    bs = nt.nodes.get("Principled BSDF")
    coords = node(nt, "TexCoord", -1210, -580)
    pores = node(nt, "TexVoronoi", -950, -580)
    pores.inputs["Scale"].default_value = 98
    nt.links.new(coords.outputs["Object"], pores.inputs["Vector"])
    fleck = ramp(nt, pores.outputs[0], (0.015, "262626"), (0.24, "eeeeee"), -630, -580)
    bump(nt, fleck, bs.inputs["Normal"], 0.38, 0.0023, -150, -490)
    bs.inputs["Roughness"].default_value = 0.4
    bs.inputs["Coat Weight"].default_value = 0.095


def stage():
    # One continuous floor-to-wall sweep, without a horizon behind the type.
    arc = [pi * i / 80 for i in range(41)]
    profile = [(y, 0) for y in (-30, -4)] + [
        (4 + 4 * sin(a), 4 * (1 - cos(a))) for a in arc
    ] + [(8, 14), (8, 25)]
    verts = [(x, y, z) for y, z in profile for x in (-35, 35)]
    faces = [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)]
    data = bpy.data.meshes.new("Seamless sweep")
    data.from_pydata(verts, [], faces)
    data.polygons.foreach_set("use_smooth", [True] * len(faces))
    add("Slate infinity", data)
    mat = bpy.data.materials.new("Midnight • frosted blue")
    data.materials.append(mat)
    nt = mat.node_tree
    bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = rgb("050d1c")
    bs.inputs["Roughness"].default_value = 0.48
    bs.inputs["Specular IOR Level"].default_value = 0.085
    pos = node(nt, "TexCoord", -1250, 160).outputs["Object"]
    dist = node(nt, "VectorMath", -950, 120)
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (1.7, 5.8, 2.0)
    nt.links.new(pos, dist.inputs[0])
    norm = node(nt, "Math", -760, 160)
    norm.operation = "MULTIPLY"
    norm.inputs[1].default_value = 0.118
    nt.links.new(dist.outputs["Value"], norm.inputs[0])
    halo = ramp(nt, norm.outputs[0], (0.2, "1b365d"), (0.92, "050d1c"), -530, 210)
    nt.links.new(halo, bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 0.9
    # Soften the contact shadows at the base of the two large forms.
    # All shadow coordinates live in the tabletop's object space.
    output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    output.location.x += 385
    inputs = []
    for index, (x, y, r) in enumerate(((0, 0, 1.18), (carton.location.x, carton.location.y, 0.97))):
        center = node(nt, "VectorMath", -600, -630 - index * 180)
        center.operation = "DISTANCE"
        center.inputs[1].default_value = (x, y, 0)
        nt.links.new(pos, center.inputs[0])
        fade = node(nt, "MapRange", -360, -630 - index * 240)
        fade.interpolation_type = "SMOOTHSTEP"
        fade.inputs["From Min"].default_value = r * 0.92
        fade.inputs["From Max"].default_value = r * 1.42
        fade.inputs["To Min"].default_value = 0.85
        fade.inputs["To Max"].default_value = 0
        nt.links.new(center.outputs["Value"], fade.inputs[0])
        inputs.append(fade.outputs[0])
    maximum = node(nt, "Math", 80, -570)
    maximum.operation = "MAXIMUM"
    for source, slot in zip(inputs, maximum.inputs):
        nt.links.new(source, slot)
    mix = node(nt, "MixShader", 350, 190)
    nt.links.new(maximum.outputs[0], mix.inputs[0])
    nt.links.new(bs.outputs[0], mix.inputs[1])
    nt.links.new(mix.outputs[0], output.inputs[0])
    dust = node(nt, "TexNoise", -670, -260)
    dust.inputs["Scale"].default_value = 87
    nt.links.new(pos, dust.inputs["Vector"])
    bump(nt, dust.outputs[0], bs.inputs["Normal"], 0.11, 0.003, -330, -220)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(title, location, to, energy, size, color):
    data = bpy.data.lights.new(title, "AREA")
    data.energy = energy
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.color = color
    obj = add(title, data)
    obj.location = location
    aim(obj, to)
    return obj


finish_food()
stage()
light("Honey key", (-4.5, -3.2, 7.1), (0, 0, 1.8), 720, (3.9, 3.4), (1, 0.74, 0.45))
light("Sky return", (5.5, -3.4, 3.6), (2, 1, 1.6), 242, (4.4, 4), (0.6, 0.78, 1))
kicker = light("Amber kicker", (-1.8, 3.5, 6.3), (0, 0, 2.4), 1150, (3.4, 1.4), (1, 0.53, 0.25))
light("Blue edge", (5.2, 3.7, 5.5), (1, 0, 2.0), 1160, (1.8, 3.1), (0.24, 0.49, 1))
light("Bounce", (-0.5, -6.5, 2.5), (1, 0, 1.2), 96, (5.5, 4), (1, 0.86, 0.76))
cam = add("Arc • 78–66 mm", bpy.data.cameras.new("Macro / dolly"))
scene.camera = cam
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
cam.data.dof.aperture_ratio = 1.05
cam.data.clip_start = 0.04
cam.data.clip_end = 70


def focus_macro(location, target):
    # Intersect the optical axis with the tilted brioche ellipsoid. Aim halfway
    # into the sesame before transitioning to the center of the full assembly.
    matrix = (bread.matrix_basis @ layers[-1].matrix_basis).inverted()
    radii = Vector((1 / 1.28, 1 / 1.28, 1 / 0.75))
    origin = (matrix @ Vector(location) - Vector((0, 0, 1.69 - DROPS[-1][2]))) * radii
    direction = (matrix.to_3x3() @ (Vector(target) - Vector(location)).normalized()) * radii
    a = direction.length_squared
    b = origin.dot(direction)
    c = origin.length_squared - 1
    return (-b - sqrt(max(b * b - a * c, 0))) / a - 0.011


def key(item, frame, *properties):
    for name in properties:
        item.keyframe_insert(data_path=name, frame=frame)


for frame in range(1, LAST + 1):
    time = (frame - 1) / FPS
    for index, pivot in enumerate(layers):
        if time < DROPS[index][0] + 0.4:
            pivot.location, pivot.rotation_euler = transform(index, time)
            key(pivot, frame, "location", "rotation_euler")
    if time < 4.5:
        bread.scale.z = compress(time)
        bread.location.z = -0.02 * bread.scale.z
        key(bread, frame, "scale", "location")
    if time < 1.7:
        kicker.data.energy = 760 + 390 * ease(time, 0.4, 1.55)
        key(kicker.data, frame, "energy")
    loc, target, bank, focal, shift, focus, fstop = lens(time)
    cam.location = loc
    aim(cam, target)
    cam.rotation_euler.rotate_axis("Z", bank)
    cam.data.shift_x = shift
    cam.data.lens = focal
    if time < 1.55:
        mix = ease(time, 0.98, 1.55)
        focus = mix * focus + (1 - mix) * focus_macro(loc, target)
    cam.data.dof.focus_distance = focus
    cam.data.dof.aperture_fstop = fstop
    key(cam, frame, "location", "rotation_euler")
    key(cam.data, frame, "shift_x", "lens", "dof.focus_distance", "dof.aperture_fstop")

# Sampled motion is linear between frames so subframe blur stays on the
# correct side of the contact patch, even immediately after a collision.
for item in [*layers, bread, cam, cam.data, kicker.data]:
    for layer in item.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = "LINEAR"
scene.frame_set(1)

if args.preview:
    target_dir = out / "preview"
    target_dir.mkdir(exist_ok=True)
    render.resolution_x = args.width
    render.resolution_y = round(args.width * 9 / 16)
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        render.filepath = str(target_dir / f"key_{frame:04d}.png")
        print("REVIEW", frame, "focus", cam.data.dof.focus_distance, flush=True)
        bpy.ops.render.render(write_still=True)
else:
    scene.frame_set(1)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
                if space.type == "VIEW_3D":
                    space.region_3d.view_perspective = "CAMERA"
                    space.overlay.show_overlays = False
    assert not bpy.data.libraries
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "shot.blend"), compress=True)
