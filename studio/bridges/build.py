"""Build a fully editable EEVEE miniature, including the road ribbons and camera."""
import argparse
import bisect
from math import atan2, cos, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
parser.add_argument('--preview', type=int, nargs='+', metavar='FRAME')
parser.add_argument('--scale', type=int, default=33, help='Preview resolution percentage')
parser.add_argument('--samples', type=int, default=6, help='Preview samples')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
work = args.directory.resolve()
if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('Use a new background Blender process with --factory-startup.')
if not args.preview and (work / 'shot.blend').exists():
    raise FileExistsError('Use a fresh output directory.')
work.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Three ends • two tickets'
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 240
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 15
scene.render.filepath = '//frames/shot_'
scene.render.use_stamp_filename = False
scene.eevee.taa_render_samples = 16
scene.eevee.shadow_ray_count = 3
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.world = bpy.data.worlds.new('Twilight')
scene.world.color = (.075, .125, .22)
rng = random.Random(3137)
NORTH, SOUTH, TERMINAL = 3.13, -1.55, 7.24
TURF, PAVE = .405, .483
BULB, NECK = .56, 2.10


def folder(name):
    data = bpy.data.collections.new(name)
    scene.collection.children.link(data)
    return data


def add(name, data=None, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, data)
    group.objects.link(ob)
    ob.location = loc
    ob.parent = parent
    return ob


def rgb(hexcode):
    def channel(pair):
        x = int(pair, 16) / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(channel(hexcode[k:k + 2]) for k in (0, 2, 4))


def paint(name, color, rough=.4, metal=0, emit=0, grain=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(color), 1)
    nt = mat.node_tree
    p = nt.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = mat.diffuse_color
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = mat.diffuse_color
        p.inputs['Emission Strength'].default_value = emit
    if grain:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        geo.location = (-970, 0)
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.location = (-720, 0)
        n.inputs['Scale'].default_value = grain
        n.inputs['Detail'].default_value = 2
        bump = nt.nodes.new('ShaderNodeBump')
        bump.location = (-430, 0)
        bump.inputs['Strength'].default_value = .19
        bump.inputs['Distance'].default_value = .14 / grain
        nt.links.new(geo.outputs['Position'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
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
        self.lathe([[(x + a * cos(angle) - b * sin(angle),
                      y + a * sin(angle) + b * cos(angle), z + h)
                     for a, b in [(-u, -v), (u, -v), (u, v), (-u, v)]]
                    for h in (-w, w)], [mat])

    def rod(self, mat, p, q, r, r2=None, n=10):
        a, b = Vector(p), Vector(q)
        ax = (b - a).normalized()
        cross = (0, 0, 1) if abs(ax.z) < .9 else (0, 1, 0)
        u = Vector(cross).cross(ax).normalized()
        v = ax.cross(u)
        ring = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n)]
        self.lathe([[c + d * s for d in ring] for c, s in
                    [(a, r), (b, r if r2 is None else r2)]], [mat])

    def pole(self, mat, xy, z1, z2, r, r2=None, n=10):
        self.rod(mat, (*xy, z1), (*xy, z2), r, r2, n)

    def rock(self, mat, xyz, size):
        x, y, z = xyz
        rx, ry, rz = size
        levels = []
        a = rng.random() * tau
        for h, scale in [(-.65, .7), (0, 1), (.58, .77), (.89, .34)]:
            a += .24
            levels.append([(x + rx * scale * cos(a + i * tau / 7),
                            y + ry * scale * sin(a + i * tau / 7), z + rz * h)
                           for i in range(7)])
        self.lathe(levels, [mat] * 3)

    def finish(self, name, bevel=0, parent=None, loc=(0, 0, 0), segments=2):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.update()
        ob = add(name, mesh, loc, parent)
        if bevel:
            b = ob.modifiers.new('Edge glints', 'BEVEL')
            b.segments = segments
            b.width = bevel
            b.use_clamp_overlap = False
            b.harden_normals = True
            b.angle_limit = .62
            ob.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
        return ob


def line(name, mat, points, radius, loop=False, parent=None):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    curve.use_fill_caps = True
    curve.twist_mode = 'Z_UP'
    s = curve.splines.new('POLY')
    s.points.add(len(points) - 1)
    s.points.foreach_set('co', [c for p in points for c in (*p, 1)])
    s.use_cyclic_u = loop
    curve.materials.append(mat)
    return add(name, curve, parent=parent)


def ring(name, mat, x, y, z, rad, width, parent=None):
    return line(name, mat, [(x + rad * cos(tau * i / 96), y + rad * sin(tau * i / 96), z)
                            for i in range(96)], width, True, parent)


