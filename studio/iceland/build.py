"""Build the self-contained EEVEE shot from the local map and projected route."""
import hashlib
import json
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np


if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Start from a fresh background Blender with --factory-startup")
work = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
plan = json.loads((work / "plan.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Ísland | Eight notes"
scene.render.engine = "BLENDER_EEVEE"
scene.frame_start, scene.frame_end = 1, len(plan["camera"])
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 100
scene.render.fps = plan["fps"]
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 12
scene.eevee.taa_render_samples = 24
scene.render.filepath = "//frames/shot_"
scene.render.use_stamp_filename = False
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("Dawn")
scene.world.color = (.115, .172, .245)
scene["distance_km"] = plan["km"]
scene["m_per_unit"] = 1000
scene["map_credit"] = (
    "ÍslandsDEM v1.0 | IS 50V Strandlína, Vatnafar, Samgöngur | Náttúrufræðistofnun, "
    "CC BY 4.0 | cropped, tinted and raised"
)
for key, value in plan["hashes"].items():
    scene[key + "_sha256"] = value


def add(name, data, parent=None):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def material(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    tree = m.node_tree
    tree.nodes.clear()
    dest = tree.nodes.new("ShaderNodeOutputMaterial")
    dest.location = (380, 0)
    return m, tree, dest


def node(tree, name, x=0, y=0):
    n = tree.nodes.new("ShaderNode" + name)
    n.location = (x, y)
    return n


def enamel(name, color, metal, rough, emission=(0, 0, 0)):
    mat, tree, out = material(name, color)
    surface = node(tree, "BsdfPrincipled")
    surface.inputs["Base Color"].default_value = (*color, 1)
    surface.inputs["Metallic"].default_value = metal
    surface.inputs["Roughness"].default_value = rough
    surface.inputs["Coat Weight"].default_value = .45
    surface.inputs["Emission Color"].default_value = (*emission, 1)
    surface.inputs["Emission Strength"].default_value = 1
    tree.links.new(surface.outputs[0], out.inputs[0])
    return mat


def gradient(name, keys, direction):
    mat, tree, out = material(name, keys[-1][1])
    geo = node(tree, "NewGeometry", -780)
    dot = node(tree, "VectorMath", -570)
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = direction
    tree.links.new(geo.outputs["Normal"], dot.inputs[0])
    ramp = node(tree, "ValToRGB", -330)
    tree.links.new(dot.outputs["Value"], ramp.inputs[0])
    entries = ramp.color_ramp.elements
    entries.remove(entries[1])
    for i, (value, rgb) in enumerate(keys):
        element = entries.new(value) if i else entries[0]
        element.position = value
        element.color = (*rgb, 1)
    emission = node(tree, "Emission")
    tree.links.new(ramp.outputs[0], emission.inputs[0])
    tree.links.new(emission.outputs[0], out.inputs[0])
    return mat


def terrain():
    heights = np.load(work / "surface.npy")[::-1]
    ny, nx = heights.shape
    left, bottom, right, top = plan["bounds"]
    v, u = np.mgrid[:ny, :nx].astype("f4")
    u, v = (u + .5) / nx, (v + .5) / ny
    verts = np.stack([left+(right-left)*u, bottom+(top-bottom)*v, heights], axis=2)
    ids = np.arange(nx * ny, dtype="i4").reshape(ny, nx)[:-1, :-1].copy()
    loops = np.stack([ids, ids + 1, ids + nx + 1, ids + nx], axis=2).ravel()
    geo = bpy.data.meshes.new("EPSG 3057 • 160 m relief mesh")
    geo.vertices.add(nx * ny)
    geo.vertices.foreach_set("co", verts.ravel())
    geo.loops.add(len(loops))
    geo.loops.foreach_set("vertex_index", loops)
    geo.polygons.add(ids.size)
    geo.polygons.foreach_set("loop_start", np.arange(0, len(loops), 4, dtype="i4"))
    geo.polygons.foreach_set("use_smooth", np.ones(ids.size, dtype=bool))
    geo.update(calc_edges=True)
    uv = geo.uv_layers.new(name="ISN93")
    uv.data.foreach_set("uv", np.stack([u.ravel()[loops], v.ravel()[loops]], axis=1).ravel())
    ob = add("01 | ÍslandsDEM • southwest", geo)
    mat, tree, out = material("Relief | lava, moss, sea", (.11, .27, .22))
    atlas = (work / "atlas.png").read_bytes()
    assert hashlib.sha256(atlas).hexdigest() == plan["hashes"]["atlas.png"]
    img = bpy.data.images.new("Ísland • 20 m", width=1, height=1)
    img.source = "FILE"
    img.filepath = "//atlas.png"
    img.pack(data=atlas, data_len=len(atlas))
    tex = node(tree, "TexImage", -850)
    tex.image = img
    tex.extension = "EXTEND"
    # Keep the fine hillshade visible in shadows. The direct component provides
    # low-angle contact shadows where the pins and path hover above the print.
    emit = node(tree, "Emission", -370, 110)
    emit.inputs["Strength"].default_value = .89
    tree.links.new(tex.outputs[0], emit.inputs[0])
    diffuse = node(tree, "BsdfDiffuse", -370, -90)
    tree.links.new(tex.outputs[0], diffuse.inputs[0])
    combine = node(tree, "MixShader", 0)
    combine.inputs[0].default_value = .28
    tree.links.new(emit.outputs[0], combine.inputs[1])
    tree.links.new(diffuse.outputs[0], combine.inputs[2])
    tree.links.new(combine.outputs[0], out.inputs[0])
    geo.materials.append(mat)
    return ob


def sun(name, direction, energy, color, shadows):
    data = bpy.data.lights.new(name, "SUN")
    solar = add(name, data)
    solar.location = Vector(direction) * 20
    solar.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    data.energy = energy
    data.color = color
    data.angle = .135
    data.use_shadow = shadows


def lathe(name, profile, parent):
    # Each successive ring gives the radius, elevation and material index of
    # the sweep up to the following ring. The profile runs bottom to top.
    n = 64
    turns = [2*pi*i/n for i in range(n)]
    verts = [(r*cos(theta), r*sin(theta), z) for r, z, _ in profile for theta in turns]
    faces = []
    for j in range(len(profile)-1):
        for i in range(n):
            a, b = j*n + i, j*n + (i+1) % n
            faces.append((a, b, b+n, a+n))
    geo = bpy.data.meshes.new(name)
    geo.from_pydata(verts, [], faces)
    geo.update()
    for mat in finishes:
        geo.materials.append(mat)
    for face in geo.polygons:
        face.material_index = profile[face.index // n][2]
        face.use_smooth = True
    return add(name, geo, parent)


def curve(name, points, mat, cycle=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_resolution = 4
    data.use_fill_caps = True
    data.bevel_factor_mapping_end = "SEGMENTS"
    spline = data.splines.new("POLY")
    spline.points.add(len(points)-1)
    spline.points.foreach_set("co", [v for xyz in points for v in (*xyz, 1)])
    spline.use_cyclic_u = cycle
    data.materials.append(mat)
    return add(name, data)


def set_scale(obj, size, frame):
    obj.scale = (size,) * 3
    obj.keyframe_insert("scale", frame=frame)


def station(index, entry):
    name = f"{index:02d} • {entry['city']}"
    f0 = entry["frame"]
    scene.timeline_markers.new(name, frame=f0)
    anchor = add(name, None)
    anchor.location = entry["point"]
    anchor["store_id"] = entry["id"]
    pin = lathe("Signal • " + name, [
        (.001, -.41, 0), (.36, -.41, 0), (.84, -.29, 0), (.96, -.23, 1),
        (1, -.17, 1), (1, -.02, 1), (.985, .055, 2), (.95, .08, 2),
        (.82, .10, 2), (.79, .095, 1), (.75, .08, 3), (.72, .18, 3),
        (.64, .30, 3), (.5, .43, 3), (.30, .525, 3), (.14, .557, 3),
        (.001, .57, 3)
    ], anchor)
    post = lathe("Foot • " + name, [
        (.024, -.70, 0), (.083, -.46, 1), (.045, -.41, 1), (.045, 0, 1)
    ], anchor)
    ring = curve("Echo • " + name, [(cos(i*pi/64), sin(i*pi/64), 0) for i in range(128)], finishes[4], True)
    ring.parent = anchor
    ring.location.z = -.065
    for ob in (pin, post, ring):
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=f0-1)
        ob.hide_render = False
        ob.keyframe_insert("hide_render", frame=f0)
        ob.hide_viewport = True
        ob.keyframe_insert("hide_viewport", frame=f0-1)
        ob.hide_viewport = False
        ob.keyframe_insert("hide_viewport", frame=f0)
    for f in range(f0, scene.frame_end+1):
        dt = f-f0
        size = (0.098 + plan["camera"][f-1]["width"]*.00428)
        set_scale(pin, size * (1 + .32*np.exp(-dt/4.8)), f)
        if dt <= 16:
            t = dt/16
            set_scale(ring, size*(1.4 + 1.6*(2*t-t*t)), f)
            ring.data.bevel_depth = (.06*(1-t)**1.5)
            ring.data.keyframe_insert("bevel_depth", frame=f)
    for key in ("hide_render", "hide_viewport"):
        setattr(ring, key, True)
        ring.keyframe_insert(key, frame=f0+16)


def route():
    bead = lathe("Trailing light", [
        (sin(k*pi/24), -cos(k*pi/24), 4) for k in range(25)
    ], None)
    for i, leg in enumerate(plan["legs"]):
        pts = np.array(leg["points"])
        start = plan["stores"][i]["frame"]
        end = plan["stores"][i+1]["frame"]
        line = curve(f"Arc {i+1} • {leg['length_km']:.3f} km", pts, filament)
        line["length_km"] = leg["length_km"]
        for key in ("hide_render", "hide_viewport"):
            setattr(line, key, True)
            line.keyframe_insert(key, frame=start)
            setattr(line, key, False)
            line.keyframe_insert(key, frame=start+1)
        for f in range(start, scene.frame_end+1):
            width = plan["camera"][f-1]["width"]
            radius = .013 + .00118*width
            line.data.bevel_depth = radius
            line.data.keyframe_insert("bevel_depth", frame=f)
            if f <= end:
                t = (f-start)/(end-start)
                progress = t - .55 * sin(2*pi*t)/(2*pi)
                line.data.bevel_factor_end = progress
                line.data.keyframe_insert("bevel_factor_end", frame=f)
                position = progress*(len(pts)-1)
                j = min(len(pts)-2, int(position))
                bead.location = pts[j] + (pts[j+1]-pts[j])*(position-j)
                bead.keyframe_insert("location", frame=f)
                set_scale(bead, max(.0001, min(1, (end-f)/2, (f-start)/2) * radius*1.95), f)


def camera_rig():
    cam = add("02 | Flyover", bpy.data.cameras.new("68 mm • crane"))
    cam.data.lens = plan["lens"]
    cam.data.clip_end = 420
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_blades = 8
    scene.camera = cam
    for i, pose in enumerate(plan["camera"], 1):
        cam.location = pose["eye"]
        cam.rotation_euler = pose["rotation"]
        cam.keyframe_insert("location", frame=i)
        cam.keyframe_insert("rotation_euler", frame=i)
        dof = cam.data.dof
        dof.focus_distance = pose["focus"]
        dof.aperture_fstop = 10 / pose["width"]
        dof.keyframe_insert("focus_distance", frame=i)
        dof.keyframe_insert("aperture_fstop", frame=i)
    return cam


def bloom():
    tree = bpy.data.node_groups.new("Soft glow", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.location = (-340, 0)
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Size"].default_value = .44
    glare.inputs["Strength"].default_value = .65
    glare.inputs["Threshold"].default_value = .99
    output = tree.nodes.new("NodeGroupOutput")
    output.location = (310, 0)
    tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], output.inputs[0])


def labels(cam):
    frames = []
    for i in range(1, scene.frame_end+1):
        scene.frame_set(i)
        row = []
        for p in plan["stores"]:
            x, y, _ = world_to_camera_view(scene, cam, Vector(p["point"]))
            row.append([round(3840*x, 2), round(2160*(1-y), 2)])
        frames.append(row)
    labels = {"size": [3840, 2160], "fps": 24, "stations": plan["stores"], "xy": frames}
    (work / "labels.json").write_text(json.dumps(labels, ensure_ascii=False, indent=2))


terrain()
cam = camera_rig()
sun("Daybreak", (-.69, .53, .49), 3.1, (1, .934, .825), True)
sun("Clouds", (.45, -.71, .64), .82, (.56, .81, 1), False)
finishes = [
    enamel("Basalt", (.025, .033, .036), .62, .26),
    enamel("Copper rim", (.95, .35, .045), .46, .26, (.31, .064, .002)),
    enamel("Gold", (1, .59, .16), .30, .24, (1.3, .66, .14)),
    enamel("Vermilion", (.89, .025, .006), .18, .19, (.74, .022, .002)),
    enamel("Pulse", (1, .76, .33), .16, .22, (2.4, 1.1, .33)),
]
filament = gradient("Filament", [
    (0, (.68, .034, .007)), (.41, (1.21, .154, .009)),
    (.78, (1.96, .54, .024)), (.97, (2.48, 1.04, .39)),
], (0, -.47, .883))
for index, station_info in enumerate(plan["stores"], 1):
    station(index, station_info)
route()
bloom()
labels(cam)
scene.frame_set(216)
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
