"""Small mesh tools for the engraved brasswork. Blender only."""
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin, tau

import bpy
from mathutils import Vector


def section(name):
    global group
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    return group


def add(name, loc=(0, 0, 0), parent=None, data=None):
    ob = bpy.data.objects.new(name, data)
    group.objects.link(ob)
    ob.location = loc
    ob.parent = parent
    if data is None:
        ob.empty_display_size = .12
    return ob


def key(ob, frame, *paths):
    for path in paths:
        ob.keyframe_insert(data_path=path, frame=frame)


def mix(a, b, t):
    return a + (b-a) * t


def smooth(t, a=0, b=1):
    f = max(0, min(1, (t-a)/(b-a)))
    return f*f*(3-2*f)


def curve(f, controls):
    """Hermite interpolation with explicit entry and exit velocities in units per frame."""
    for (a, x, u), (b, y, v) in zip(controls, controls[1:]):
        if f <= b:
            t = max(0, (f-a)/(b-a))
            return mix(x, y, t*t*(3-2*t)) + (b-a)*t*(t-1)*((t-1)*u+t*v)
    return controls[-1][1]


def rgb(hexcode):
    def linear(c):
        a = c/255
        return a / 12.92 if a < .04045 else ((a+.055)/1.055)**2.4
    return tuple(linear(c) for c in bytes.fromhex(hexcode))


def finish(name, colour, rough=.38, metal=0., coat=0., emit=0., grain=0., brush=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb(colour), 1)
    tree = m.node_tree
    p = tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value = m.diffuse_color
    p['Metallic'].default_value = metal
    p['Roughness'].default_value = rough
    p['Coat Weight'].default_value = coat
    if emit:
        p['Emission Color'].default_value = m.diffuse_color
        p['Emission Strength'].default_value = emit
    if grain:
        tex = tree.nodes.new('ShaderNodeTexCoord')
        tex.location = (-1140, -540)
        n = tree.nodes.new('ShaderNodeTexNoise')
        n.location = (-670, -540)
        n.inputs['Scale'].default_value = grain
        n.inputs['Detail'].default_value = 2.
        if brush:
            scale = tree.nodes.new('ShaderNodeVectorMath')
            scale.location = (-910, -540)
            scale.operation = 'MULTIPLY'
            scale.inputs[1].default_value = brush
            tree.links.new(tex.outputs['Object'], scale.inputs[0])
            tree.links.new(scale.outputs[0], n.inputs[0])
        else:
            tree.links.new(tex.outputs['Object'], n.inputs[0])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-270, -540)
        bump.inputs['Strength'].default_value = .25
        bump.inputs['Distance'].default_value = .17/grain
        tree.links.new(n.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], p['Normal'])
    return m


def lamp(name, loc, target, col, watts, size, shadow=False, parent=None):
    data = bpy.data.lights.new(name, 'AREA' if target else 'POINT')
    data.energy = watts
    data.color = rgb(col)
    data.use_shadow = shadow
    light = add(name, loc, parent, data)
    if target:
        if isinstance(size, tuple):
            data.shape = 'RECTANGLE'
            data.size, data.size_y = size
        else:
            data.shape = 'DISK'
            data.size = size
        light.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    else:
        data.shadow_soft_size = size
    return light


@lru_cache(maxsize=128)
def circle(n, start=0., end=tau):
    if start == 0. and end == tau:
        return [(cos(i*tau/n), sin(i*tau/n)) for i in range(n)]
    return [(cos(mix(start,end,i/n)), sin(mix(start,end,i/n))) for i in range(n+1)]


def plane(c, axis):
    x, y, z = c
    if axis == 'F':  # Dial face. Positive height is toward the front camera.
        return lambda a,b,h: (x+a, y-h, z+b)
    if axis == 'X':
        return lambda a,b,h: (x+h, y+a, z+b)
    return lambda a,b,h: (x+a, y+b, z+h)