def lamp(name, loc, color, power, size, target=None, shadows=False, kind='AREA'):
    data = bpy.data.lights.new(name, kind if target else 'POINT')
    data.energy = power
    data.color = rgb(color)
    data.use_shadow = shadows
    if data.type == 'AREA':
        data.shape, data.size = 'DISK', size
    else:
        data.shadow_soft_size = size
    ob = add(name, data, loc)
    if target:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def keys(obj, frame, *props):
    for prop in props:
        obj.keyframe_insert(data_path=prop, frame=frame)


navy = paint('Iron • Prussian blue', '14334A', .31, .43)
gun = paint('Gunmetal', '354D63', .31, .55)
brass = paint('Spun brass', 'F6B854', .26, .68)
silver = paint('Nickel', 'D4E5EA', .21, .78)
ivory = paint('Bone china', 'FFF2C9', .32, .14)
copper = paint('Copper enamel', 'C96131', .33, .43)
oak = paint('Cherry wood', '743F2C', .58)
mint = paint('Mint enamel', '74C3BE', .32, .38)
lapis = paint('Petrol enamel', '136A78', .31, .38)
cherry = paint('Roof • vermilion', 'E5301B', .35, .08)
ochre = paint('Roof • amber', 'FFAB13', .36, .06)
bulb = paint('Tungsten', 'FFB044', .24, emit=12)
pane = paint('Hearth', 'FF9932', .24, emit=5)
glass = paint('Reflector', 'FFF1CC', .24, emit=16)
stop = paint('Brake lights', 'FF2104', .28, emit=7)
asphalt = paint('Asphalt', '263B50', .64, grain=67)
edge = paint('Granite', 'A1B9B9', .51)
stripe = paint('Road paint', 'EEDBA5', .55)
pines = [paint('Fir • ' + key, key, .61) for key in ('104D52', '10726C', '15988A', '58BBA1')]
stone = [paint('Gneiss • ' + key, key, .54) for key in ('30526B', '4A7285', '81A6A6')]
soil = paint('Cliff • deep slate', '163955', .52, grain=20)
moss = paint('Moss', '23868D', .67, grain=40)
coast = paint('Coastline', '57B9B6', .36, .18)
tidal = paint('Tide line', '0B4F68', .34, .34, emit=.21)
foam = paint('Foam', '28929D', .36, emit=.26)
def ink(title, col, strength):
    mat = paint(title, col)
    tree = mat.node_tree
    node = tree.nodes.new('ShaderNodeEmission')
    tree.nodes.remove(tree.nodes.get('Principled BSDF'))
    node.inputs['Color'].default_value = mat.diffuse_color
    node.inputs['Strength'].default_value = strength
    tree.links.new(node.outputs['Emission'], tree.nodes.get('Material Output').inputs['Surface'])
    return mat


gold = ink('First passage', 'FFB622', 1.16)
red = ink('Return passage', 'FF3303', 1.022)


group = folder('01 • Atlantic')
# Only the water normal moves. Silhouettes and bridge footings stay stable.
sea = paint('Ink • ripple', '061324', .434, .021, emit=.57)
nt = sea.node_tree
p = nt.nodes.get('Principled BSDF')
geo = nt.nodes.new('ShaderNodeNewGeometry')
geo.location = (-1040, 0)
n = nt.nodes.new('ShaderNodeTexNoise')
n.location = (-770, 0)
p.inputs['Specular IOR Level'].default_value = .083
n.noise_dimensions = '4D'
n.inputs['Scale'].default_value = 3.2
n.inputs['Detail'].default_value = 3.0
for f, w in [(1, 0), (240, .92)]:
    n.inputs['W'].default_value = w
    keys(n.inputs['W'], f, 'default_value')
b = nt.nodes.new('ShaderNodeBump')
b.location = (-480, 0)
b.inputs['Strength'].default_value = .17
b.inputs['Distance'].default_value = .091
nt.links.new(geo.outputs['Position'], n.inputs['Vector'])
nt.links.new(n.outputs['Fac'], b.inputs['Height'])
nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
s = Parts()
s.box(sea, (0, 0, -.04), (260, 260, .08))
s.finish('Night water')


