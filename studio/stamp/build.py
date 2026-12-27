"""One Way Feast • Zero metres. Build an animated ticket press in Blender 5.3."""

import argparse
import csv
from math import cos, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from motion import (CUES, DIE_X, FPS, GUIDE_Z, HITS, LAST, PAD, PAPER, PITCH, ROLLER,
                    WIDTH, camera, counter, feed, stroke)
from tools3d import (AXLE, FRONT, TOP, area, ball, disc, layer, material, mesh, node, noise,
                     part, plate, principled, rgb, rounded, screw, text, torus, turned, wire)


def configure(scene):
    scene.name = "Zero metres • Wrocław"
    scene.frame_start, scene.frame_end = 1, LAST
    render = scene.render
    render.resolution_x, render.resolution_y = 3840, 2160
    render.resolution_percentage = 100
    render.fps, render.fps_base = FPS, 1
    render.engine = "BLENDER_EEVEE"
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = "8"
    render.image_settings.compression = 16
    render.threads_mode, render.threads = "FIXED", 2
    render.filepath = "//frames/shot_"
    render.use_motion_blur = True
    render.motion_blur_shutter = .32
    eevee = scene.eevee
    eevee.taa_render_samples = 18
    eevee.shadow_pool_size = "1536"
    eevee.shadow_ray_count = 2
    eevee.shadow_step_count = 8
    eevee.motion_blur_steps = 1
    eevee.use_fast_gi = True
    eevee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
    eevee.fast_gi_distance = .53
    eevee.fast_gi_ray_count = 2
    eevee.bokeh_max_size = 240
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = -.44
    scene.world = bpy.data.worlds.new("Morning café")
    scene.world.color = (.104, .097, .13)
    for f, key in CUES.items():
        scene.timeline_markers.new(key, frame=f)
    with (HERE.parents[1] / "data/stores.csv").open(encoding="utf-8") as stream:
        stops = {r["id"]: r for r in csv.DictReader(stream)}
    pair = [stops[k] for k in ("k-cbf7063415c64", "m-ab687618473bc")]
    scene["from"], scene["to"] = [p["id"] for p in pair]
    for key in ("city", "lat", "lon"):
        assert pair[0][key] == pair[1][key]
        scene[key] = pair[0][key]


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("out", type=Path)
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--scale", type=int, default=33)
parser.add_argument("--samples", type=int, default=8)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
out = args.out.resolve()
if bpy.data.filepath or not bpy.app.background or "--factory-startup" not in sys.argv:
    raise RuntimeError("Start a new Blender background process with factory settings.")
