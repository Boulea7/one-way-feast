"""Small-scale joinery, lathe work and animation utilities for the supper table."""
from math import cos, sin, pi, radians, tau, hypot
from itertools import pairwise
import bpy
from mathutils import Vector
import numpy as np

ORIGIN = (0., 0., 0.)
X, Y, Z = (pi/2, 0, 0), (0, pi/2, 0), (0, 0, pi/2)
V = Vector


def group(label):
    global layer
    layer = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(layer)
    return layer


def obj(name, data=None, pos=ORIGIN, parent=None, rot=ORIGIN):
    o = bpy.data.objects.new(name, data)
    layer.objects.link(o)
    o.parent = parent
    o.location, o.rotation_euler = pos, rot
    if data is None:
        o.empty_display_size = .08
    return o


def key(o, f, *props):
    for p in props:
        o.keyframe_insert(data_path=p, frame=f)


def keyset(o, field, keys):
    for f, value in keys:
        setattr(o, field, value)
        key(o, f, field)


def smooth(x):
    u = max(0., min(1., x))
    return u*u*(3-2*u)


def ramp(f, a, b):
    return smooth((f-a)/(b-a))


def mix(a, b, u):
    return a+(b-a)*u


def spline(f, points):
    """Nonuniform monotone Hermite splines with rest at every reversal."""
    if f <= points[0][0]:
        return points[0][1:]
    if f >= points[-1][0]:
        return points[-1][1:]
    i = next(k for k, p in enumerate(points) if p[0] > f)-1
    a, b = points[i][0], points[i+1][0]
    h = b-a
    t = (f-a)/h
    m = 1-t

    def slope(j, k):
        a, b = points[j], points[j+1]
        return (b[k]-a[k])/(b[0]-a[0])

    def vel(j, k):
        if j == 0 or j == len(points)-1:
            return 0.
        u, v = slope(j-1, k), slope(j, k)
        return 2*u*v/(u+v) if u*v > 0. else 0.

    return tuple(mix(points[i][k], points[i+1][k], smooth(t))+
                 h*m*t*(m*vel(i, k)-t*vel(i+1, k)) for k in range(1, len(points[i])))


def color(c):
    if not isinstance(c, str):
        return c
    return tuple(x/3294.6 if x <= 10 else ((x/255+.055)/1.055)**2.4
                 for x in bytes.fromhex(c))+(1.,)


class Shader:
    def __init__(self, m):
        self.nodes = m.node_tree.nodes
        self.link = m.node_tree.links.new
        self.bsdf = self.nodes.get('Principled BSDF')
        self.out = self.nodes['Material Output']

    def make(self, name, x, y=0):
        n = self.nodes.new('ShaderNode'+name)
        n.location = x, y
        return n

    def plug(self, dst, src):
        if hasattr(src, 'is_output'):
            self.link(src, dst)
        else:
            dst.default_value = color(src)

    def coord(self, name='Object', x=-1710, y=0):
        return self.make('TexCoord', x, y).outputs[name]

    def component(self, vec, axis, x=-1320, y=0):
        n = self.make('SeparateXYZ', x, y)
        self.plug(n.inputs[0], vec)
        return n.outputs[axis]

    def noise(self, vec, scale, detail=3., rough=.56, x=-980, y=0):
        n = self.make('TexNoise', x, y)
        self.plug(n.inputs[0], vec)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        return n.outputs[0]

    def math(self, op, a, b=None, x=-860, y=0):
        n = self.make('Math', x, y)
        n.operation = op
        self.plug(n.inputs[0], a)
        if b is not None:
            self.plug(n.inputs[1], b)
        return n.outputs[0]

    def vector(self, op, a, b, x=-1220, y=0):
        n = self.make('VectorMath', x, y)
        n.operation = op
        self.plug(n.inputs[0], a)
        self.plug(n.inputs[1], b)
        return n.outputs[1 if op in ('DISTANCE', 'DOT_PRODUCT') else 0]

    def tint(self, a, b, factor, op='MIX', x=-720, y=0):
        n = self.make('MixRGB', x, y)
        n.blend_type = op
        for port, v in zip(n.inputs, (factor, a, b)):
            self.plug(port, v)
        return n.outputs[0]

    def map(self, src, stops, x=-490, y=50):
        n = self.make('ValToRGB', x, y)
        self.plug(n.inputs[0], src)
        cols = n.color_ramp.elements
        cols.remove(cols[1])
        for i, (position, shade) in enumerate(stops):
            c = cols.new(position) if i else cols[0]
            c.position, c.color = position, color(shade)
        return n.outputs[0]

    def bump(self, src, dist, amount, x=-310, y=-315):
        b = self.make('Bump', x, y)
        b.inputs['Strength'].default_value = amount
        b.inputs['Distance'].default_value = dist
        self.plug(b.inputs['Height'], src)
        self.plug(self.bsdf.inputs['Normal'], b.outputs[0])

    def luminous(self, src, amount=1, x=-120, y=0):
        e = self.make('Emission', x, y)
        self.plug(e.inputs[0], src)
        self.plug(e.inputs[1], amount)
        self.plug(self.out.inputs[0], e.outputs[0])
        self.nodes.remove(self.bsdf)
        return e