def island(name, x, y, rx, ry, phase):
    def contour(a, k, h):
        m = k * (1 + .051 * sin(3 * a + phase) + .032 * sin(5 * a - phase)
                 + .018 * cos(8 * a + phase) + .013 * sin(13 * a))
        return x + rx * m * cos(a), y + ry * m * sin(a), h

    land = Parts()
    land.lathe([[contour(i * tau / 80, k, h) for i in range(80)] for k, h in
                [(1.01, -.1), (1.01, .064), (.98, .11), (.975, .28),
                 (.962, .30), (.95, .38), (.929, TURF)]],
               [lapis, coast, soil, brass, coast, moss])
    land.finish(name + ' • relief', .008)
    for k, mat, r in [(1.055, foam, .009), (1.12, tidal, .01), (1.21, tidal, .006)]:
        line(name + ' • depth', mat, [contour(i * tau / 144, k, .003)
                                     for i in range(144)], r, True)
    fringe = Parts()
    for _ in range(30):
        a = rng.uniform(0, tau)
        xyz = contour(a, rng.uniform(1.01, 1.082), .03)
        if abs(xyz[1] - SOUTH) < .63 or abs(xyz[0]) < .63:
            continue
        k = rng.uniform(.045, .18)
        fringe.rock(rng.choice(stone), xyz, (1.15 * k, k, 1.45 * k))
    fringe.finish(name + ' • skerries', .003)


island('West', -TERMINAL, SOUTH, 1.95, 1.61, 1)
island('East', TERMINAL, SOUTH, 2.00, 1.64, 3)
island('North', 0, NORTH, 2.13, 1.64, 4)
island('Mainland', 0, SOUTH, 2.38, 1.45, 1.5)

# Small broken glints trace the edge of the archipelago.
crests = Parts()
for _ in range(125):
    x, y = rng.uniform(-9.5, 9.5), rng.uniform(-3.3, 4.0)
    if abs(y - SOUTH) < .84 or (abs(x) < 2.1 and y > -.9):
        continue
    for j in range(rng.randint(1, 3)):
        w = rng.uniform(.038, .21)
        ink_mat = rng.choice([foam, tidal, tidal])
        a, b, dy = x + rng.uniform(-.15, .15), y + .06 * j, rng.uniform(-.018, .018)
        crests.rod(ink_mat, (a - w * .5, b, .007), (a, b + dy, .007), .002, .008, n=6)
        crests.rod(ink_mat, (a, b + dy, .007), (a + w * .5, b, .007), .008, .002, n=6)
crests.finish('Brush strokes')


group = folder('02 • Roads')
road = Parts()
road.box(asphalt, (0, SOUTH, PAVE - .055), (2 * TERMINAL, .86, .11))
road.box(asphalt, (0, (SOUTH + NECK) / 2, PAVE - .056), (.86, NECK - SOUTH, .11))
road.pole(asphalt, (0, NORTH - .21), .384, PAVE + .001, 1.22, n=96)
road.pole(edge, (0, NORTH), PAVE, PAVE + .06, .135, n=48)
road.pole(moss, (0, NORTH), PAVE + .06, PAVE + .082, .108, n=48)
for x in [-TERMINAL, 0, TERMINAL]:
    r = .655 if x else .695
    road.pole(asphalt, (x, SOUTH), .38, PAVE + .001, r, n=80)
    if x:
        ring('Terminal • inset', stripe, x, SOUTH, PAVE + .003, .55, .012)
road.finish('T junction and three lay-bys', .009)
mark = Parts()
for s in [-1, 1]:
    for side in [-1, 1]:
        mark.box(edge, (s * 3.93, SOUTH + side * .414, PAVE - .018), (6.06, .057, .082))
        mark.box(stripe, (s * 3.71, SOUTH + side * .348, PAVE + .001), (6.22, .018, .003))
    mark.box(edge, (s * .414, .42, PAVE - .018), (.057, 2.81, .082))
    mark.box(stripe, (s * .35, .4, PAVE + .001), (.018, 2.9, .003))
    for i in range(19):
        mark.box(stripe, (s * (.84 + i * .318), SOUTH, PAVE + .001), (.15, .026, .003))
for i in range(9):
    mark.box(stripe, (0, -.73 + i * .318, PAVE + .001), (.026, .15, .003))
mark.finish('Porcelain • lane markers')
line('North • lay-by', stripe, [(1.14 * sin(t), NORTH - .21 + 1.14 * cos(t), PAVE + .004)
                                for t in [2.81 * (i / 60 - 1) for i in range(121)]], .01)


