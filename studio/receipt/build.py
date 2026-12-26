"""One Way Feast · the brass register. Run in Blender 5.3 after print_ticket.py."""
import argparse
from math import cos, exp, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--width", type=int, default=1088)
parser.add_argument("--samples", type=int, default=8)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
out = args.out.resolve()
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Start Blender in background with --factory-startup.")
if not args.preview and (out / "shot.blend").exists():
    raise FileExistsError("Choose an unused output directory.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "One Way Feast · Brasil"
scene["extra_stops"] = 23
scene["delta_km"] = 1.918127
scene.frame_start, scene.frame_end = 1, 144
render = scene.render
render.engine = "BLENDER_EEVEE"
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage = 100
render.threads_mode, render.threads = "FIXED", 1
render.fps, render.fps_base = 24, 1
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.compression = 15
render.filepath = "//frames/shot_"
render.use_motion_blur = True
render.motion_blur_shutter = .34
scene.eevee.taa_render_samples = 24
scene.eevee.shadow_pool_size = "1536"
scene.eevee.shadow_ray_count = 3
scene.eevee.shadow_step_count = 8
scene.eevee.motion_blur_steps = 1
scene.eevee.use_fast_gi = True
scene.eevee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
scene.eevee.fast_gi_distance = .45
scene.eevee.fast_gi_ray_count = 3
scene.eevee.bokeh_max_size = 240
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Blue hour")
scene.world.color = (.038, .073, .13)
rng = random.Random(1923)
front, side = (pi / 2, 0, 0), (0, pi / 2, 0)


def ease(x, a, b):
    u = min(1, max(0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def group(title):
    col = bpy.data.collections.new(title)
    scene.collection.children.link(col)
    return col


def obj(title, data=None, pos=(0, 0, 0), angles=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(title, data)
    layer.objects.link(ob)
    ob.parent = parent
    ob.location = pos
    ob.rotation_euler = angles
    return ob


def mesh(title, verts, faces, mat, pos=(0, 0, 0), angles=(0, 0, 0), parent=None):
    data = bpy.data.meshes.new(title)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(mat)
    return obj(title, data, pos, angles, parent)


def rgb(hexcode):
    def lin(i):
        x = int(hexcode[i:i+2], 16) / 255
        return x / 12.92 if x <= .04045 else ((x+.055) / 1.055) ** 2.4
    return tuple(lin(i) for i in (0, 2, 4)) + (1,)


def coat(title, tone, rough=.35, metal=0, glaze=0, grain=0, emission=0):
    mat = bpy.data.materials.new(title)
    mat.diffuse_color = rgb(tone)
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = mat.diffuse_color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = glaze
    p.inputs["Coat Roughness"].default_value = .18
    p.inputs["Emission Color"].default_value = mat.diffuse_color
    p.inputs["Emission Strength"].default_value = emission
    if grain:
        uv = nt.nodes.new("ShaderNodeTexCoord")
        uv.location = -1120, -60
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = -890, -60
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 2.5
        nt.links.new(uv.outputs["Object"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = -480, -100
        bump.inputs["Distance"].default_value = .13 / grain
        bump.inputs["Strength"].default_value = .21
        nt.links.new(noise.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return mat


def glow(mat, keys):
    strength = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for frame, value in keys:
        strength.default_value = value
        strength.keyframe_insert("default_value", frame=frame)


def profile(name, mat, pos, depth, bevel, ring, angles, parent):
    # Extrude a rounded profile with a second, independent radius along its rim.
    b = min(bevel, depth * .49)
    steps = 5 if b else 0
    verts, faces = [], []
    for sign in (-1, 1):
        for k in range(steps + 1):
            theta = (k if sign > 0 else steps - k) * pi / 2 / max(steps, 1)
            z = sign * (depth / 2 - b + b * sin(theta))
            poly = ring(b * (1 - cos(theta)))
            count, base = len(poly), len(verts)
            verts.extend((x, y, z) for x, y in poly)
            if base:
                for i in range(count):
                    p, q = base + i, base + (i + 1) % count
                    faces.append((p-count, q-count, q, p))
    faces.extend([tuple(reversed(range(count))), tuple(range(base, base + count))])
    ob = mesh(name, verts, faces, mat, pos, angles, parent)
    for face in ob.data.polygons[:-2]:
        face.use_smooth = True
    return ob


def plate(name, mat, pos, size, radius, bevel, angles=front, parent=None):
    w, h, d = size
    rad = min(radius, w * .499, h * .499)
    steps = 12 if rad > .12 else 6
    def ring(inset):
        r = max(.0001, rad - inset)
        a, b = w/2 - inset - r, h/2 - inset - r
        return [(sx*a + r*cos((j + i/steps) * pi/2),
                 sy*b + r*sin((j + i/steps) * pi/2))
                for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
                for i in range(steps + 1)]
    return profile(name, mat, pos, d, bevel, ring, angles, parent)


def deck(name, mat, pos, size, radius, bevel):
    return plate(name, mat, pos, size, radius, bevel, (0, 0, 0))


def disk(name, mat, pos, radius, depth, bevel=.005, angles=front, parent=None, teeth=0):
    n = 4*teeth if teeth else 64
    def ring(t):
        return [((radius - t - (.018 if teeth and i % 4 < 2 else 0)) * cos(i*tau/n),
                 (radius - t - (.018 if teeth and i % 4 < 2 else 0)) * sin(i*tau/n))
                for i in range(n)]
    return profile(name, mat, pos, depth, bevel, ring, angles, parent)


def screw(x, y, z, r=.055):
    disk("Countersink", dark, (x, y, z), r*1.14, .018)
    disk("Polished screw", brass, (x, y-.011, z), r, .024, .01)
    plate("Slot", bronze, (x, y-.023, z), (r*1.35, r*.23, .004), .005, .001,
          (pi/2, rng.uniform(-1.4, 1.4), 0))


def label(text, pos, width, height, mat, parent=None, angles=front):
    data = bpy.data.curves.new(text, "FONT")
    data.body = text
    data.align_x, data.align_y = "CENTER", "CENTER"
    data.extrude = .006
    data.bevel_depth = .003
    data.materials.append(mat)
    ob = obj(text, data, pos, angles, parent)
    bpy.context.view_layer.update()
    bounds = [Vector(v) for v in ob.bound_box]
    dims = max(bounds, key=lambda p: p.x).x - min(bounds, key=lambda p: p.x).x
    high = max(p.y for p in bounds) - min(p.y for p in bounds)
    center = (min(p.x for p in bounds)+dims/2, min(p.y for p in bounds)+high/2)
    m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob, do_unlink=True)
    for v in m.vertices:
        v.co.x -= center[0]
        v.co.y -= center[1]
    lettering = obj(text, m, pos, angles, parent)
    lettering.scale = (width/dims, height/high, height/high)
    return lettering


sea = coat("Petrol · stove enamel", "076267", .285, .34, .32, 86)
jade = coat("Lagoon · trim", "189694", .25, .32, .38, 80)
dark = coat("Deep sea · bakelite", "05212B", .28, .18, .3, 110)
ink = coat("Black · roller rubber", "07111B", .54, grain=100)
brass = coat("Champagne brass", "FFCB77", .225, .85, .12, 175)
bronze = coat("Patinated brass", "89552C", .32, .76, grain=110)
steel = coat("Nickel", "BAD2D6", .215, .9, grain=95)
orange = coat("Vermilion lacquer", "F53B14", .24, .16, .55, 115)
ivory = coat("Ivory bakelite", "FFE1A1", .26, .05, .37, 114)
glass = coat("Smoked glass", "0F171C", .22, .27, .16)
amber = coat("Filament · readout", "FFAA3A", .42, emission=4)
standby = coat("Filament · unlit", "291E1C", .48)
lamp = coat("Cherry indicator", "FF3008", .2, glaze=.48, emission=2)
glow(lamp, [(1, .35), (8, .45), (10, 4), (43, 3), (45, 6), (55, 1), (94, .5), (97, 5), (113, 1)])
glow(amber, [(1, 0), (96, 0), (97, 7), (102, 3.4), (144, 3.3)])
layer = group("01 · Enamel register")
deck("Feet", dark, (0, -.45, .115), (4.94, 3.3, .22), .45, .102)
deck("Floating plinth", sea, (0, -.45, .39), (5.04, 3.4, .52), .48, .17)
deck("Gold piping", brass, (0, -.45, .29), (5.06, 3.42, .037), .49, .014)
deck("Keyboard well", dark, (0, -1.583, .638), (4.48, .99, .08), .25, .035)
plate("Shell", sea, (0, .04, 1.285), (4.83, 1.878, 2.10), .49, .255)
plate("Belt", dark, (0, .288, 1.285), (4.85, 1.9, .083), .5, .018)
plate("Inlaid seam", brass, (0, .29, 1.285), (4.86, 1.91, .032), .51, .012)
for sign in (-1, 1):
    for i in range(3):
        plate("Side vents", dark, (2.414*sign, -.31, 1.09+.162*i),
              (.06, .72, .03), .03, .011, side)
    screw(sign*2.04, -1.013, 1.03)
    screw(sign*2.04, -1.013, 1.84)
    for i in range(3):
        plate("Wing", brass, (sign*(1.95-.047*i), -1.018, 1.55-.115*i),
              (.42-.094*i, .063, .053), .031, .021)
for row in range(2):
    for j in range(9):
        x = (j-4)*.47
        anchor = obj(f"Key {row}.{j}", pos=(x, -1.84+.435*row, .676+.082*row), angles=(.14, 0, 0))
        disk("Stem", bronze, (0, 0, 0), .127, .18, .02, (0, 0, 0), anchor)
        for r, z, thick, mat in [(.204, .079, .09, brass), (.181, .127, .084,
                                 orange if j == 8 else (ivory if row else jade))]:
            disk("Round key", mat, (0, 0, z), r, thick, .031, (0, 0, 0), anchor)
        letter = "123456789"[j] if row else "0C<>%+-/="[j]
        width = .042 if letter == "1" else .083
        height = {"-": .017, "=": .052}.get(letter, .108)
        label(letter, (0, 0, .1725), width, height,
              dark if row else ivory, anchor, (0, 0, 0))
        if (row, j) in {(0, 3), (0, 8)}:
            z = anchor.location.z
            beat = 9 if j == 3 else 97
            for f, dz in [(beat-4, 0), (beat, -.093), (beat+1, -.093), (beat+5, 0)]:
                anchor.location.z = z+dz
                anchor.keyframe_insert("location", frame=f)

layer = group("02 · Odometer")
for mat, y, w, h, d, rad, b in [
    (dark, -1.022, 3.42, 1.24, .168, .27, .062),
    (brass, -1.085, 3.35, 1.166, .135, .241, .05),
    (bronze, -1.12, 3.234, 1.05, .09, .194, .041),
    (ink, -1.153, 3.16, .971, .05, .16, .02),
    (glass, -1.179, 3.065, .88, .025, .125, .011)]:
    plate("Dial", mat, (0, y, 1.451), (w, h, d), rad, b)
plate("Nameplate", brass, (0, -1.008, 2.121), (1.12,.172,.094), .081, .034)
plate("Enamel inset", dark, (0, -1.057, 2.121), (1.061,.136,.026), .067, .012)
label("D E S V I O", (0, -1.073, 2.121), .808, .073, ivory)
for sign in (-1, 1):
    plate("Ruler", brass, (sign*.985, -.974, 2.121), (.708, .021, .071), .008, .006)
disk("Pilot · seat", bronze, (1.79, -1.018, 1.846), .104, .04, .015)
disk("Pilot · bezel", brass, (1.79, -1.046, 1.846), .089, .028, .01)
disk("Pilot · lens", lamp, (1.79, -1.072, 1.846), .067, .065, .032)
for i in range(3):
    deck("Crown", brass, (-1.79, -1.023, 1.81+.042*i), (.105+.061*i, .037, .018), .008, .007)

amber.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = standby.diffuse_color
z0, y0 = 1.465, -1.201
for i, (x, lit) in enumerate([(-.715, "bc"), (-.055, "abcdfg"), (.491, "abdeg")]):
    active = coat("Filament · %d" % i, "FFB53E", .46)
    active.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = standby.diffuse_color
    glow(active, [(1, 0), (96, 0), (97, 7), (102, 3.4), (144, 3.3)])
    tick = coat("Scan · %d" % i, "FFAC36", .45)
    tick.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = standby.diffuse_color
    pulse = [(1, 0)]
    for start in range(7 + i*7, 86, 25):
        pulse += [(start, 0), (start+3, 1.5), (start+11, 0)]
    glow(tick, pulse + [(96, 0), (97, 7 if "g" in lit else 0), (102, 3.4 if "g" in lit else 0),
                        (144, 3.3 if "g" in lit else 0)])
    for j, (dx, dz, vertical) in enumerate([
            (0, .279, False), (.164, .139, True), (.164, -.139, True), (0, -.279, False),
            (-.164, -.139, True), (-.164, .139, True), (0, 0, False)]):
        l, w = (.131 if vertical else .154), .041
        coords = [(-l, 0), (-l+w, -w), (l-w, -w), (l, 0), (l-w, w), (-l+w, w)]
        if vertical:
            coords = [(-v, u) for u, v in coords]
        mat = tick if j == 6 else (active if "abcdefg"[j] in lit else standby)
        mesh("LED strip", [(x+u+(.105*(dz+v))+dx, y0, z0+v+dz) for u,v in coords],
             [tuple(range(6))], mat)
for w,h in [(.315,.065), (.065,.315)]:
    plate("Plus", amber, (-1.182, y0, z0), (w, h, .006), .016, .002)
disk("Decimal", amber, (-.371, y0, z0-.26), .055, .006)
mesh("Comma", [(-.417, y0, z0-.26), (-.443, y0, z0-.389),
               (-.342, y0, z0-.297), (-.336, y0, z0-.26)], [(0,1,2,3)], amber)
label("km", (1.086, y0, z0-.093), .548, .293, amber)

layer = group("03 · Feed and cutter")
deck("Platen gasket", dark, (0, 0, 2.237), (3.94, .98, .132), .225, .055)
deck("Brass aperture", brass, (0, 0, 2.302), (3.852, .907, .105), .213, .04)
deck("Throat", ink, (0, 0, 2.35), (3.7, .768, .074), .19, .034)
feed = obj("Feed wheel", pos=(0, .213, 2.418))
disk("Roller", ink, (0, 0, 0), .196, 3.48, .015, side, feed)
for sign in (-1, 1):
    for x, r, d, mat, teeth in [(1.52, .207, .15, bronze, 42), (1.65, .219, .075, brass, 0),
                                (1.93, .11, .66, steel, 0), (2.14, .262, .16, brass, 48),
                                (2.23, .19, .057, sea, 0), (2.265, .135, .055, brass, 0),
                                (2.29, .083, .039, bronze, 0)]:
        disk("Thumbwheel", mat, (x*sign, 0, 0), r, d, .012, side, feed, teeth)
    for i in range(8):
        disk("Bearing", ink, (2.227*sign, .16*cos(i*pi/4), .16*sin(i*pi/4)),
             .015, .076, .005, side, feed)
    deck("Shoulder", sea, (1.876*sign, .098, 2.347), (.324, .868, .552), .158, .151)
    deck("Guide", brass, (1.875*sign, .102, 2.49), (.344, .882, .049), .165, .019)
    screw(1.867*sign, -.33, 2.371, .065)
deck("Cutter", steel, (0, -.175, 2.402), (3.421, .275, .092), .044, .031)
deck("Blade", bronze, (0, -.22, 2.414), (3.34, .097, .086), .045, .02)
for j in range(57):
    x = (j-28)*.0571
    mesh("Tooth", [(x-.028, -.151, 2.451), (x+.028, -.151, 2.451), (x, -.063, 2.479)],
         [(0,1,2)], brass)

layer = group("04 · Continuous thermal stock")
ticket = coat("Recycled ivory · heat-sensitive", "FFFDED", .78, grain=187)
node = ticket.node_tree
im = bpy.data.images.load(str(out / "ticket.png"))
im.pack()
im.filepath = "//ticket.png"
for file in im.packed_files:
    file.filepath = im.filepath
tex = node.nodes.new("ShaderNodeTexImage")
tex.location = -640, 350
tex.image = im
tex.extension = "EXTEND"
node.links.new(tex.outputs["Color"], node.nodes["Principled BSDF"].inputs["Base Color"])
nx, ny = 100, 85
width, length = 2.91, 2.91*2360/2200


def advance(f):
    step = (f-9) / 35
    if step <= 0:
        return .128
    if step >= 1:
        return length
    u = .33 * step + .67 * ease(step, 0, 1)
    return .128 + (length - .128)*u + .004*sin(15*tau*step)


def stock(f):
    # On the reel, arc length is measured on a circle. Beyond the cutter
    # an integrated tangent controls the leading edge and its settling wave.
    dist = advance(f)
    ring = .39
    base = 2.392
    fly = ease(f, 8, 44)
    shake = .041 * sin(f*1.77) * fly * (1 - ease(f, 44, 55))
    after = max(0, f - 44)
    kick = .255 * exp(-after*.126) * sin(.59*after)
    vy, vz, offset = 0, 0, 0
    rows = []
    for j in range(ny + 1):
        s = dist - length*(1-j/ny)
        if s < 0:
            # Two opposed quarter-turns enter the cassette. A lower bend
            # takes up the remainder without shortening the hidden stock.
            q = -s / ring
            if q < pi / 2:
                y, z = ring*(1-cos(q)), base-ring*sin(q)
            elif q < pi:
                y, z = ring*(1-cos(q)), base-ring*(2-sin(q))
            else:
                lower = -s-pi*ring-.78
                angle = max(0, lower / ring)
                y = ring*(1+cos(angle))
                z = base-2*ring-.78-min(0, lower)-ring*sin(angle)
        else:
            ds = s - offset
            t = (s + offset) / (2*length)
            bend = .46*sin(4.75*t) - .56*ease(t, .735, .995) + t*(shake+kick)
            vy += ds*sin(bend)
            vz += ds*cos(bend)
            offset, y, z = s, vy, base+vz
        for i in range(nx + 1):
            x = i/nx*2-1
            u = max(0, s/length)
            ripple = u*(.062*x*x + .017*sin(x*5+u*3.9) + .087*x*u)
            tooth = .036*(i % 2)*max(0, (j-ny+3)/3)
            rows.append((x*width/2, y+ripple, z-.048*x*u*u-tooth))
    return rows


faces = [(a,a+1,a+nx+2,a+nx+1) for j in range(ny) for a in range(j*(nx+1), j*(nx+1)+nx)]
paper = mesh("BRASIL · 23 × KFC", stock(9), faces, ticket)
for poly in paper.data.polygons:
    poly.use_smooth = True
uv = paper.data.uv_layers.new(name="Thermal print")
for index, loop in enumerate(paper.data.loops):
    j, i = divmod(loop.vertex_index, nx+1)
    uv.data[index].uv = (i/nx, j/ny)
paper.shape_key_add(name="Feed · 009")
keys = paper.data.shape_keys
keys.use_relative = False
for f in range(9, 81):
    if f > 9:
        key = paper.shape_key_add(name=f"Feed · {f:03}")
        key.data.foreach_set("co", [v for p in stock(f) for v in p])
    keys.eval_time = 10*(f-9)
    keys.keyframe_insert("eval_time", frame=f)
    feed.rotation_euler.x = -advance(f)/.196
    feed.keyframe_insert("rotation_euler", frame=f)
paper.modifiers.new("Paper · 0.12 mm", "SOLIDIFY").thickness = .003

layer = group("05 · Night counter")
counter = coat("Midnight stone", "0B1A2D", .315, .26, .13, 82)
wall = coat("Diner · navy", "0B2941", .73, emission=.44)
warm = coat("Filaments", "FF973B", emission=1.84)
warm_dim = coat("Other side of the street", "A9613F", emission=.51)
cool = coat("Neon", "1DA8C4", emission=.47)
window = coat("Night glazing", "051326", .44, .3, emission=.55)
deck("Counter", counter, (0, 0, -.25), (50, 18, .5), 1, .1)
plate("Panorama", wall, (0, 30, 0), (90, 40, .8), .25, .2)
for j in range(-10, 10):
    x, y = j*2.89, 19+rng.uniform(0,3)
    plate("Window", window, (x, y+.53, 3), (2.75, 11, .22), .36, .1)
    for i in range(12):
        xx = x + (i%3-1)*.86
        z = -1 + 1.12*(i//3) + rng.uniform(-.36, .36)
        if rng.random() < .26:
            disk("Distant window", warm_dim, (xx, y, z), rng.uniform(.07,.22), .06)
    for i in range(3):
        disk("Lantern", warm if j%3 else cool, (x+.89*i, y, 4.17 + .68*cos(j)),
             rng.uniform(.06,.162), .06)
for i in range(-10, 11):
    x = i * 1.67
    disk("Garland", warm, (x, 9, 4.76+.63*cos(x*.58)), rng.uniform(.064,.137), .044)
plate("Back bar", wall, (0,9,.49), (44, 1.08, 1), .25, .21)
plate("Chrome trim", steel, (0,8.48,.87), (44, .085, .08), .042, .018)
plate("Gas tube", cool, (0,8.46,.64), (44, .037, .06), .018, .016)
for i in range(6):
    x = -11+4*i
    plate("Upright", window, (x, 10, 3), (.11, 10, .8), .055, .04)
    plate("Window frame", bronze, (x, 9.6, 3), (.04, 10, .06), .02, .01)

# Local copies avoid absolute library links and retain editable sesame meshes.
source = Path(__file__).resolve().parents[1] / "food/miniatures.blend"
with bpy.data.libraries.load(str(source), link=True) as (available, local):
    local.collections = [n for n in available.collections if n.startswith("01")]
burger = group("05b · Order on the counter")
copies, mats = {}, {}
for donor in local.collections[0].objects:
    part = donor.copy()
    burger.objects.link(part)
    if donor.type == 'MESH':
        part.data = donor.data.copy()
        for i, mat in enumerate(donor.data.materials):
            if mat not in mats:
                mats[mat] = mat.copy()
            part.data.materials[i] = mats[mat]
    copies[donor] = part
for donor, part in copies.items():
    part.parent = copies.get(donor.parent)
    part.animation_data_clear()
bpy.data.batch_remove(ids=list(bpy.data.libraries))
bun = next(ob for ob in burger.objects if ob.type == "EMPTY")
for mat in mats.values():
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Specular IOR Level"].default_value = .12
    bsdf.inputs["Coat Weight"].default_value *= .24
    color = bsdf.inputs["Base Color"]
    if color.is_linked:
        ramp = color.links[0].from_node
        for stop in ramp.color_ramp.elements:
            stop.color = tuple(x*.28 for x in stop.color[:3]) + (1,)
    else:
        color.default_value = tuple(x*.28 for x in color.default_value[:3]) + (1,)
cx, cy = -4.86, 1.37
bun.location = (cx,cy,.126)
bun.scale = (.598,)*3
bun.rotation_euler.z = .4
for m, z, r, d in [(dark, .055, 1.38, .1), (bronze, .108, 1.4, .044), (dark,.131,1.33,.046)]:
    disk("Serving dish", m, (cx,cy,z), r, d, .02, (0,0,0))

layer = group("06 · Camera and lighting")


def aim(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat("-Z", "Y").to_euler()


def softbox(name, pos, target, power, dims, tone):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.energy, data.size, data.size_y, data.color = power, *dims, tone
    ob = obj(name, data, pos)
    aim(ob, target)
    return ob


softbox("Honey", (-4.7,-4.2,7.8), (0,0,2.2), 821, (3.4,2.45), (1,.76,.5))
softbox("Blue edge", (4.2,3,5.5), (0,0,2), 970, (2,4), (.25,.67,1))
softbox("Gold edge", (-2.2,2.7,6), (0,0,2.4), 870, (1.45,3), (1,.43,.15))
softbox("Turquoise return", (4,-4,3.5), (0,0,2), 230, (1.5,5), (.63,.9,1))
softbox("Front", (0,-6,3.5), (0,0,2), 88, (5,3), (1,.85,.67))

# A thin frosted return runs along the display. Its amber spill changes
# with the same detent as the seven-segment readout.
spill = softbox("Filament spill", (0,-1.245,1.25), (0,-1.8,.65), 0, (2.65,.23), (1,.31,.035))
spill.data.use_shadow = False
for frame, power in [(1,0), (96,0), (97,3.6), (102,1.8), (144,1.8)]:
    spill.data.energy = power
    spill.data.keyframe_insert("energy", frame=frame)
softbox("Window return", (2,12,3), (-1,22,2), 1130, (5,7), (.12,.55,1))
softbox("Paper edge", (1.7,-.45,6.2), (0,.13,4.73), 98, (.41,2.4), (1,.86,.59))

cam = obj("Camera", bpy.data.cameras.new("Dolly · 73mm"))
scene.camera = cam
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
cam.data.clip_start = .1
cam.data.clip_end = 100
cam.data.lens = 73
for f in range(1, 145):
    t = (f-1)/143
    rise = ease(f, 7, 54)
    settle = ease(f, 47, 144)
    az = radians(-23 + 27*t + 11*rise)
    el = radians(24-14*rise+2*settle)
    dist = 14.3 + 7.8*rise - 1.2*settle
    aim_z = 1.95 + .94*rise + .04*settle
    axis = Vector((sin(az)*cos(el), -cos(az)*cos(el), sin(el)))
    target = Vector((0, -.21, aim_z))
    cam.location = axis*dist + target
    aim(cam, target)
    cam.data.shift_x = -.206+.03*rise
    rack = ease(f, 81, 100)
    focus = Vector((0,-.12,2.46)).lerp(Vector((0,.27,4.05)), rise)
    focus = focus.lerp(Vector((0,-1.17,1.46)), rack*.73)
    cam.data.dof.focus_distance = (cam.location-focus).dot(axis)
    cam.data.dof.aperture_fstop = .138+.16*rise
    for prop in ["location", "rotation_euler"]:
        cam.keyframe_insert(prop, frame=f)
    for prop in ["shift_x","dof.focus_distance","dof.aperture_fstop"]:
        cam.data.keyframe_insert(prop, frame=f)
# Keep continuous motion through subframes during the feed.
for track in (cam, cam.data, keys, feed):
    for channel in track.animation_data.action.layers:
        for strip in channel.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "LINEAR"

for f, title in [(1, "The crown"), (9, "Feed"), (45, "23 × KFC"), (97, "Desvio +1,92 km")]:
    scene.timeline_markers.new(title, frame=f)

# Optical diffusion in scene-linear light. No typesetting in compositing.
comp = bpy.data.node_groups.new("Opal diffusion", "CompositorNodeTree")
scene.compositing_node_group = comp
comp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
source_node = comp.nodes.new("CompositorNodeRLayers")
glare = comp.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Fog Glow"
glare.inputs["Threshold"].default_value = 1.12
glare.inputs["Size"].default_value = .69
glare.inputs["Strength"].default_value = .38
result = comp.nodes.new("NodeGroupOutput")
source_node.location, glare.location, result.location = (-420,0),(-140,0),(160,0)
comp.links.new(source_node.outputs["Image"], glare.inputs["Image"])
comp.links.new(glare.outputs["Image"], result.inputs[0])

if args.preview:
    render.resolution_x, render.resolution_y = args.width, round(args.width*9/16)
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        render.filepath = str(out / f"key_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.frame_set(118)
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
    assert im.packed_file
    assert not bpy.data.libraries
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "shot.blend"), compress=True, relative_remap=False)