class Stock:
    """Batch related components in one mesh, retaining material separation."""
    def __init__(self):
        self.v, self.faces, self.smooth, self.mats, self.slots = [], [], [], [], []

    def face(self, indices, m, smooth=False):
        if m not in self.mats:
            self.mats.append(m)
        self.faces.append(tuple(indices))
        self.slots.append(self.mats.index(m))
        self.smooth.append(smooth)

    def revolve(self, m, c, profile, axis='Z', n=48, start=0., end=tau, caps=True,
                closed=False, smooth=True):
        p = plane(c, axis)
        ring = circle(n, start, end)
        size = len(ring)
        offset = len(self.v)
        for r,h in profile:
            self.v.extend(p(r*a,r*b,h) for a,b in ring)
        count = len(profile)
        for i in range(count if closed else count-1):
            a, b = offset+size*i, offset+size*((i+1)%count)
            r, z = profile[i]
            r2, z2 = profile[(i+1)%count]
            for u in range(n):
                v=(u+1)%size
                self.face((a+u,a+v,b+v,b+u),m,smooth and z != z2)
        if size > n:
            self.face((offset+size*j for j in range(count)),m)
            self.face((offset+n+size*j for j in reversed(range(count))),m)
        if caps and not closed:
            self.face(reversed(range(offset,offset+size)),m)
            stop = offset+size*count
            self.face(range(stop-size,stop),m)

    def drum(self, m, c, r, h, axis='Z', b=0., n=48):
        d = h/2
        profile = [(r,-d),(r,d)] if not b else [
            (r-b,-d),(r-b*.27,-d+b*.27),(r,-d+b),(r,d-b),(r-b*.27,d-b*.27),(r-b,d)]
        self.revolve(m,c,profile,axis,n)

    def annulus(self, m, c, inner, outer, h, axis='Z', b=0., n=96, start=0., end=tau):
        z = h / 2
        q,r = inner,outer
        profile = [(q,-z),(r,-z),(r,z),(q,z)] if not b else [
            (q,-z+b),(q+b,-z),(r-b,-z),(r,-z+b),(r,z-b),(r-b,z),(q+b,z),(q,z-b)]
        self.revolve(m,c,profile,axis,n,start,end,caps=False,closed=True)

    def sphere(self, m, c, r, n=24, axis='Z', flatten=1.):
        profile = [(r*cos(a), r*flatten*sin(a))
                   for a in (pi*(i/q-.5) for q in [max(5,n//2)] for i in range(q+1))]
        self.revolve(m,c,profile,axis,n,caps=False)

    def prism(self, m, c, loop, h, axis='Z'):
        base, n = len(self.v),len(loop)
        p = plane(c,axis)
        for level in (-h/2,h/2):
            self.v.extend(p(a,b,level) for a,b in loop)
        self.face(reversed(range(base,base+n)),m)
        self.face(range(base+n,base+2*n),m)
        for i in range(base,base+n):
            j = base if i==base+n-1 else i+1
            self.face((i,j,j+n,i+n),m)

    def box(self, m, c, dimensions, angle=0., axis='Z', rounded=0., n=6):
        """On a dial face dimensions are width, visible height and axial thickness."""
        w,d,h = dimensions
        loop = []
        a,b=cos(angle),sin(angle)
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            x,y = (w/2-rounded)*sx,(d/2-rounded)*sy
            for j in range(n+1 if rounded else 1):
                t = pi/2*(i+j/n)
                u,v = x+rounded*cos(t),y+rounded*sin(t)
                loop.append((u*a-v*b,u*b+v*a))
        self.prism(m,c,loop,h,axis)

    def spoke(self, m, center, angle, r0, r1, width, h, axis='F', end_width=None):
        p = plane(center,axis)
        x,y = cos(angle),sin(angle)
        target = p(x*(r0+r1)/2,y*(r0+r1)/2,0)
        if end_width is None:
            self.box(m,target,(r1-r0,width,h),angle,axis)
            return
        def at(d,w):
            return (x*d-y*w,y*d+x*w)
        loop = [at(r0,-width/2),at(r1,-end_width/2),at(r1,end_width/2),at(r0,width/2)]
        self.prism(m,center,loop,h,axis)

    def rod(self, m, u, v, r, n=12, r2=None):
        a,b = Vector(u), Vector(v)
        d = (b-a).normalized()
        i = Vector((0,0,1) if abs(d.z)<.93 else (0,1,0)).cross(d).normalized()
        j = d.cross(i)
        offset = len(self.v)
        ring = [i*p+j*q for p,q in circle(n)]
        self.v.extend(a + x*r for x in ring)
        self.v.extend(b + x*(r if r2 is None else r2) for x in ring)
        self.face(reversed(range(offset,offset+n)),m)
        self.face(range(offset+n,offset+2*n),m)
        for u in range(n):
            v = (u+1)%n
            self.face((offset+u,offset+v,offset+v+n,offset+u+n),m,True)

    def line(self, m, a, b, h, w, y):
        x,z = a
        u,v = b
        self.box(m,((x+u)/2,y,(z+v)/2),(hypot(u-x,v-z),w,h),atan2(v-z,u-x),'F')

    def star(self, m, loc, r, h, points=8, inner=.3, skew=1., angle=0., axis='F'):
        loop = []
        for i in range(points*2):
            t = angle+i*pi/points
            radius = r*(inner if i%2 else (.62 if i%4 else 1))
            loop.append((radius*cos(t),radius*sin(t)*skew))
        self.prism(m,loc,loop,h,axis)

    def make(self, name, loc=(0,0,0), parent=None, bevel=0., segments=2):
        d = bpy.data.meshes.new(name)
        d.from_pydata(self.v,[],self.faces)
        for m in self.mats:
            d.materials.append(m)
        d.polygons.foreach_set('material_index',self.slots)
        d.polygons.foreach_set('use_smooth',self.smooth)
        d.update()
        ob = add(name,loc,parent,d)
        if bevel:
            b = ob.modifiers.new('Burnish','BEVEL')
            b.width = bevel
            b.segments = segments
            b.angle_limit = .59
            b.use_clamp_overlap = False
            b.harden_normals = True
            ob.modifiers.new('Workshop normals','WEIGHTED_NORMAL')
        return ob


def arc(name, coords, m, radius, parent=None, close=False, bevel=2):
    geometry = bpy.data.curves.new(name,'CURVE')
    geometry.dimensions = '3D'
    geometry.bevel_depth = radius
    geometry.bevel_resolution = bevel
    geometry.use_fill_caps = True
    if isinstance(coords[0][0],(float,int)):
        coords = [coords]
    for path in coords:
        s = geometry.splines.new('POLY')
        s.points.add(len(path)-1)
        s.points.foreach_set('co',[x for point in path for x in (*point,1.)])
        s.use_cyclic_u = close
    geometry.materials.append(m)
    return add(name,parent=parent,data=geometry)