def bridge(name, left, right, style):
    center = (left + right) / 2
    length = right - left
    support = Parts()
    support.box(navy, (center, 0, .325), (length, .92, .13))
    for s in [-1, 1]:
        y = s * .451
        support.box(mint, (center, y, .391), (length, .04, .062))
        support.box(brass, (center, y, .288), (length, .038, .03))
        support.box(gun, (center, y, .55), (length, .026, .032))
        support.box(ivory, (center, y, .614), (length, .034, .029))
        count = round(length * 6)
        for i in range(count + 1):
            x = left + i * length / count
            support.box(navy, (x, y, .52), (.026, .035, .18))
            if i % 3 == 0:
                support.box(bulb, (x, y, .634), (.044, .044, .02))
        for p in [left + .24 * length, right - .24 * length]:
            support.pole(gun, (p, y * .76), -.1, .295, .132, .098, 12)
            support.pole(coast, (p, y * .76), .017, .109, .14, n=12)
            support.box(brass, (p, y * .76, .235), (.22, .22, .05))
            ring('Disturbed water', tidal, p, y * .76, .003, .23, .007, name)

    if style == 'cable':
        a, b = left + .24 * length, right - .24 * length
        for p in (a, b):
            support.box(lapis, (p, 0, 1.53), (.105, .97, .106))
            support.box(brass, (p, 0, 1.598), (.12, 1.02, .03))
            for s in [-1, 1]:
                y = s * .463
                support.box(lapis, (p, y, 1.048), (.135, .14, 1.37))
                support.box(mint, (p, y + s * .068, 1.125), (.06, .024, 1.14))
                support.box(navy, (p, y, .492), (.18, .18, .29))
                support.box(brass, (p, y, .648), (.161, .166, .04))
                support.box(brass, (p, y, 1.731), (.167, .177, .06))
                support.box(bulb, (p, y, 1.793), (.061, .061, .063))
        for s in [-1, 1]:
            y = s * .484
            for start, end, mode in [(left, a, -1), (a, b, 0), (b, right, 1)]:
                pts = []
                for i in range(49):
                    u = i / 48
                    x = start + (end - start) * u
                    z = (.889 + .823 * (u * 2 - 1) ** 2 if mode == 0
                         else .61 + 1.102 * (u if mode == -1 else 1 - u) ** 1.65)
                    pts.append((x, y, z))
                    if i % (8 if mode else 4) == 0 and 0 < i < 48:
                        support.rod(mint, (x, y, .616), (x, y, z), .01)
                line('Suspension cable', brass, pts, .023, parent=name)
    if style == 'truss':
        for s in [-1, 1]:
            y = s * .465
            for lo in [left, center]:
                pts = []
                for i in range(33):
                    u = i / 32
                    x = lo + length * u / 2
                    z = .516 + .555 * 4 * u * (1 - u)
                    pts.append((x, y, z))
                    if i % 4 == 0 and i not in (0, 32):
                        support.rod(copper, (x, y, .496), (x, y, z), .019)
                        support.rod(copper, (x + (.24 if i < 16 else -.24), y, .492),
                                    (x, y, z), .014)
                line('Copper bow', copper, pts, .049, parent=name)
            support.pole(gun, (center, y * .76), -.1, .36, .114, n=12)
    support.finish('Bridge • ' + style, .006, parent=name)


west = add('Western suspension bridge', loc=(0, SOUTH, 0))
bridge(west, -5.87, -1.86, 'cable')
east = add('Eastern bowstring bridge', loc=(0, SOUTH, 0))
bridge(east, 1.86, 5.87, 'truss')
north = add('Northern viaduct')
north.rotation_euler.z = pi / 2
bridge(north, -.54, 1.88, 'viaduct')

group = folder('03 • Boreal forest')
wood = Parts()
for x, y, h in [
    (-8.31, -1.40, .79), (-8.64, -1.84, .52), (-8.15, -2.11, .42),
    (-7.75, -2.57, .51), (-6.23, -2.32, .44),
    (-7.02, -.6, 1.06), (-6.67, -.69, .78), (-6.19, -.82, .51),
    (-1.85, -.97, .66), (-1.52, -.86, .93), (-1.12, -.57, .72),
    (-.86, -.861, .38), (-1.49, -2.21, .45), (-.98, -2.41, .64),
    (-.65, -2.32, .47), (-.26, -2.65, .28), (1.43, -.87, .79),
    (.95, -.53, .51), (1.8, -.85, .42), (1.4, -2.17, .32),
    (1.06, -2.43, .52), (.77, -2.32, .36), (.35, -2.63, .28),
    (6.12, -.92, .69), (6.68, -.87, .97), (6.95, -.48, .78),
    (8.41, -1.29, .79), (8.71, -1.68, .69), (8.26, -2.03, .55),
    (7.72, -2.62, .48), (6.63, -2.58, .35), (6.34, -2.32, .56),
    (-1.32, 3.66, .83), (-1.51, 3.17, .91), (-1.79, 2.82, .46),
    (-.85, 4.15, .62), (-.52, 4.25, .48), (.81, 4.09, .54),
    (1.49, 2.49, .64), (1.16, 2.33, .43), (-1.18, 2.18, .38),
]:
    wood.pole(oak, (x, y), TURF, TURF + h * .64, h * .045, n=8)
    rot = rng.random()
    for j in range(3):
        z1 = TURF + h * (.14 + j * .186)
        z2 = TURF + h * (.658 + j * .17)
        r = h * (.246 - .039 * j)
        wood.pole(pines[min(3, int(rot * 1.45) + j)], (x, y), z1, z2, r, .009, n=10)
    for j in range(3):
        r = rng.uniform(.056, .13)
        mat = rng.choice(pines + stone)
        wood.rock(mat, (x + rng.uniform(-.19, .19), y + rng.uniform(-.11, .11),
                        TURF + r * .35), (r, .81 * r, .78 * r))
