"""Small physical models for both scales of the night-time diorama."""
import math
import random
import bpy
from mathutils import Vector, Euler
from vehicle import Batch, color, paint, new

S = .085
M = .0013
rng = random.Random(178722655)
pi, cos, sin, tau = math.pi, math.cos, math.sin, math.tau


def material(name, hue, rough=.41, metal=0., emit=0., coat=0., grain=0.):
    m = paint('Rondel · '+name,hue,rough,metal,emit,coat)
    if grain:
        graph = m.node_tree
        normal = graph.nodes.new('ShaderNodeBump')
        normal.inputs['Strength'].default_value = .23
        normal.inputs['Distance'].default_value = .132/grain
        geog = graph.nodes.new('ShaderNodeNewGeometry')
        noise = graph.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = grain
        noise.inputs['Detail'].default_value = 2.7
        graph.links.new(geog.outputs['Position'],noise.inputs['Vector'])
        graph.links.new(noise.outputs['Fac'],normal.inputs['Height'])
        graph.links.new(normal.outputs[0],graph.nodes.get('Principled BSDF').inputs['Normal'])
    return m


def key(ob,f,*names):
    for name in names:
        ob.keyframe_insert(data_path=name,frame=f)


def switch(ob,a,b):
    for f,off in ((a-1,True),(a,False),(b,False),(b+1,True)):
        ob.hide_render = ob.hide_viewport = off
        key(ob,f,'hide_render','hide_viewport')


def grow(ob,a,b,size=1.):
    for f,r in ((a,0.0001),(b,size)):
        ob.scale = (r,)*3
        key(ob,f,'scale')


def lamp(name,loc,hexcode,watts,radius,root,kind='POINT',target=None,shadow=False):
    d = bpy.data.lights.new(name,type=kind)
    d.color = color(hexcode)[:3]
    d.energy = watts
    d.use_shadow = shadow
    o = new(name,d,loc,root)
    if target is not None:
        o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if kind=='AREA':
        d.shape='DISK'
        d.size=radius
    elif kind=='SUN':
        d.angle=radius
    else:
        d.shadow_soft_size=radius
    return o


def path(name,pts,m,r,parent,loop=False,sides=2):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = r
    data.bevel_resolution = sides
    data.use_fill_caps = True
    data.resolution_u = 1
    data.bevel_factor_mapping_end = 'SPLINE'
    data.materials.append(m)
    spl=data.splines.new('POLY')
    spl.points.add(len(pts)-1)
    spl.points.foreach_set('co',[x for p in pts for x in (*p,1.)])
    spl.use_cyclic_u = loop
    return new(name,data,parent=parent)


class Model(Batch):
    def block(self,m,p,dim,yaw=0.,pitch=0.,tilt=0.):
        """Hard-edge box for distant scenery and small striping."""
        x,y,z = [v*.5 for v in dim]
        a = Euler((tilt,pitch,yaw)).to_matrix()
        center = Vector(p)
        self.loft(m,[[a@Vector((u,v,w))+center for u,v in
                      ((-x,-y),(x,-y),(x,y),(-x,y))] for w in (-z,z)],False)

    def disc(self,m,x,y,z,r,h,n=24,top=None,s=True):
        self.lathe(m,(x,y,z),[(0,r),(h,r if top is None else top)],n=n,s=s)

    def hoop(self,m,p,r,w,n=48,t=8,tilt=(0,0,0)):
        a=Euler(tilt).to_matrix()
        center=Vector(p)
        rings = []
        for i in range(n+1):
            q=i*tau/n
            rings.append([center+a@Vector(((r+w*cos(u))*cos(q),
                                            (r+w*cos(u))*sin(q),-w*sin(u)))
                          for u in [j*tau/t for j in range(t)]])
        self.loft(m,rings,True,False)

    def pebble(self,m,x,y,z,r,height,n=7,smooth=False):
        start=rng.random()*tau
        shape = [rng.uniform(.86,1.13) for _ in range(n)]
        self.loft(m,[[(x+r*b*shape[i]*cos(start+tau*i/n),
                        y+r*b*shape[i]*sin(start+tau*i/n),z+a*height)
                       for i in range(n)] for a,b in [(0,.77),(.39,1.),(.82,.71),(1.,.33)]],
                  smooth)

    def fir(self,x,y,z,h,rich=False):
        n = 9 if rich else 6
        self.disc(bark,x,y,z,h*.041,h*.43,n=6)
        m = rng.choice(pine)
        for layer in range(3 if rich else 2):
            b = z+(.11+layer*.203)*h
            w = (.238-layer*.042)*h
            t = (.54 if layer==0 else .52)*h
            self.disc(m,x,y,b,w,t,n,.012,False)
            self.disc(frost,x,y,b+t*.22,w*.83,t*.82,n,.024,False)


snow = material('Porcelain snow','d0e7fe',.69,.08,0.,.11,65.)
frost = material('Frost tips','f1fbff',.47,.05,.013,.13)
pack = material('Compressed ice','7196af',.69,.02,.025)
road = material('Basalt asphalt','263447',.56,.14,0,.13,125.)
rock = [material('Basalt %i'%i,h,.68,.06) for i,h in enumerate(
    ('233348','42576a','243d4b','385966'))]
pine = [material('Fir %i'%i,h,.69,.01,.015) for i,h in enumerate(
    ('113939','125358','164550','23485a'))]
bark = material('Pine bark','4a3737',.64)
brass = material('Brushed brass','f9a650',.27,.78,.04,.31,45.)
bronze = material('Bronzed casing','ad6833',.34,.6,.022,.15)
gold = material('Old gold','ffca6d',.24,.67,.06,.44)
iron = material('Blue steel','1e384a',.32,.55,.026,.30)
teal = material('Sea enamel','166572',.29,.38,.04,.41)
ink = material('Rubber','121926',.55,.19)
white = material('Porcelain','fff3da',.34,.03,.09,.38)
red = material('Oxide','d03925',.29,.2,.037,.5)
blue = material('Roundabout blue','186eae',.27,.21,.11,.41)
fire = material('Warm windows','ffae57',.35,.03,2.0)
hot = material('Filaments','ffce82',.22,.05,5.6)
glow = material('Ice lights','a4f2ff',.25,.04,1.5)
glass = material('Unlit windows','18374b',.2,.27,.06,.22)
amber = material('Baseline','ffb34a',.23,.11,1.72)
rose = material('Three lengths','ff5a4f',.24,.11,1.66)
violet = material('Bypass','c7a6ff',.2,.08,1.59)
mint = material('Return','69ffde',.25,.08,2.3)

# Colder blue fill and the AgX shoulder desaturate the filaments. The paint
# chips stay in the film palette; the glowing cores have separate filters.
for enamel, tone in ((amber,'ff9824'),(rose,'ff1e17'),(violet,'ae83ff')):
    enamel.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=color(tone)
