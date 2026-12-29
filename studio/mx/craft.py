"""Small-scale set workshop. Work in metres. Front of a facade is −Y."""
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

S = bpy.context.scene
COL = None
FACES = {}


def chapter(name):
    global COL
    COL = bpy.data.collections.new(name)
    S.collection.children.link(COL)
    return COL


def object_at(name, data=None, pos=(0,0,0), parent=None):
    b = bpy.data.objects.new(name, data)
    COL.objects.link(b)
    b.parent = parent
    b.location = pos
    return b


def group(name, pos=(0,0,0), rot=0., parent=None):
    o = object_at(name, None, pos, parent)
    o.rotation_euler.z = rot
    o.empty_display_size = .25
    return o


def color(code):
    def srgb(v):
        return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return tuple(srgb(t/255.) for t in bytes.fromhex(code)) + (1,)


def mat(name, code, rough=.58, metal=0., coat=0., glow=0., grain=None):
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    b = tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = m.diffuse_color = color(code)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if glow:
        b.inputs['Emission Color'].default_value = color(code)
        b.inputs['Emission Strength'].default_value = glow
    if grain:
        f, height, power = grain
        space = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        bump = tree.nodes.new('ShaderNodeBump')
        for j, node in enumerate([space, noise, bump]):
            node.location = (-870+235*j, -120)
        noise.inputs['Scale'].default_value = f
        noise.inputs['Detail'].default_value = 2.
        bump.inputs['Distance'].default_value = height
        bump.inputs['Strength'].default_value = power
        tree.links.new(space.outputs['Object'], noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def swatch(name, codes, **params):
    return tuple(mat(name+f' {i+1}', c, **params) for i,c in enumerate(codes.split()))


def rect(x, y, a, b, yaw=0.):
    c, s = cos(yaw), sin(yaw)
    return [(x+c*u-s*v, y+s*u+c*v) for u,v in
            ((-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2))]


def ring(x, y, r, n=48):
    return [(x+r*cos(tau*i/n),y+r*sin(tau*i/n)) for i in range(n)]


def bevel(o, width, num=2):
    if width:
        m = o.modifiers.new('Polished arris','BEVEL')
        m.segments, m.width, m.angle_limit = num, width, .49
        m.harden_normals, m.use_clamp_overlap = True, False
        m.limit_method = 'ANGLE'
        o.modifiers.new('Flat faces', 'WEIGHTED_NORMAL')
    return o


class Parts:
    """Batch the little pieces by finish, with shared material slots."""
    def __init__(self):
        self.verts, self.faces, self.index, self.materials = [], [], [], {}

    def polygon(self, idx, paint):
        self.faces.append(idx)
        self.index.append(self.materials.setdefault(paint,len(self.materials)))

    def face(self, points, m):
        a = len(self.verts)
        self.verts.extend(points)
        self.polygon(list(range(a,len(self.verts))),m)

    def shell(self, base, top, m, lid=None, bottom=True):
        n = len(base)
        k = len(self.verts)
        self.verts.extend(base)
        self.verts.extend(top)
        if bottom:
            self.polygon(list(range(k+n-1,k-1,-1)),m)
        self.polygon(list(range(k+n,k+2*n)),lid or m)
        for i in range(n):
            a, b = k+i, k+(i+1)%n
            self.polygon([a,b,b+n,a+n],m)

    def slab(self, outline, z, h, m, lid=None):
        self.shell([(x,y,z) for x,y in outline], [(x,y,z+h) for x,y in outline],m,lid)

    def box(self, x,y,z,w,d,h,m,yaw=0.,lid=None):
        self.slab(rect(x,y,w,d,yaw),z,h,m,lid)

    def drum(self,x,y,z,r,h,m,n=36,top=None):
        self.shell([(a,b,z) for a,b in ring(x,y,r,n)],
                   [(a,b,z+h) for a,b in ring(x,y,r if top is None else top,n)],m)

    def rod(self, start, end, width, m, n=10, tip=None):
        a,b = Vector(start),Vector(end)
        t = (b-a).normalized()
        u = t.orthogonal().normalized()
        v = t.cross(u)
        circle = [u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
        self.shell([a+w*width for w in circle], [b+w*(width if tip is None else tip) for w in circle], m)

    def oval(self, x,y,z,w,d,h,m,n=12,layers=8):
        k = len(self.verts)
        self.verts.extend([(x,y,z-h),(x,y,z+h)])
        for j in range(1,layers):
            t = pi*(j/layers-.5)
            for i in range(n):
                a = tau*i/n
                self.verts.append((x+w*cos(a)*cos(t),y+d*sin(a)*cos(t),z+h*sin(t)))
        for i in range(n):
            a,b = k+i+2, k+(i+1)%n+2
            self.polygon([k,b,a],m)
            for _ in range(layers-2):
                self.polygon([a,b,b+n,a+n],m)
                a,b=a+n,b+n
            self.polygon([a,b,k+1],m)

    def make(self, name, edge=0, parent=None, smooth=False, seg=2):
        if not self.verts:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        for m in self.materials:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.index)
        if smooth:
            me.polygons.foreach_set('use_smooth', [True]*len(self.index))
        me.update()
        return bevel(object_at(name,me,parent=parent),edge,seg)


def unit(name,x,y,z,w,d,h,m,edge=0,parent=None):
    p = Parts()
    p.box(0,0,0,w,d,h,m)
    o = p.make(name,edge,parent,seg=3)
    o.location = x,y,z
    return o


def disc(name,x,y,z,r,h,m,edge=0,parent=None,n=64):
    p=Parts()
    p.drum(0,0,0,r,h,m,n)
    o = p.make(name,edge,parent,seg=3)
    o.location = x,y,z
    return o


def lines(name, rows, m, r, parent=None, closed=False):
    curve = bpy.data.curves.new(name,'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = r
    curve.bevel_resolution = 2
    curve.use_fill_caps = True
    curve.materials.append(m)
    for row in rows:
        s = curve.splines.new('POLY')
        s.points.add(len(row)-1)
        s.use_cyclic_u = closed
        for t,p in zip(s.points, row):
            t.co = (*p[:3],1.)
            if len(p)==4:
                t.radius=p[3]
    return object_at(name,curve,parent=parent)


def font_files(folder):
    for code in ('sign','display','ticket'):
        FACES[code] = bpy.data.fonts.load(str(Path(folder)/(code+'.ttf')))


def typeface(content, pos, size, m, parent=None, face='display', relief=.008,
             rotation=(pi/2,0,0), align='CENTER', name=None):
    d = bpy.data.curves.new(name or content,'FONT')
    d.body = content
    d.font = FACES[face]
    d.size = size
    d.align_x, d.align_y = align, 'CENTER'
    d.resolution_u = 7
    d.extrude, d.bevel_depth, d.bevel_resolution = relief, relief*.18, 2
    d.materials.append(m)
    obj = object_at(name or content, d, pos, parent)
    obj.rotation_euler = rotation
    return obj


def seal_lettering():
    """Freeze all outline geometry so the .blend doesn't depend on installed fonts."""
    bpy.ops.object.select_all(action='DESELECT')
    for t in list(bpy.data.objects):
        if t.type == 'FONT':
            t.select_set(True)
            bpy.context.view_layer.objects.active = t
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.select_all(action='DESELECT')
    for f in list(FACES.values()):
        bpy.data.fonts.remove(f,do_unlink=True)
    FACES.clear()


def key(obj, path, pairs):
    for frame, value in pairs:
        setattr(obj,path,value)
        obj.keyframe_insert(data_path=path,frame=frame)


def smooth(x):
    x = min(1,max(0,x))
    return x*x*(3-2*x)


def lerp(a,b,t):
    return (1-t)*a+t