wood.finish('Fir groves • cedar, jade and lichen', .003)


group = folder('04 • Termini')
def lodge(name, location, angle, tile, wall):
    home = add(name, loc=(*location, TURF))
    home.rotation_euler.z = radians(angle)
    c = Parts()
    c.box(stone[1], (0, 0, .05), (.92, .74, .1))
    c.box(wall, (0, 0, .35), (.84, .658, .53))
    c.lathe([[(x, y, z) for x, z in [(-.42, .605), (0, .978), (.42, .605)]]
             for y in (-.33, .33)], [wall])
    for s in [-1, 1]:
        c.box(ivory, (s * .395, -.333, .352), (.055, .034, .514))
        c.box(ivory, (s * .262, -.338, .383), (.188, .036, .221))
        c.box(pane, (s * .262, -.36, .383), (.152, .02, .185))
        c.box(oak, (s * .262, -.372, .383), (.013, .017, .19))
        c.box(oak, (s * .262, -.372, .397), (.155, .014, .013))
        c.box(ivory, (s * .262, -.376, .258), (.215, .079, .032))
        for u in [-.14, .14]:
            c.box(ivory, (s * .421, u, .346), (.045, .181, .245))
            c.box(pane, (s * .444, u, .346), (.027, .144, .199))
            c.box(oak, (s * .46, u, .348), (.02, .014, .209))
    c.box(oak, (0, -.348, .297), (.204, .049, .423))
    c.box(pane, (0, -.372, .401), (.114, .012, .121))
    c.box(brass, (.066, -.383, .245), (.034, .021, .035))
    c.box(edge, (0, -.391, .068), (.31, .163, .071))
    c.rod(ivory, (0, -.333, .727), (0, -.36, .727), .094, n=32)
    c.rod(pane, (0, -.36, .727), (0, -.373, .727), .069, n=32)
    c.box(oak, (.262, .155, .826), (.141, .132, .431))
    c.box(ochre, (.262, .155, 1.041), (.164, .155, .059))
    c.finish('Gables • ' + name, .005, parent=home)
    for s in [-1, 1]:
        roof = Parts()
        roof.box(tile, (0, 0, 0), (.696, .891, .081))
        for i in range(9):
            roof.box(tile, (0, (i - 4) * .096, .043), (.69, .023, .018))
        roof.box(ivory, (0, -.447, 0), (.701, .035, .058))
        r = roof.finish('Standing seam • ' + name, .008, home, (s * .247, 0, .798))
        r.rotation_euler.y = s * radians(42)
    glow = lamp('Hearth', (0, -.56, .391), 'FF8D34', 5.5, .29)
    glow.parent = home


lodge('West • gold siding', (-7.785, -.731), 24, cherry, ochre)
lodge('East • red siding', (7.755, -.696), -19, ochre, cherry)
lodge('North • depot', (1.47, 3.29), -65, cherry, ochre)
lanterns = Parts()
for x, y in [(-7.939, -1.876), (-6.01, -.99), (-1.90, -2.089), (.59, .086),
             (-.574, 1.864), (1.90, -.991), (6.05, -2.088), (7.99, -1.86)]:
    z = TURF
    lanterns.pole(navy, (x, y), z, z + .134, .058, .036, 8)
    lanterns.pole(brass, (x, y), z + .116, z + .16, .042, n=8)
    lanterns.pole(navy, (x, y), z + .151, z + .637, .024, .018)
    lanterns.pole(brass, (x, y), z + .614, z + .655, .055, n=8)
    lanterns.pole(bulb, (x, y), z + .652, z + .773, .044, .061, 8)
    lanterns.pole(navy, (x, y), z + .772, z + .839, .098, .013, 8)
    lamp('Coach lantern', (x, y, z + .705), 'FFAA45', 5.4, .17)
lanterns.finish('Coach lanterns', .004)

