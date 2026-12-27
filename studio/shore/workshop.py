"""Small handmade parts, paint, directional sunrise and aerial perspective."""
from math import sin, cos, radians, pi, tau, hypot, exp
from random import Random
import bpy
from mathutils import Vector as V
from vehicle import Batch, new, color, paint
from path import clamp, blend, move

scene = bpy.context.scene
rng = Random(280723)
U = rng.uniform
pick = rng.choice
SUN_AZ = radians(-22.6)
SUN_ALT = radians(10.4)
SUN = V((cos(SUN_AZ)*cos(SUN_ALT),sin(SUN_AZ)*cos(SUN_ALT),sin(SUN_ALT)))


def key(obj, f, *props):
    for p in props: obj.keyframe_insert(data_path=p, frame=f)


class Graph:
    """Construct a compact node graph. Auto-lay it out once all links are in."""
    def __init__(self, mat):
        self.tree = mat.node_tree
        self.link = self.tree.links.new
        self.nodes = self.tree.nodes
        self.shader = self.nodes.get('Principled BSDF')
        self.output = self.nodes.get('Material Output')
        self.p = self.shader.inputs if self.shader else None

    def node(self, typ, **params):
        n = self.nodes.new('ShaderNode'+typ)
        for k,v in params.items(): setattr(n,k,v)
        return n

    def wire(self, a, b):
        if hasattr(a, 'is_output'): self.link(a,b)
        elif isinstance(a,str): b.default_value = color(a)
        else: b.default_value = a

    def math(self, op, a, b=0, clamp=False):
        n = self.node('Math', operation=op, use_clamp=clamp)
        self.wire(a,n.inputs[0])
        self.wire(b,n.inputs[1])
        return n.outputs[0]

    def vec(self, op, a, b=(0,0,0)):
        n = self.node('VectorMath', operation=op)
        self.wire(a,n.inputs[0])
        self.wire(b,n.inputs[1])
        return n.outputs[1 if op in ('LENGTH','DISTANCE','DOT_PRODUCT') else 0]

    def mix(self, a, b, t=1, op='MIX'):
        n = self.node('MixRGB',blend_type=op)
        self.wire(t,n.inputs[0])
        self.wire(a,n.inputs[1])
        self.wire(b,n.inputs[2])
        return n.outputs[0]

    def ramp(self, x, stops, interp='LINEAR'):
        n = self.node('ValToRGB')
        self.wire(x,n.inputs[0])
        r = n.color_ramp
        r.interpolation = interp
        e = r.elements
        e.remove(e[1])
        for i,(at,c) in enumerate(stops):
            s = e.new(at) if i else e[0]
            s.position = at
            s.color = color(c) if isinstance(c,str) else c
        return n.outputs[0]

    def scalar(self, x, a, b, c=0., d=1., smooth=False):
        n = self.node('MapRange',clamp=True, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for i,v in enumerate((x,a,b,c,d)): self.wire(v,n.inputs[i])
        return n.outputs[0]

    def noise(self, v, scale=1, detail=2, rough=.58, warp=0., out=0):
        n = self.node('TexNoise')
        for k,x in [('Vector',v),('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',warp)]:
            self.wire(x,n.inputs[k])
        return n.outputs[out]

    def xyz(self, v, axis=2):
        n = self.node('SeparateXYZ')
        self.wire(v,n.inputs[0])
        return n.outputs[axis]

    def wind(self, v, delta):
        n = self.node('VectorMath',operation='ADD')
        self.wire(v,n.inputs[0])
        for f in (1,288):
            n.inputs[1].default_value = delta if f==288 else (0,0,0)
            key(n.inputs[1], f, 'default_value')
        return n.outputs[0]

    def bump(self, src, d, amount):
        n = self.node('Bump')
        self.wire(d,n.inputs['Distance'])
        self.wire(amount,n.inputs['Strength'])
        self.wire(src,n.inputs['Height'])
        self.link(n.outputs[0],self.p['Normal'])

    def haze(self, start=15., end=282., maxmix=.89, tone='ffddba'):
        d = self.node('CameraData').outputs['View Distance']
        alpha = self.scalar(d,start,end,0,maxmix)
        e = self.node('Emission')
        self.wire(tone,e.inputs[0])
        n = self.node('MixShader')
        self.wire(alpha,n.inputs[0])
        self.link(self.shader.outputs[0],n.inputs[1])
        self.link(e.outputs[0],n.inputs[2])
        self.link(n.outputs[0],self.output.inputs[0])

    def layout(self):
        root = self.output or self.nodes.get('World Output')
        depth = {}
        def walk(n,d=0):
            if depth.get(n,-1)>=d: return
            depth[n]=d
            for slot in n.inputs:
                for link in slot.links: walk(link.from_node,d+1)
        walk(root)
        heights = {}
        for n,d in depth.items():
            y = heights.get(d,430)
            n.location = (580-294*d,y)
            heights[d] = y-{'BSDF_PRINCIPLED':750,'TEX_NOISE':555,'TEX_VORONOI':580,
                             'MATH':218,'SEPARATE_XYZ':170}.get(n.type,335)


def mat(name, h, rough=.56, metal=.0, emit=.0, coat=.0, grain=None, dis=.0,
        stretch=None, haze=True, tone=None):
    m = paint(name,h,rough,metal,emit,coat)
    g = Graph(m)
    if rough>.38: g.p['Specular IOR Level'].default_value=.24
    if grain:
        xyz = g.node('TexCoord').outputs['Object']
        if stretch: xyz = g.vec('MULTIPLY',xyz,stretch)
        n = g.noise(xyz,grain,2.2)
        if tone:
            c = g.ramp(n,[(.24,tone),(.72,h)])
            g.link(c,g.p['Base Color'])
        if dis: g.bump(n,dis,.38)
    if haze: g.haze()
    g.layout()
    return m


def palette(name, colors, **kw):
    return [mat(name+' · '+h,h,**kw) for h in colors.split()]


def lamp(name, p, col, power, typ='SUN', size=1, shadow=False,
         target=(0,0,0), parent=None):
    l = bpy.data.lights.new(name,typ)
    l.energy=power
    l.color=color(col)[:3]
    l.use_shadow=shadow
    if typ=='SUN': l.angle=radians(size)
    if typ=='AREA':
        l.shape='RECTANGLE'
        l.size,l.size_y=size
    o = new(name,l,p,parent)
    o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
    return o


def atmosphere():
    """Bright fabric sky graded from robin's egg to apricot above the sea."""
    w = scene.world = bpy.data.worlds.new('The first trade winds')
    g = Graph(w)
    bg = g.nodes['Background']
    v = g.vec('MULTIPLY',g.node('TexCoord').outputs['Normal'],(-1,-1,-1))
    z = g.xyz(v)
    h = g.math('ADD',z,.16)
    c = g.ramp(h,[(0,'708d93'),(.12,'f8c697'),(.167,'ffd2a2'),(.23,'ffdfb5'),
                  (.315,'9dd9df'),(.50,'50b1d2'),(.85,'2372ad'),(1,'12578b')])
    # Project slow strata onto an upper sky-plane. Textured undersides face the coast.
    f = g.math('MAXIMUM',g.math('ADD',z,.03),.053)
    scale = g.node('VectorMath',operation='SCALE')
    g.link(v,scale.inputs[0])
    g.link(g.math('DIVIDE',1.,f),scale.inputs['Scale'])
    uv = g.vec('MULTIPLY',scale.outputs[0],(.86,.72,1.))
    t = g.noise(uv,.96,5,.58,.14)
    a = g.scalar(t,.526,.605,0,.87,True)
    cloud = g.ramp(t,[(.47,'ffccad'),(.57,'ffdec4'),(.61,'fff4cf'),(.74,'ffe3cd')])
    c = g.mix(c,cloud,g.math('MULTIPLY',a,g.scalar(z,.045,.185)))
    distance = g.vec('DISTANCE',v,SUN)
    corona = g.ramp(distance,[(.038,(21.,13.,6.,1)),(.0389,(4.,1.76,.42,1)),
                 (.054,(2.4,1.13,.36,1)),(.096,(1.38,.62,.18,1)),
                 (.18,(.63,.25,.071,1)),(.41,(.11,.028,.003,1)),(.73,(0,0,0,1))])
    c = g.mix(c,corona,1,'ADD')
    g.link(c,bg.inputs[0])
    bg.inputs[1].default_value=1.04
    g.layout()
    lamp('Sun on the headland',SUN*140,'ffdb9e',6.2,size=3.55,shadow=True)
    lamp('Open sky',(-45,29,60),'bde3ff',1.43,size=16)
    lamp('Light off the water',(-28,-64,29),'73ccf0',.66,size=12)


def glow():
    tree = scene.compositing_node_group = bpy.data.node_groups.new('Sea air','CompositorNodeTree')
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    layers = tree.nodes.new('CompositorNodeRLayers')
    layers.location=(-400,0)
    n=tree.nodes.new('CompositorNodeGlare')
    n.inputs['Type'].default_value='Fog Glow'
    n.inputs['Size'].default_value=.58
    n.inputs['Threshold'].default_value=1.22
    n.inputs['Strength'].default_value=.58
    out=tree.nodes.new('NodeGroupOutput')
    out.location=(330,0)
    tree.links.new(layers.outputs['Image'],n.inputs['Image'])
    tree.links.new(n.outputs['Image'],out.inputs[0])


def ellipsoid(b,m,p,d,n=8,rings=5):
    b.loft(m,[[(p[0]+d[0]*cos(i*tau/n)*sin(j*pi/rings),
                 p[1]+d[1]*sin(i*tau/n)*sin(j*pi/rings),
                 p[2]-d[2]*cos(j*pi/rings)) for i in range(n)]
               for j in range(1,rings)])


def strip(b,m,row,closed=False,reverse=False,smooth=False):
    k=len(b.v)
    b.v.extend(row)
    step = len(row)
    for i in range(step if closed else step-1):
        j=(i+1)%step
        face = (k-step+i,k-step+j,k+j,k+i)
        b.face(m,face[::-1] if reverse else face,smooth)


def ribbon(b,m,rows,reverse=False,smooth=False):
    for i,row in enumerate(rows):
        if not i: b.v.extend(row)
        else: strip(b,m,row,reverse=reverse,smooth=smooth)


def slab(b,m,verts):
    start=len(b.v)
    b.v.extend(verts)
    b.face(m,tuple(range(start,len(b.v))))