def paint(name, c, rough=.36, metal=0, glaze=0, grain=0, light=0, alt=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = color(c)
    g = Shader(m)
    pin = g.bsdf.inputs
    pin['Base Color'].default_value = color(c)
    pin['Metallic'].default_value = metal
    pin['Roughness'].default_value = rough
    pin['Coat Weight'].default_value = glaze
    pin['Coat Roughness'].default_value = rough*.58
    pin['Emission Color'].default_value = color(c)
    pin['Emission Strength'].default_value = light
    if grain or alt:
        vec = g.coord()
        if grain:
            n = g.noise(vec, grain, 2.6, x=-1120, y=-250)
            g.bump(n, .12/grain, .26)
        if alt:
            n = g.noise(vec, alt[1], x=-1080, y=270)
            g.plug(pin['Base Color'], g.map(n, [(.24, c), (.70, alt[0])], y=330))
    return m


def glow(name, c, power):
    m = paint(name, c)
    e = Shader(m).luminous(c, power if isinstance(power, (int, float)) else 0.)
    if isinstance(power, list):
        keyset(e.inputs['Strength'], 'default_value', power)
    return m


def mesh(name, verts, faces, mat, pos=ORIGIN, parent=None, rot=ORIGIN, smooth=False):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    if isinstance(mat, (list, tuple)):
        for m in mat:
            d.materials.append(m)
    else:
        d.materials.append(mat)
    if smooth:
        d.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=np.bool_))
    return obj(name, d, pos, parent, rot)


def bevel(o, width, steps=3):
    if width:
        beveler = o.modifiers.new('Edge radius', 'BEVEL')
        beveler.width, beveler.segments = width, steps
        beveler.harden_normals = True
        o.modifiers.new('Face weighting', 'WEIGHTED_NORMAL')
    return o


def outline(w, d, r, count=10):
    x, y = w/2-r, d/2-r
    return [(a+r*cos(t), b+r*sin(t)) for i,(a,b) in enumerate(
        [(x, y), (-x, y), (-x, -y), (x, -y)]) for j in range(count+1)
        for t in ((i+j/count)*pi/2,)] if r else [(x,y),(-x,y),(-x,-y),(x,-y)]


def prism(name, xy, h, mat, pos=ORIGIN, parent=None, b=0, rot=ORIGIN):
    n = len(xy)
    cross = sum(x*y2-x2*y for (x,y),(x2,y2) in pairwise(xy+[xy[0]]))
    if cross < 0:
        xy = xy[::-1]
    verts = [(x,y,z) for z in (-h/2,h/2) for x,y in xy]
    faces = [(i, j, n+j, n+i) for i in range(n) for j in ((i+1)%n,)]
    faces += [tuple(reversed(range(n))), tuple(range(n,n*2))]
    return bevel(mesh(name, verts, faces, mat, pos, parent, rot), b)


def box(name, pos, dims, mat, parent=None, b=0, r=0, rot=ORIGIN):
    w,d,h = dims
    return prism(name, outline(w, d, r), h, mat, pos, parent, b, rot)