group = folder('05 • Courier')
car = add('Courier • ground track')
body = add('Sprung body', parent=car)
rouge = paint('Vermilion • lacquer', 'FF3016', .22, .16)
rubber = paint('Rubber', '0D141D', .61)
blue = paint('Curved glass', '113655', .155, .44)
seat = paint('Suitcase', 'DA6919', .37)
for m in [rouge, blue]:
    m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .48


def rounded(x, y, z, width, depth, radius):
    pts = []
    for i in range(4):
        u = x + (1 if i in (0, 3) else -1) * (width / 2 - radius)
        v = y + (1 if i < 2 else -1) * (depth / 2 - radius)
        for j in range(8):
            a = (i + j / 7) * pi / 2
            pts.append((u + radius * cos(a), v + radius * sin(a), z))
    return pts


shell = Parts()
layers = [
    (.098, .705, .364, .063), (.127, .792, .397, .073), (.201, .796, .406, .079),
    (.246, .775, .401, .083), (.274, .738, .391, .079), (.287, .676, .355, .069),
]
shell.lathe([rounded(0, 0, z, w, d, r) for z, w, d, r in layers], [rouge] * 5)
layers = [
    (.275, .51, .362, .061), (.296, .50, .357, .06), (.412, .391, .322, .055),
    (.438, .384, .336, .053), (.456, .335, .291, .068),
]
shell.lathe([rounded(-.044, 0, z, w, d, r) for z, w, d, r in layers],
            [silver, blue, ivory, ivory])
shell.finish('Fire red enamel and windscreen', .006, body, segments=3)
trim = Parts()
trim.box(rubber, (.395, 0, .167), (.015, .202, .076))
for i in range(3):
    trim.box(silver, (.404, 0, .145 + .021 * i), (.008, .196, .008))
for s in [-1, 1]:
    trim.box(silver, (s * .392, 0, .124), (.049, .353, .046))
    trim.box(navy, (s * .418, 0, .122), (.009, .121, .033))
    trim.rod(silver, (.369, s * .141, .219), (.402, s * .141, .219), .046, n=24)
    trim.rod(glass, (.401, s * .141, .219), (.41, s * .141, .219), .036, .032, 24)
    trim.rod(stop, (-.377, s * .13, .207), (-.404, s * .13, .207), .035, n=16)
    trim.box(silver, (-.065, s * .206, .239), (.068, .009, .014))
    trim.rod(ivory, (-.094, s * .18, .29), (-.094, s * .16, .418), .012)
    for j in [-1, 1]:
        trim.rod(ivory, (-.044 + j * .22, s * .173, .285),
                 (-.044 + j * .164, s * .159, .419), .014)
    trim.rod(silver, (.131, s * .172, .289), (.133, s * .237, .316), .009)
    trim.rod(rouge, (.122, s * .226, .321), (.154, s * .226, .321), .031, .021, 16)
    trim.box(gun, (-.057, s * .093, .458), (.276, .025, .033))
trim.finish('Chrome, mirrors and bezels', .003, body)
bag = Parts()
bag.box(ochre, (-.063, 0, .505), (.257, .219, .071))
bag.finish('Overnight case', .015, body, segments=4)
belt = Parts()
for s in [-1, 1]:
    belt.box(oak, (-.063 + s * .072, 0, .506), (.019, .223, .076))
    belt.box(brass, (-.063 + s * .072, -.034, .545), (.028, .031, .005))
belt.finish('Leather and buckles', .004, body)

wheels = []
for x in (-.245, .245):
    for s in [-1, 1]:
        wheel = Parts()
        for mat, start, end, r in [(rubber, -.041, .041, .102), (ivory, .039, .043, .072),
                                    (rouge, .042, .046, .055), (silver, .045, .053, .034)]:
            wheel.rod(mat, (0, s * start, 0), (0, s * end, 0), r, n=36)
        for j in range(6):
            a = j * tau / 6
            u, v = .047 * cos(a), .047 * sin(a)
            wheel.rod(gun, (u, s * .046, v), (u, s * .048, v), .005)
        ob = wheel.finish('Balloon tyre', .002, car, (x, s * .185, .104))
        wheels.append((x > 0, ob))
beam = lamp('Dipped lights', (.409, 0, .222), 'FFE6A1', 5.8, .12, (1.25, 0, -.09), kind='SPOT')
beam.data.spot_size = radians(69)
beam.data.spot_blend = .76
beam.parent = body


group = folder('06 • Passage')
# The inbound and outbound ribbons share an exact centreline on the viaduct.
R = .659
start = [(-TERMINAL, SOUTH)]
start.extend([(-R + R * cos(a), SOUTH + R + R * sin(a))
              for a in [(i / 64 - 1) * pi / 2 for i in range(65)]])