if not args.preview and (out/"shot.blend").exists():
    raise FileExistsError("Use a fresh target directory.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
configure(scene)
rng = random.Random(17121926)
frames = range(1, LAST+1)
mono = bpy.data.fonts.load(str(out/"plex.ttf"))
sans = bpy.data.fonts.load(str(out/"grotesk.ttf"))
image = bpy.data.images.load(str(out/"separations.png"))
image.colorspace_settings.name = "Non-Color"
image.pack()
image.filepath = "//separations.png"
for file in image.packed_files:
    file.filepath = image.filepath

# Fired enamel, blued steel and varnished dial faces.
red = material("Cherry • enamel", "dd0007", .217, .17, .52, 118)
crimson = material("Ruby • enamel", "ea0029", .225, .13, .43, 134)
claret = material("Claret • housing", "670b18", .272, .29, .36, 92)
burgundy = material("Ribbed bakelite", "3c101b", .315, .24, .23, 72)
yellow = material("Canary • enamel", "ffbb0a", .202, .075, .44, 142)
ivory = material("Bone • enamel", "fff5dd", .261, .1, .21, 103)
brass = material("Honed brass", "ffca61", .226, .85, .15, 163, ratio=(1, 1, .21))
gold = material("Polished edge", "ffdb83", .162, .83, .2)
burnished = material("Burnished bronze", "a05526", .286, .79, .15, 155)
steel = material("Nickel", "d5d9de", .19, .88, .16, 141, ratio=(1, 1, .17))
chrome = material("Rod • hard chrome", "dddfe5", .128, .91, .21)
iron = material("Blued spring steel", "323644", .278, .75, .11, 109)
shade = material("Oil", "160e15", .504, .19, .09, 171)
grip = material("Roller rubber", "251d22", .59, .02, 0, 190)
dial = material("Vitrolite • black", "1b1a1f", .32, .14, .07, 102)
letter = material("Ivory • cast type", "fff4de", .283, .08, .15, 98, .19)
saffron = material("Honey • cast type", "ffbd04", .273, .12, .18, 110, .12)
peat = material("Chocolate • cast type", "46191c", .38, .18, .11)
radiance = material("Indicator lamp", "ffbd49", .244, .1, .5, light=2.3)
red_line = material("Alizarin • edge", "db001d", .64, grain=102)
gold_line = material("Gamboge • edge", "ffac0a", .64, grain=102)
stock = material("Laid paper • ivory", "fff7e6", .74, grain=112, ratio=(1, 2.9, 1))
inked = stock.copy()
inked.name = "Paper • two engraved blocks"
for m in (inked, stock, red_line, gold_line):
    p = principled(m)
    p["Specular IOR Level"].default_value = .20
    nt = m.node_tree
    fibres = noise(nt, -980, 850, 56, 2.3, (.34, 1, 1))
    tone = node(nt, "MixRGB", -600, 800)
    tone.blend_type = "MULTIPLY"
    tone.inputs[0].default_value = .145
    tone.inputs[1].default_value = m.diffuse_color
    nt.links.new(fibres, tone.inputs[2])
    nt.links.new(tone.outputs[0], p["Base Color"])
    if m == inked:
        tex = node(nt, "TexImage", -1890, 550)
        tex.image, tex.extension = image, "CLIP"
        channels = node(nt, "SeparateColor", -1510, 471)
        nt.links.new(tex.outputs["Color"], channels.inputs[0])
        color = tone.outputs[0]
        for i, (key, value) in enumerate([("Rubine", "af0017"), ("Amber", "e4ae00"),
                                           ("Umber", "2d0808")]):
            strength = node(nt, "Math", -1210, 538-i*220)
            strength.operation, strength.name = "MULTIPLY", key
            nt.links.new(channels.outputs[i], strength.inputs[0])
            strike = HITS[int(i > 0)]
            for f, v in ((strike-1, 0), (strike, 1.05 if i != 0 else 1)):
                strength.inputs[1].default_value = v
                strength.inputs[1].keyframe_insert("default_value", frame=f)
            mix = node(nt, "MixRGB", -955+i*205, 524-i*115)
            mix.inputs[2].default_value = rgb(value)
            nt.links.new(strength.outputs[0], mix.inputs[0])
            nt.links.new(color, mix.inputs[1])
            color = mix.outputs[0]
        nt.links.new(color, p["Base Color"])


def continuous_form():
    """Roll-fed card stock with open pin holes and a real cut edge on each side."""
    half = WIDTH/2
    pin = WIDTH*(.5-.027)
    radius = WIDTH*.0175/2
    rail = WIDTH*(.5-.0585)
    border = WIDTH*.0042/2
    inner = pin - (half-pin)
    pts, polygons, materials, index = [], [], [], {}

    def vertex(x, y, z=0.):
        key = (round(x, 6), round(y, 6), z)
        if key not in index:
            index[key] = len(pts)
            pts.append((x, y, z))
        return index[key]

    def quad(idx, sides):
        polygons.append(tuple(vertex(*p) for p in sides))
        materials.append(idx)

    def wall(a, b):
        quad(0, [a, (*a, -PAPER), (*b, -PAPER), b])

    # Join a circular hole to each corner of its surrounding rectangle. The eight
    # spans per quadrant stay smooth even in the macro pass.
    for row in range(-31, 121):
        y0, y1 = (row-.5)*PITCH, (row+.5)*PITCH
        spans = [-inner, -rail-border, -rail+border, rail-border, rail+border, inner]
        for x0, x1, index_mat in zip(spans, spans[1:], (0, 1, 3, 2, 0)):
            quad(index_mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        for sign in (-1, 1):
            cx, cy = sign*pin, row*PITCH
            corners = [(cx+sx*(half-pin), cy+sy*PITCH/2)
                       for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            circle = [(cx+radius*cos(a), cy+radius*sin(a))
                      for i in range(32) for a in [pi/4+tau*i/32]]
            for i in range(32):
                c = i//8
                n = (i+1) % 32
                pieces = [corners[c]]
                if i % 8 == 3:
                    pieces.append(corners[(c+1) % 4])
                elif i % 8 > 3:
                    pieces = [corners[(c+1) % 4]]
                quad(0, [*pieces, circle[n], circle[i]])
                wall(circle[n], circle[i])
            a, b = (sign*half, y0), (sign*half, y1)
            if sign < 0:
                a, b = b, a
            wall(a, b)
    card = mesh("Tractor feed • 16 pitches across", stock, pts, polygons, (0, 0, PAPER))
    for mat in (red_line, gold_line, inked):
        card.data.materials.append(mat)
    card.data.polygons.foreach_set("material_index", materials)
    uv = card.data.uv_layers.new(name="Register")
    for loop in card.data.loops:
        x, y, _ = pts[loop.vertex_index]
        uv.data[loop.index].uv = (.5+x/(4*DIE_X), .5+y/(2*DIE_X))
    card["pitch"], card["width"], card["pin_diameter"] = PITCH, WIDTH, 2*radius
    for f in frames:
        card.location.y = -feed(f)
        card.keyframe_insert("location", index=1, frame=f)
    return card


layer("01 • Cotton ticket")
ticket = continuous_form()


def backplate():
    plate("Casting • rear", claret, (0, 6.32, 1.52), (13.86, 5.0, 2.88), .88, .49)
    plate("Casting • crown", red, (0, 6.40, 2.68), (13.89, 4.5, .70), .86, .34)
    plate("Brass bead", brass, (0, 6.35, 2.60), (13.89, 4.7, .082), .88, .033)
    plate("Picker • coal", grip, (0, 2.36, .26), (8.33, 1.72, .39), .11, .093)
    plate("Picker • chrome lip", steel, (0, 1.72, .159), (6.82, .51, .141), .07, .062)
    for s in (-1, 1):
        x = s*5.21
        plate("Bed • cast iron", burgundy, (x, 1.35, .31), (3.96, 7.25, .62), .78, .212)
        plate("Foot • brass stripe", brass, (x, 1.35, .246), (4, 7.29, .067), .78, .029)
        plate("Fender", red, (x, .83, .52), (3.94, 6.09, .57), .76, .23)
        loop = rounded(3.58, 5.71, .63)
        wire("Apron • pinstripe", gold, [(x+a, .83+b, .803) for a, b in loop], .019,
             closed=True)
        disc("Park • well", claret, (s*4.74, 0, .82), 1.44, .08, .026)
        disc("Park • cloth", grip, (s*4.74, 0, .891), 1.36, .117, .036)
        torus("Park • bezel", brass, (s*4.74, 0, .87), 1.377, .044)
        for i in range(3):
            plate("Rib", brass, (s*6.18, -2.186, .374+i*.102), (.76-.12*i, .034, .043),
                  .016, .012, FRONT)
        for a in (-.956, .956):
            screw(brass, shade, (x+a, -1.78, .81), .084, rng.uniform(-pi, pi))
        # Each pressure roller runs on the printed margins, clear of both dies.
        x_roller, y_roller = s*3.036, -1.712
        drive = part("Feed roller", (x_roller, y_roller, PAPER+ROLLER))
        disc("Vulcanised rim", grip, TOP, ROLLER, .297, .018, AXLE, drive)
        for i in (-1, 1):
            disc("Hub • brass", brass, (.144*i, 0, 0), .248, .05, .014, AXLE, drive)
            disc("Hub • chocolate", burgundy, (.169*i, 0, 0), .179, .049, .017, AXLE, drive)
            torus("Hub bead", gold, (.196*i, 0, 0), .146, .012, AXLE, drive)
        for i in range(24):
            a = i*tau/24
            plate("Roller groove", shade, (0, -ROLLER*sin(a), ROLLER*cos(a)),
                  (.226, .012, .006), .006, .002, (a, 0, 0), drive)
        disc("Feed • axle", brass, (s*3.319, y_roller, PAPER+ROLLER), .092, 1.056, .026, AXLE)
        for f in frames:
            drive.rotation_euler.x = -feed(f)/ROLLER
            drive.keyframe_insert("rotation_euler", index=0, frame=f)



def drum_height(v):
    """Forward bulge on each of the eight enamel dial inserts."""
    return .784 - .231*v*v


def drum_insert(parent, center):
    # Shallow, gauged metal strips, rolled over two neighbouring wood cores.
    for side in (-1, 1):
        left, right = side*.62-.598, side*.62+.598
        yz = [(-.619 + j*.01934375) for j in range(65)]
        vertices, quads = [], []
        for j, v in enumerate(yz):
            k = len(vertices)
            z = drum_height(v)
            vertices.extend((x, v, h) for x, h in [
                (left, z-.024), (left+.007, z-.006), (left+.022, z),
                (right-.022, z), (right-.007, z-.006), (right, z-.024)])
            if j:
                quads.extend((k+n-6, k+n-5, k+n+1, k+n) for n in range(5))
        mesh("Vitreous number reel", dial, vertices, quads, parent=parent, smooth=True)
        wire("Silver rule", iron, [(1.168*side, v, drum_height(v)+.001) for v in yz],
             .006, parent)
        for v in (-.478, .478):
            y, z = v, drum_height(v)
            ball("Drum • pin", burnished, (side*1.115, y, z),
                 (.022, .022, .012), parent, (v*.46, 0, 0), 14)
    if center < 0:
        label = [("+", saffron, sans, -.604, 0, .673, .664),
                 ("1", letter, mono, .575, 0, .661, 1.04)]
    else:
        label = [("0", letter, sans, -.599, 0, .877, 1.051),
                 ("m", saffron, sans, .621, -.183, .785, .632)]
    for body, mat, font, x, y, w, h in label:
        ob = text(body, mat, font, TOP, w, h, parent, TOP, .013, .007)
        # Add real cross-sections so long strokes stay on the drum in side light.
        for vertex in ob.data.vertices:
            u, v, z = (i*j for i, j in zip(vertex.co, ob.scale))
            vertex.co = x+u, y+v, z
        ob.scale = (1, 1, 1)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for k in range(-8, 9):
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces],
                                   plane_co=(0, k*.0625, 0), plane_no=(0, 1, 0), dist=.00005)
        for v in bm.verts:
            v.co.z += drum_height(v.co.y)+.015
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        # Preserve a meaningful local origin for hand-off and projection.
        pivot = Vector((x, y, drum_height(y)))
        for vertex in ob.data.vertices:
            vertex.co -= pivot
        ob.location = pivot
        ob.data.update()



def bezel(parent, title, finish, y, width, height, depth, radius, highlight):
    """Form an open frame around the swept volume of the two drums."""
    verts, faces = [], []
    # Walk from the back around the outside bead and down the wall of the aperture.
    for w, h, r, z in [(width-.11, height-.11, radius-.055, -depth/2),
                        (width, height, radius, -depth/2+.04),
                        (width, height, radius, depth/2-highlight),
                        (width-highlight*.46, height-highlight*.46,
                         radius-highlight*.23, depth/2-highlight*.34),
                        (width-highlight*2, height-highlight*2, radius-highlight, depth/2),
                        (5.67, 2.055, .084, depth/2),
                        (5.61, 2.009, .077, depth/2-.031),
                        (5.61, 2.009, .077, -depth/2),
                        (width-.11, height-.11, radius-.055, -depth/2)]:
        ring = rounded(w, h, r, 12)
        k, size = len(verts), len(ring)
        verts.extend((x, v, z) for x, v in ring)
        if k:
            for j in range(size):
                a, b = k+j, k+(j+1)%size
                faces.append((a-size, b-size, b, a))
    mesh(title, finish, verts, faces, (0, y, 0), FRONT, parent, True)


def display():
    """Two solid four-faced split-register drums surrounded by a thick cast bezel."""
    housing = part("Cabinet • twin drums", (0, 3.32, 1.04), (radians(-24), 0, 0))
    bezel(housing, "Facia • enamel", red, .035, 7.06, 2.58, .72, .43, .153)
    bezel(housing, "Facia • rim", brass, -.328, 6.91, 2.41, .27, .414, .098)
    bezel(housing, "Facia • surround", burgundy, -.444, 6.75, 2.28, .23, .344, .077)
    bezel(housing, "Facia • stepped trim", gold, -.555, 6.69, 2.14, .11, .32, .039)
    plate("Drum well", shade, (0, .802, .197), (6.31, 1.65, .088), .14, .032, FRONT, housing)
    disc("Drum axle", steel, (0, -.29, .006), .12, 5.841, .022, AXLE, housing)
    # The front mask sits clear of the four corners throughout the quarter turn.
    for s in (-1, 1):
        plate("Counter • post", burnished, (s*2.99, -.775, 0),
              (.59, 2.11, .522), .229, .081, FRONT, housing)
        plate("Counter • lens mount", claret, (s*2.99, -1.018, .01),
              (.485, 1.946, .103), .202, .051, FRONT, housing)
        for z in (-.776, .776):
            screw(brass, shade, (s*2.99, -1.075, z), .068, rng.uniform(-pi, pi), housing, FRONT)
        for z in (-.41, 0, .41):
            disc("Bulb seat", brass, (s*2.99, -1.082, z), .133, .068, .018, FRONT, housing)
            disc("Glass bead", shade, (s*2.99, -1.115, z), .112, .057, .015, FRONT, housing)
            lamp = radiance.copy()
            if s < 0:
                for item in ("Base Color", "Emission Color"):
                    principled(lamp)[item].default_value = rgb("ff2902")
            ball("Signal", lamp, (s*2.99, -1.136, z), (.092, .066, .092), housing)
            strength = principled(lamp)["Emission Strength"]
            blink = (91 if s < 0 else 97) + round((z+.41)/.41)
            for f, value in ((1, .05), (blink, .05), (blink+2, 6.9), (blink+7, 2.4)):
                strength.default_value = value
                strength.keyframe_insert("default_value", frame=f)
        # Drum centres are fixed to the cabinet. The first quadrant brings the final digits forward.
        drum = part("Stops drum" if s < 0 else "Metres drum",
                    (s*1.36, -.29, .006), parent=housing)
        plate("Bakelite roller", dial, TOP, (2.554, 1.39, 1.39), .069, .062, TOP, drum)
        drum_insert(drum, s)
        text("–", burnished, mono, (0, -.703, .015), .926, .111, drum)
        for side in (-1, 1):
            plate("Inlay", iron, (side*1.163, -.695, 0),
                  (.017, 1.197, .005), .004, .002, FRONT, drum)
        for f in frames:
            drum.rotation_euler.x = counter(f, s)
            drum.keyframe_insert("rotation_euler", index=0, frame=f)
    plate("Divider", brass, (0, -.799, .015), (.106, 2.05, .633), .05, .036, FRONT, housing)
    for s in (-1, 1):
        plate("Counter • rolled lip", brass, (0, -1.126, s*.885),
              (5.58, .447, .166), .127, .067, FRONT, housing)
        plate("Counter • paint", burgundy, (0, -1.187, s*.888),
              (5.43, .384, .097), .11, .044, FRONT, housing)
        plate("Counter • hairline", gold, (0, -1.242, s*1.014),
              (5.22, .018, .024), .006, .004, FRONT, housing)
    for index in (-1, 1):
        for direction in (-1, 1):
            for j in range(-1, 2):
                half_length = (.226 if index < 0 else .134)-abs(j)*.053
                x = index*1.36+direction*(.816 if index < 0 else 1.006)
                plate("Wing • pinstripe", brass, (x, -1.236, .853+j*.042),
                      (half_length*2, .021, .018), .01, .007, FRONT, housing)
    text("STOP", letter, mono, (-1.36, -1.238, .847), .75, .166, housing)
    text("DISTANCE", letter, mono, (1.36, -1.238, .847), 1.45, .166, housing)
    for i in range(-30, 31):
        plate("Calibration", gold if i % 5 == 0 else brass, (i*.083, -1.236, -.824),
              (.017, .143 if i % 5 == 0 else .074, .017), .003, .003, FRONT, housing)


layer("02 • Casing and odometer")
backplate()
display()


def rails():
    # Two crossed linear bearings and a black-and-brass toothed rack.
    for s in (-1, 1):
        x = s*6.53
        for z, width, height, mat in [(.842, .502, .16, brass), (1.031, .437, .317, claret),
                                      (2.971, .307, 3.866, red), (1.164, .404, .106, gold),
                                      (4.347, .338, .244, brass), (5.217, .49, 1.613, claret),
                                      (6.012, .504, .112, brass), (6.113, .417, .161, brass)]:
            disc("Upright", mat, (x, 1.55, z), width, height, .043)
        ball("Post • cap", red, (x, 1.55, 6.17), (.373, .373, .297))
        for z in (1.313, 1.443, 4.067, 4.194):
            torus("Post • detail", brass, (x, 1.55, z), .309, .029)
        # Side gear and winding handle, mechanically indexed to the paper feed.
        axle = part("Handwheel", (s*6.903, .40, 1.137))
        disc("Clutch", iron, TOP, .81, .286, .043, AXLE, axle, teeth=52)
        disc("Clutch • flange", brass, (s*.159, 0, 0), .681, .195, .077, AXLE, axle)
        for r, mat in ((.557, burgundy), (.273, gold), (.128, iron)):
            torus("Lathe finish", mat, (s*.257, 0, 0), r, .029, AXLE, axle)
        for i in range(8):
            a = i*tau/8
            disc("Cutout", claret, (s*.26, .409*sin(a), .409*cos(a)), .105, .012,
                 .006, AXLE, axle)
        disc("Handle", yellow, (s*.504, .41, 0), .13, .56, .085, AXLE, axle)
        for f in frames:
            axle.rotation_euler.x = -feed(f)/.766
            axle.keyframe_insert("rotation_euler", index=0, frame=f)
    for z in (GUIDE_Z+.23, GUIDE_Z+.938):
        disc("Carriage • rail", chrome, (0, 1.55, z), .151, 13.24, .012, AXLE)
        for s in (-1, 1):
            disc("Rail collar", brass, (s*5.975, 1.55, z), .216, .455, .059, AXLE)
    plate("Rack", iron, (0, 1.744, GUIDE_Z+.574), (12.9, .291, .182), .049, .026)
    for i in range(-58, 59):
        plate("Tooth", brass, (i*.106, 1.572, GUIDE_Z+.574), (.063, .115, .195), .014, .011)


def punch(s):
    square = s < 0
    name = "Pail" if square else "Double"
    slide = part(name + " • bearing")
    shoe = part(name + " • block", parent=slide)
    foot = part(name + " • rubber", parent=shoe)
    glaze = crimson if square else yellow
    ink = material(name+" • inked rubber", "920011" if square else "ab4d02", .47, grain=182)
    # The shoe is sprung from the rear. Its press stem clears the meal mount.
    plate("Ram • arm", claret, (0, 1.166, .382), (.599, 1.014, .449), .243, .064, parent=shoe)
    for z in (.218, .546):
        plate("Arm • trim", brass, (0, 1.252, z), (.623, .972, .053), .204, .026, parent=shoe)
    for r, z, h, finish in [(.234, .364, .516, brass), (.212, .658, .135, iron),
                             (.194, .753, .072, gold), (.128, 3.273, 5.118, chrome),
                             (.177, 5.858, .149, brass), (.147, 5.96, .078, glaze),
                             (.23, .887, .075, burnished), (.217, .949, .054, brass)]:
        disc("Cylinder", finish, (0, 1.515, z), r, h, .023, parent=shoe)
    turns = 14
    spring = wire("Return spring", steel, [(.209*cos(a), .209*sin(a), i*.0075)
                  for i in range(turns*32+1) for a in [i*tau/32]],
                  .038, slide, pos=(0, 1.515, .955))
    plate("Slide", claret, (0, 1.546, GUIDE_Z+.576),
          (1.128, .712, 1.358), .203, .136, parent=slide)
    plate("Slide • polish", brass, (0, 1.234, GUIDE_Z+.578),
          (1.086, 1.313, .194), .161, .068, FRONT, slide)
    plate("Slide • paint", glaze, (0, 1.131, GUIDE_Z+.58),
          (.91, 1.156, .119), .136, .055, FRONT, slide)
    for x in (-.329, .329):
        for z in (.174, .985):
            screw(steel, iron, (x, 1.061, GUIDE_Z+z), .081,
                  rng.uniform(-pi, pi), slide, FRONT)
    for z in (GUIDE_Z+.23, GUIDE_Z+.938):
        disc("Slide • linear bearing", brass, (0, 1.55, z), .202, 1.307, .036, AXLE, slide)
    for z in (GUIDE_Z-.116, GUIDE_Z+1.274):
        disc("Bushing", steel, (0, 1.515, z), .266, .225, .036, parent=slide, teeth=38)

    def blank(title, finish, low, high, r, bevel, parent=shoe):
        if square:
            return plate(title, finish, (0, 0, (low+high)/2), (r*2, r*2, high-low),
                         .188, bevel, parent=parent)
        return disc(title, finish, (0, 0, (low+high)/2), r+.056,
                    high-low, bevel, parent=parent, segments=144)

    blank("Rubber • mould", grip, -PAD+.028, 0, 1.248, .016, foot)
    blank("Rubber • ink", ink, -PAD, -PAD+.033, 1.235, .008, foot)
    blank("Rubber • base", shade, 0, .104, 1.255, .025)
    blank("Curb • brass", brass, .067, .182, 1.282, .038)
    blank("Extrusion", glaze, .148, .627, 1.249, .071)
    blank("Highlight • rim", gold, .598, .642, 1.26, .018)
    blank("Top • enamel", glaze, .631, .706, 1.244, .035)
    blank("Tray • chrome", steel, .695, .758, 1.147, .026)
    blank("Tray • ivory", ivory, .744, .776, 1.125, .014)
    if square:
        text("KFC", letter, sans, (0, -1.255, .388), .749, .264, shoe)
        for side in (-1, 1):
            for j in range(3):
                plate("Pail • stripe", ivory, (side*(.587+.152*j), -1.247, .393),
                      (.079, .357, .017), .011, .006, FRONT, shoe)
            for i in (-1, 1):
                screw(brass, claret, (side*1.037, i*1.051, .777),
                      .056, rng.uniform(-pi, pi), shoe)
    else:
        # Wrap the word along the front of the round die, including its side faces.
        kind = text("McDonald's", peat, sans, TOP, 1.907, .263, shoe, TOP, .009, .003)
        for v in kind.data.vertices:
            x, y, z = (a*b for a, b in zip(v.co, kind.scale))
            angle = x/1.305
            v.co = ((1.313+z)*sin(angle), -(1.313+z)*cos(angle), .393+y)
        kind.scale = (1, 1, 1)
        kind.data.update()
        for side in (-1, 1):
            for j in range(3):
                a = side*(.857+j*.126)
                plate("Die • knurl", brass, (1.305*sin(a), -1.305*cos(a), .392),
                      (.053, .293, .022), .024, .011, (pi/2, 0, a), shoe)
    for f in frames:
        x, z, compression = stroke(f, s)
        slide.location.x, shoe.location.z, foot.scale.z = x, z, compression/PAD
        spring.location.z = z+.961
        spring.scale.z = (GUIDE_Z-.177-spring.location.z)/(turns*32*.0075)
        for item, key, axis in ((slide, "location", 0), (shoe, "location", 2),
                                (foot, "scale", 2), (spring, "location", 2),
                                (spring, "scale", 2)):
            item.keyframe_insert(key, index=axis, frame=f)
    return shoe


layer("03 • Sliding press")
rails()
mount = {-1: punch(-1), 1: punch(1)}

# These two editor-ready, self-contained miniature collections ship in this repository.
with bpy.data.libraries.load(str(HERE.parent/"food/miniatures.blend"), link=True) as (src, dst):
    dst.collections = [c for c in src.collections if c.startswith(("01 ", "02 "))]
assert len(dst.collections) == 2
finishes = {}
for source in dst.collections:
    # A normal append keeps Blender's weak path to the food file. Rebuild the two
    # parent trees with independent copies of the geometry, shaders and modifiers.
    burger = source.name.startswith("01 ")
    subgroup = layer("04 • " + ("Double sesame" if burger else "Crispy pail"))
    members = {item: item.copy() for item in source.objects}
    for donor, local in members.items():
        subgroup.objects.link(local)
        local.animation_data_clear()
        local.parent = members.get(donor.parent)
        if donor.type == "MESH":
            local.data = donor.data.copy()
            for index, surface in enumerate(donor.data.materials):
                if surface not in finishes:
                    finishes[surface] = surface.copy()
                local.data.materials[index] = finishes[surface]
    root, = [item for item in subgroup.objects if item.parent is None]
    root.parent = mount[1 if burger else -1]
    root.location = (0, -.067 if burger else -.038, .772)
    root.rotation_euler.z = radians(14 if burger else -8)
    root.scale = (.798 if burger else .631,)*3
bpy.data.batch_remove(ids=list(bpy.data.libraries))
principled(bpy.data.materials["Vermilion letterpress"])["Base Color"].default_value = rgb("ef0032")


def wood():
    oak = material("Fumed oak", "b06938", .399, 0, .146, 29, ratio=(.096, 1.6, .904))
    nt = oak.node_tree
    grain = noise(nt, -932, 416, 2.3, 4.4, (.13, 1.4, .377))
    ramp = node(nt, "ValToRGB", -525, 399)
    for elt, t, shade in zip(ramp.color_ramp.elements, (.24, .763), ("78351e", "de934e")):
        elt.position = t
        elt.color = rgb(shade)
    nt.links.new(grain, ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], principled(oak)["Base Color"])
    plate("Table", oak, (0, -14, -.345), (50, 72, .69), 1.8, .167)
    for y in (4.76, -6.11, -16.23, -26.28, -36.85):
        plate("Joint", burgundy, (0, y, -.016), (48, .021, .034), .009, .009)