def lathe(name, cross, mat, pos=ORIGIN, parent=None, n=96, loop=False, rot=ORIGIN):
    vertices = [(r*cos(tau*i/n), r*sin(tau*i/n), z) for r,z in cross for i in range(n)]
    count = len(vertices)
    faces = [(i,j,(j+n)%count,(i+n)%count) for i in range(count if loop else count-n)
             for j in (i+1 if (i+1)%n else i+1-n,)]
    if not loop:
        faces.extend([tuple(reversed(range(n))), tuple(range(count-n, count))])
    o = mesh(name, vertices, faces, mat, pos, parent, rot, True)
    if not loop:
        o.data.polygons[-1].use_smooth = o.data.polygons[-2].use_smooth = False
    return o


def disc(name, pos, radius, h, mat, parent=None, b=.006, n=96, rot=ORIGIN):
    d = min(b, h*.49, radius*.45)
    z = h/2
    return lathe(name, [(radius-d,-z), (radius-.3*d,-z+.3*d), (radius,-z+d),
                        (radius,z-d), (radius-.3*d,z-.3*d), (radius-d,z)],
                 mat, pos, parent, n, rot=rot)


def band(name, pos, radius, width, h, mat, parent=None, b=.005, n=132, rot=ORIGIN):
    cross = [(radius+x, z) for x,z in outline(width, h, min(width*.47,h*.47,b), 3)]
    return lathe(name, cross, mat, pos, parent, n, True, rot)


def wire(name, pos, radius, gauge, mat, parent=None, n=128, rot=ORIGIN):
    return lathe(name, [(radius+gauge*cos(j*pi/6), gauge*sin(j*pi/6)) for j in range(12)],
                 mat, pos, parent, n, True, rot)


def ball(name, pos, r, mat, parent=None, n=24, scale=None, rot=ORIGIN):
    o = lathe(name, [(r*cos(j*pi/16), r*sin(j*pi/16)) for j in range(-8,9)],
              mat, pos, parent, n, rot=rot)
    if scale:
        o.scale = scale
    return o


def tube(name, lines, radius, mat, parent=None, closed=False, detail=2, pos=ORIGIN, rot=ORIGIN):
    d = bpy.data.curves.new(name, 'CURVE')
    d.dimensions = '3D'
    d.bevel_depth, d.bevel_resolution = radius, detail
    d.use_fill_caps = True
    if isinstance(lines[0][0], (int, float)):
        lines = [lines]
    for line in lines:
        sp = d.splines.new('POLY')
        sp.points.add(len(line)-1)
        sp.points.foreach_set('co', np.asarray([(*p,1.) for p in line], np.float32).ravel())
        sp.use_cyclic_u = closed
    d.materials.append(mat)
    return obj(name, d, pos, parent, rot)


def linebox(name, pos, w, d, radius, thickness, mat, parent=None):
    return tube(name, [(x,y,0.) for x,y in outline(w,d,radius)], thickness, mat, parent, True,
                pos=pos)


def engraving(name, body, pos, size, mat, parent=None, depth=.002, tracking=1.1, rot=ORIGIN):
    font = bpy.data.curves.new(name, 'FONT')
    font.align_x, font.align_y = 'CENTER','CENTER'
    font.body = body
    font.space_character = tracking
    font.size, font.extrude = size, depth*.6
    font.bevel_depth, font.bevel_resolution = depth*.4, 2
    font.resolution_u = 8
    font.materials.append(mat)
    return obj(name, font, pos, parent, rot)


def aim(o, target):
    o.rotation_euler = (V(target)-o.location).to_track_quat('-Z','Y').to_euler()


def lamp(name, pos, dims, c, power, target=None, shadow=True, parent=None):
    kind = 'POINT' if target is None else 'AREA'
    d = bpy.data.lights.new(name, kind)
    d.color, d.use_shadow = color(c)[:3], shadow
    if isinstance(power, list):
        keyset(d, 'energy', power)
    else:
        d.energy = power
    if kind == 'AREA':
        d.shape = 'RECTANGLE'
        d.size, d.size_y = dims
    else:
        d.shadow_soft_size = dims
    o = obj(name, d, pos, parent)
    if target is not None:
        aim(o, target)
    return o