start.append((0, NECK))
# Tangent circular arcs bound the steering angle at the throat of the turn.
angle = 2 * atan2(BULB, NORTH - NECK)
radius = ((NORTH - NECK) ** 2 + BULB ** 2) / (4 * BULB)
half = [(radius * (1 - cos(a)), radius * sin(a))
        for a in [angle * i / 48 for i in range(49)]]
bulb_in = ([(x, NECK + y) for x, y in half]
           + [(BULB - x, NORTH - y) for x, y in reversed(half[:-1])])
bulb_arc = [(BULB * cos(i * pi / 100), NORTH + BULB * sin(i * pi / 100))
            for i in range(1, 100)]
turn = bulb_in + bulb_arc + [(-x, y) for x, y in reversed(bulb_in)]
end = [(-x, y) for x, y in reversed(start)]
path = [Vector(p) for p in start + turn[1:] + end[1:]]
dist = [0.]
for a, b in zip(path, path[1:]):
    dist.append(dist[-1] + (b - a).length)
total = dist[-1]
d1, d2 = dist[len(start) - 1], dist[len(start) + len(turn) - 2]
d3 = total - TERMINAL + R - R * pi / 2


def at(d):
    i = min(len(path) - 1, max(1, bisect.bisect(dist, d)))
    return path[i - 1].lerp(path[i], (d - dist[i - 1]) / (dist[i] - dist[i - 1]))


def interpolate(t, poses):
    for (t0, y0, v0), (t1, y1, v1) in zip(poses, poses[1:]):
        if t <= t1:
            u = max(0., (t - t0) / (t1 - t0))
            return (y0 + (y1 - y0) * u * u * (3 - 2 * u)
                    + (t1 - t0) * u * (u - 1) * ((u - 1) * v0 + u * v1))
    return poses[-1][1]


def smooth(t, a, b):
    return interpolate(t, [(a, 0, 0), (b, 1, 0)])


def ribbon(title, mat, coords, width, z):
    ob = line(title, mat, [(x, y, 0) for x, y in coords], width)
    ob.location.z = z
    ob.scale.z = .21
    ob.data.bevel_factor_mapping_end = 'SPLINE'
    return ob.data


out = ribbon('West to north', gold, start + turn[1:], .073, PAVE + .012)
back = ribbon('Over the same bridge', red, end[:2], .135, PAVE + .023)
last = ribbon('North junction to east', gold, end[1:], .073, PAVE + .012)
pin = Parts()
pin.pole(gold, (-TERMINAL, SOUTH), PAVE + .013, PAVE + .034, .117, n=48)
origin = pin.finish('Origin')
for f, size in [(1, .001), (20, .001), (26, 1)]:
    origin.scale = (1, 1, size)
    keys(origin, f, 'scale')
for i, y in enumerate([NECK, SOUTH + R]):
    cap = Parts()
    cap.pole(red, (0, 0), -.006, .008, .135, n=48)
    ob = cap.finish('Return • cap', loc=(0, y, PAVE + .025))
    for f, v in [(1, .001), (149 + i * 27, .001), (151 + i * 27, 1)]:
        ob.scale = (v, v, v)
        keys(ob, f, 'scale')
for x in (-TERMINAL, TERMINAL):
    ring('Terminal • brass inlay', brass, x, SOUTH, PAVE + .009, .609, .018)
    signal = ring('Terminal • beacon', gold, 0, 0, 0, .549, .029)
    signal.location = (x, SOUTH, PAVE + .021)
    for f, v in ([(1, 1)] if x < 0 else [(221, 0), (229, .003), (235, 1), (240, 1)]):
        signal.data.bevel_factor_end = v
        keys(signal.data, f, 'bevel_factor_end')

group = folder('07 • Cinematography')
camera = add('Crane', bpy.data.cameras.new('Miniature lens'))
scene.camera = camera
camera.data.clip_start = .05
camera.data.clip_end = 250
camera.data.dof.use_dof = True
camera.data.dof.aperture_blades = 7
camera.rotation_mode = 'QUATERNION'
lamp('Key • warm silk', (1, -6, 11), 'FFE2B9', 1450, 7.4, (0, 0, 0), True)
lamp('Rim • glacier', (-6, 6, 7), '92DAFF', 1570, 5, (-2, -1, .3), True)
lamp('East • coolbox', (10, 3, 6), 'A8DEFF', 760, 4, (7, -1, .5), True)
lamp('West • sunset', (-9, -3, 4), 'FFAF69', 249, 2.8, (-6, -1, .5), True)