def lunch():
    cotton = material("Napkin • cotton", "f9e5be", .66, grain=71)
    ruby = material("Napkin • carmine", "d61226", .677, grain=71)
    press = part("Pressed napkin", (-6.686, -6.55, 0), (0, 0, .35))
    for i in range(3):
        z = .032 + i*.061
        plate("Linen", cotton, (0, 0, z), (3.91, 5.16, .065), .064, .031,
              (0, 0, i*.009), press)
    for s in (-1, 1):
        for x, w in [(1.48, .149), (1.655, .047), (1.305, .038)]:
            plate("Embroidered stripe", ruby, (x*s, 0, .189),
                  (w, 5.11, .008), .009, .003, parent=press)
    # A fork laid diagonally across the pressed napkin.
    fork = part("Fork", (.07, -.074, .27), (0, 0, -.192), press)
    plate("Fork • handle", steel, (0, -.527, 0), (.376, 3.08, .141), .182, .067,
          parent=fork)
    plate("Fork • inlay", brass, (0, -.585, .066), (.139, 2.705, .027), .069, .013, parent=fork)
    plate("Fork • neck", steel, (0, .916, .016), (.739, .596, .127), .26, .062, parent=fork)
    for j in (-3, -1, 1, 3):
        plate("Fork • tine", steel, (.105*j, 1.59, .017), (.112, 1.095, .119), .054, .049,
              parent=fork)
    side = part("Saucer", (6.817, -7.48, .015))
    turned("Saucer • ceramic", ivory, TOP,
           [(.002, 0), (1.83, 0), (1.948, .021), (2.23, .118), (2.425, .235),
            (2.481, .284), (2.46, .321), (2.40, .329), (2.17, .221), (1.82, .127),
            (1.68, .11), (.002, .11)], parent=side, segments=128)
    torus("Saucer • lip", red, (0, 0, .323), 2.425, .041, parent=side)
    torus("Saucer • hairline", red, (0, 0, .261), 2.262, .015, parent=side)
    potato = material("Pomme frite", "ffb42a", .414, grain=17)
    brown = material("Potato crust", "f39316", .459, grain=16)
    for i in range(14):
        x = i % 5 * .293 - .718
        y = rng.uniform(-.43, .31)
        plate("Chip", potato if i % 4 else brown, (x, y, .24+.219*(i//5)),
              (.226, rng.uniform(1.66, 2.655), .233), .065, .041,
              (rng.uniform(-.04, .054), .021, .25+rng.uniform(-.14, .14)), side)
    disc("Ketchup • dish", ivory, (1.205, .626, .331), .501, .383, .123, parent=side)
    disc("Ketchup", red, (1.205, .626, .518), .457, .096, .042, parent=side)
    torus("Ramekin", ivory, (1.205, .626, .57), .482, .036, parent=side)
    for i in range(47):
        x = rng.choice((1, -1)) * rng.uniform(3.63, 6.12)
        y = rng.uniform(-16.4, -9.67)
        size = rng.uniform(.024, .054)
        ball("Sesame", cotton, (x, y, size*.41), (size*1.97, size, .51*size),
             rot=(0, 0, rng.uniform(0, pi)), segments=10)


def cafe():
    # Shallow-focus backdrop with daylight along the diner windows.
    backdrop = material("Wall • oxblood", "551220", .56)
    windows = material("Daybreak", "ffcf89", .47, light=1.96)
    linen = material("Canvas", "fff6dd", .60)
    plate("Counter wall", backdrop, (0, 16.4, 6), (54, 14.8, .42), .3, .061, FRONT)
    for j in range(-5, 6):
        x = j*4.47
        plate("Sunlit glass", windows, (x, 16, 7), (4.13, 9.27, .31), .24, .083, FRONT)
        for z, lam in ((3.44, brass), (8.74, burgundy)):
            plate("Mullion", lam, (x, 15.82, z), (4.333, .158, .166), .06, .045, FRONT)
        for s in (1, -1):
            x1 = x+s*1.124
            plate("Bench • upholstery", red if j % 2 == 0 else claret,
                  (x1, 12.683, 1.421), (2.232, 1.218, 3.988), .36, .23)
            ball("Diner light", radiance, (x1, 11.42, 4.3+rng.uniform(-1.01, .676)),
                 (.109, .109, .137))
            plate("Server", linen, (x1, 13.46, 2.162), (1.71, 2.1, .111), .069, .047)
    for s in (-1, 1):
        for j in range(7):
            ball("Window bokeh", radiance, (s*(6.342+j*.793), 7.634, 2.4+.325*j),
                 (.146, .146, .144))


layer("05 • Diner")
wood()
lunch()
cafe()
layer("06 • Light and movement")
area("Window • key", (-5.21, -4.96, 9.26), (0, 0, .73), 1223, (4.18, 3.2), (1, .92, .84))
area("Top strip", (4.64, 3.64, 6.713), (0, -.31, 1.52), 1375, (1.03, 5.95), (1, .808, .586))
area("Edge • cooler", (6.45, -4.688, 4.318), (1.46, 0, 1.63), 362, (1.056, 6.17),
     (.58, .748, 1), False)
area("Reflection • upright", (-6.69, 1.24, 3.71), (0, 0, 2.041),
     465, (.643, 5.812), (1, .603, .378), False)
area("Bounce • front", (-.15, -7.98, 3.45), (0, 0, 1.06), 153,
     (6.711, 2.061), (1, .93, .873), False)
area("Second window", (-4.16, -9.95, 9.471), (0, -15.25, 0),
     1990, (7.26, 12.432), (1, .817, .651))
area("Morning • reflected", (5.476, -21.6, 11.312), (0, -22.48, 0),
     1960, (7.487, 14.981), (.727, .876, 1), False)
area("Daylight • paper", (-3.504, -29.634, 9.558), (0, -28.14, 0),
     1635, (5.24, 9.76), (1, .893, .714))
cam = part("Ticket press • macro", data=bpy.data.cameras.new("Variable close focus"))
scene.camera = cam
cam.rotation_mode = "QUATERNION"
cam.data.clip_start, cam.data.clip_end = .09, 93
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
for f in frames:
    pos, axis, lens, focus, stop = camera(f)
    cam.location = pos
    cam.rotation_quaternion = (-Vector(axis)).to_track_quat("-Z", "Y")
    cam.data.lens = lens
    cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = focus, stop
    for key in ("location", "rotation_quaternion"):
        cam.keyframe_insert(key, frame=f)
    for key in ("lens", "dof.focus_distance", "dof.aperture_fstop"):
        cam.data.keyframe_insert(key, frame=f)

for action in bpy.data.actions:
    for channel in action.layers:
        for strip in channel.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene.frame_set(1)
bpy.ops.outliner.orphans_purge(do_recursive=True)
if args.preview:
    scene.render.resolution_percentage = args.scale
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        scene.render.filepath = str(out/f"preview_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.file.pack_all()
    for screen in bpy.data.screens:
        for area_ui in screen.areas:
            for space in area_ui.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
                if space.type == "VIEW_3D":
                    space.region_3d.view_perspective = "CAMERA"
                    space.overlay.show_overlays = False
    assert not bpy.data.libraries
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    assert not [ob for ob in scene.objects if ob.type == "FONT"]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"shot.blend"), compress=True, relative_remap=False)