last_angle = 0.
for f in range(1, 241):
    t = (f - 1) / 24
    d = interpolate(t, [(.44, 0, 0), (1.5, 1.08, 2.11), (2.5, 3.97, 3.77),
                        (3.5, TERMINAL - R + R * pi / 4, 3.03),
                        (4.88, d1, 2.62), (6.12, d2, 2.62), (7.5, d3 + R * pi / 4, 3.06),
                        (9, total - .999, 3.7), (9.53, total, 0)])
    tangent = at(d + .163) - at(d - .163)
    yaw = atan2(tangent.y, tangent.x)
    yaw += tau * round((last_angle - yaw) / tau)
    delta = (at(d + .29) - at(d)).normalized()
    before = (at(d) - at(d - .29)).normalized()
    steer = atan2(before.x * delta.y - before.y * delta.x, before.dot(delta))
    car.location = (*at(d), PAVE + .011)
    car.rotation_euler.z = yaw
    keys(car, f, 'location', 'rotation_euler')
    last_angle = yaw
    for front, wheel in wheels:
        wheel.rotation_euler.y = d / .102
        wheel.rotation_euler.z = atan2(.49 * steer, .29) if front else 0
        keys(wheel, f, 'rotation_euler')
    body.rotation_euler.x = -.074 * steer
    body.rotation_euler.y = .018 * (smooth(t, 9.1, 9.5) - smooth(t, 9.5, 9.81))
    body.location.z = .0026 * sin(11 * t) + .002 * sin(d * 7.5)
    keys(body, f, 'location', 'rotation_euler')

    trace = d - .135 + .135 * smooth(t, 9.2, 9.53)
    for curve, begin, finish in [(out, 0, d2), (back, d2, d3), (last, d3, total)]:
        curve.bevel_factor_end = min(1., max(0., (trace - begin) / (finish - begin)))
        keys(curve, f, 'bevel_factor_end')

    widen = smooth(t, 1.2, 3.35)
    width = interpolate(t, [(0, 1.95, .34), (.97, 2.66, 1.61), (1.64, 5.03, 7.05),
                            (2.45, 15.89, 12.68), (3.27, 21.81, .38),
                            (6.08, 21.33, -.15), (10, 21.58, .03)])
    az = radians(interpolate(t, [(0, 39, -9), (1.52, 16, -19), (3.36, -3.95, -1.09),
                                  (4.12, -4.28, 0), (9.99, 3.82, .49)]))
    alt = radians(interpolate(t, [(0, 15, 2), (.99, 20.5, 9.1), (2.07, 51, 22),
                                   (3.39, 56.4, 1.1), (6.33, 61, 0), (10, 54.7, -.9)]))
    camera.data.lens = 46 + 22 * widen
    distance = width * camera.data.lens / camera.data.sensor_width
    focus = Vector(((car.location.x + .128) * (1 - widen),
                    SOUTH + 1.89 * widen + .085 * smooth(t, 3, 5.8) - .12 * smooth(t, 6, 9.5),
                    .761 - .17 * widen))
    sight = Vector((cos(alt) * sin(az), -cos(alt) * cos(az), sin(alt)))
    camera.location = focus + distance * sight
    camera.rotation_quaternion = (-sight).to_track_quat('-Z', 'Y')
    camera.data.dof.aperture_fstop = .39 + 3.1 * smooth(t, 1.03, 2.65)
    camera.data.dof.focus_distance = distance - .078 * (1 - widen)
    keys(camera, f, 'location', 'rotation_quaternion')
    keys(camera.data, f, 'lens')
    keys(camera.data.dof, f, 'aperture_fstop', 'focus_distance')

for frame, name in [(1, 'West'), (13, 'Depart'), (49, 'Crane up'), (73, 'All three ends'),
                    (85, 'Junction'), (118, 'Turn'), (148, 'Retrace'), (181, 'Head east'),
                    (230, 'Arrive')]:
    scene.timeline_markers.new(name, frame=frame)

comp = bpy.data.node_groups.new('Optics', 'CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-330, 0)
glare = comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value = 'Fog Glow'
glare.inputs['Size'].default_value = .48
glare.inputs['Threshold'].default_value = .85
glare.inputs['Strength'].default_value = .64
output = comp.nodes.new('NodeGroupOutput')
output.location = (330, 0)
comp.links.new(layers.outputs['Image'], glare.inputs['Image'])
comp.links.new(glare.outputs['Image'], output.inputs[0])
scene.frame_set(196)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == 'FILE_BROWSER' and space.params:
                space.params.directory = b' ' * 256
                space.params.directory = b'//'
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
if args.preview:
    scene.render.resolution_percentage = args.scale
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        scene.render.filepath = str(work / f'preview_{frame:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(work / 'shot.blend'), compress=True)
