"""The midnight crossing • an original miniature road movie for Blender 5."""
import sys, argparse
from math import pi, sin, cos, sqrt, atan, atan2, radians, exp, tau
from random import Random
from pathlib import Path
import bpy
from mathutils import Vector, Euler, noise

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vehicle import Batch, build_car, new, color, paint, profile

parser=argparse.ArgumentParser()
parser.add_argument('directory',type=Path)
parser.add_argument('--save',action='store_true')
parser.add_argument('--preview',nargs='+',type=int)
parser.add_argument('--samples',type=int,default=5)
parser.add_argument('--scale',type=int,default=32)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
work=args.directory.resolve()
work.mkdir(parents=True,exist_ok=True)
assert bpy.app.background and '--factory-startup' in sys.argv and not bpy.data.filepath
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='The Ninth Bend • Iceland'
scene.frame_start=1
scene.frame_end=576
rr=scene.render
rr.engine='BLENDER_EEVEE'
rr.resolution_x=3840
rr.resolution_y=2160
rr.resolution_percentage=100
rr.fps=24
rr.threads_mode='FIXED'
rr.threads=3
rr.filepath='//frames/shot_'
rr.image_settings.file_format='PNG'
rr.image_settings.color_mode='RGB'
rr.image_settings.compression=17
rr.use_motion_blur=True
rr.motion_blur_shutter=.27
ee=scene.eevee
ee.taa_render_samples=18
ee.shadow_pool_size='1536'
ee.shadow_ray_count=2
ee.shadow_step_count=8
ee.motion_blur_steps=1
ee.use_fast_gi=True
ee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
ee.fast_gi_distance=.54
ee.fast_gi_ray_count=2
ee.bokeh_max_size=184
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
cam=new('Road movie • 35',bpy.data.cameras.new('Anamorphic'))
scene.camera=cam
cam.rotation_mode='QUATERNION'
lens=cam.data
lens.clip_start=.035
lens.clip_end=1550
lens.dof.use_dof=True
lens.dof.aperture_blades=8
lens.dof.aperture_ratio=1.12
rng=Random(720)
U=rng.uniform
choice=rng.choice
V=Vector
def key(obj,f,*props):
    for p in props: obj.keyframe_insert(data_path=p,frame=f)
def change(o,prop,midnight,morning):
    for f,value in [(288,midnight),(289,morning)]:
        setattr(o,prop,value)
        key(o,f,prop)
def fade(sock,a,b):
    change(sock,'default_value',a,b)
def clamp(x):
    return min(1,max(0,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def mix(a,b,t):
    return a+(b-a)*t
def lamp(name,p,c,power,r=1,target=None,shadow=False,typ='AREA',parent=None):
    data=bpy.data.lights.new(name,typ if target is not None else 'POINT')
    data.energy=power
    data.color=color(c)[:3]
    data.use_shadow=shadow
    if data.type=='AREA':
        data.size=r
        data.shape='DISK'
    elif data.type=='SUN':
        data.angle=radians(r)
    else: data.shadow_soft_size=r
    ob=new(name,data,p,parent)
    if target is not None:
        ob.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
    return ob

class Graph:
    def __init__(self,mat):
        self.nt=mat.node_tree
        self.nodes=self.nt.nodes
        self.link=self.nt.links.new
        self.p=self.nodes.get('Principled BSDF')
    def make(self,t,x=-360,y=0):
        n=self.nodes.new('ShaderNode'+t)
        n.location=(x,y)
        return n
    def plug(self,src,dst):
        if hasattr(src,'is_output'): self.link(src,dst)
        else: dst.default_value=src
    def math(self,op,a,b,x=-600,y=0):
        n=self.make('Math',x,y)
        n.operation=op
        self.plug(a,n.inputs[0]); self.plug(b,n.inputs[1])
        return n.outputs[0]
    def vec(self,op,a,b,x=-800,y=0):
        n=self.make('VectorMath',x,y)
        n.operation=op
        self.plug(a,n.inputs[0]); self.plug(b,n.inputs[1])
        return n.outputs[1 if op in ('DOT_PRODUCT','DISTANCE') else 0]
    def mix(self,a,b,t=1,op='MIX',x=-400,y=0):
        n=self.make('MixRGB',x,y)
        n.blend_type=op
        self.plug(t,n.inputs[0])
        self.plug(a,n.inputs[1]); self.plug(b,n.inputs[2])
        return n.outputs[0]
    def noise(self,pos,scale,detail=3,rough=.58,x=-800,y=0):
        n=self.make('TexNoise',x,y)
        self.link(pos,n.inputs['Vector'])
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=rough
        return n.outputs[0]
    def ramp(self,src,colors,x=-540,y=0):
        n=self.make('ValToRGB',x,y)
        self.link(src,n.inputs[0])
        e=n.color_ramp.elements
        e.remove(e[1])
        for i,(p,c) in enumerate(colors):
            elm=e.new(p) if i else e[0]
            elm.position=p
            elm.color=color(c) if isinstance(c,str) else c
        return n.outputs[0]
    def bump(self,src,d,amount):
        n=self.make('Bump',-320,-300)
        n.inputs['Distance'].default_value=d
        n.inputs['Strength'].default_value=amount
        self.link(src,n.inputs['Height'])
        self.link(n.outputs[0],self.p.inputs['Normal'])
def grain(m,sc,d,strength,col=None,stretch=None):
    g=Graph(m)
    v=g.make('TexCoord',-1410).outputs['Object']
    if stretch: v=g.vec('MULTIPLY',v,stretch,-1150)
    n=g.noise(v,sc)
    g.bump(n,d,strength)
    if col:
        c=g.ramp(n,[(.21,col[0]),(.74,col[1])])
        g.link(c,g.p.inputs['Base Color'])
    return g,n

def sky():
    w=scene.world=bpy.data.worlds.new('Midnight → sunrise')
    g=Graph(w)
    bg=g.nodes['Background']
    v=g.vec('MULTIPLY',g.make('TexCoord',-2250).outputs['Normal'],(-1,-1,-1),-2020)
    z=g.make('SeparateXYZ',-1810)
    g.link(v,z.inputs[0])
    h=g.math('ADD',z.outputs[2],.09,-1580)
    n=g.ramp(h,[(0,'10506b'),(.11,'14739a'),(.225,'123c66'),(.43,'08182f'),(.66,'030a18')],-1260,260)
    d=g.ramp(h,[(0,'e65e42'),(.10,'ff9349'),(.17,'ffb378'),(.26,'eb7a75'),(.41,'706393'),(.58,'244571'),(1,'163269')],-1260,-40)
    cloud=g.noise(g.vec('MULTIPLY',v,(1,1,7),-1620,-380),4.1,5,.58,-1310,-380)
    mask=g.ramp(cloud,[(.46,'000000'),(.58,'242424'),(.68,'bcbcbc'),(.78,'ffffff')],-1020,-390)
    d=g.mix(d,color('843566'),mask,x=-740,y=-290)
    dist=g.vec('DISTANCE',v,V((1,.102,.082)).normalized(),-1610,-790)
    sun=g.ramp(dist,[(.032,(13,8,3,1)),(.034,(2.88,1.29,.28,1)),(.09,(1.42,.485,.124,1)),(.29,(.31,.052,.012,1)),(.61,(0,0,0,1))],-1030,-770)
    d=g.mix(d,sun,1,'ADD',-540,-290)
    out=g.mix(n,d,0,x=-218,y=260)
    fade(out.node.inputs[0],0,1)
    g.link(out,bg.inputs[0])
    fade(bg.inputs[1],.72,1.03)
    bg.location=(110,180)
    g.nodes.get('World Output').location=(375,180)
    sun=lamp('Solstice', (58,16,23),'ffe5aa',4.4,3,(0,0,0),True,'SUN')
    change(sun.data,'energy',0,3.5)
    moon=lamp('Skylight',(-60,23,55),'9ddcff',1.32,7,(0,0,0),True,'SUN')
    change(moon.data,'energy',1.32,.38)
    fill=lamp('Northern fill',(32,-40,38),'678fd5',.82,12,(0,0,0),False,'SUN')
    change(fill.data,'energy',.82,.6)
sky()

def halo(name,c,gain,attr=False):
    mat=paint(name,c)
    mat.surface_render_method='BLENDED'
    mat.use_transparency_overlap=True
    g=Graph(mat)
    g.nodes.remove(g.p)
    trans=g.make('BsdfTransparent',-310,250)
    em=g.make('Emission',-310,30)
    em.inputs[0].default_value=color(c)
    em.inputs[1].default_value=gain
    add=g.make('AddShader',0,150)
    g.link(trans.outputs[0],add.inputs[0])
    g.link(em.outputs[0],add.inputs[1])
    g.link(add.outputs[0],g.nodes['Material Output'].inputs['Surface'])
    if attr:
        a=g.make('VertexColor',-770)
        a.layer_name='Light'
        g.link(a.outputs[0],em.inputs[0])
    return mat,em
def colorize(b,name,light,parent=None):
    ob=b.finish(name,parent=parent)
    c=ob.data.color_attributes.new(name='Light',type='FLOAT_COLOR',domain='POINT')
    c.data.foreach_set('color',[u for l in light for u in l])
    ob.visible_shadow=False
    return ob

def aurora():
    vault=new('Upper atmosphere')
    follow=vault.constraints.new('COPY_LOCATION')
    follow.target=cam
    mat,em=halo('Solar wind','6dffbf',1,True)
    fade(em.inputs[1],1,0)
    b=Batch(); cc=[]
    def star(a,z,r,c):
        u=V((cos(a),sin(a),z)).normalized()
        v=V((-sin(a),cos(a),0))
        w=u.cross(v)
        j=len(b.v); b.v.append(530*u); cc.append(c)
        for i in range(8):
            t=tau*i/8
            b.v.append(530*u+r*(cos(t)*v+sin(t)*w))
            cc.append((0,0,0,1))
            b.face(mat,(j,j+1+i,j+1+(i+1)%8))
    for i in range(2000):
        a=U(-.45,3.92); z=U(.06,.73); u=U(0,1)**6
        h=U(.3,1)*(1+u*5)
        star(a,z,.17+.49*u,(.69*h,.95*h,h,1))
    star(2.67,.18,1.35,(7,8,10,1))
    colorize(b,'Pleiades • ice crystals',cc,vault)
    b=Batch(); cc=[]
    for j in range(3):
        for i in range(1151):
            a=1.07+i*.00245
            base=.202+.041*cos(7*a+j*.82)+.057*sin(4.3*a+j*.41)+.014*sin(21*a+j)-.041*j
            base+=.036*sin(9.1*a+j*.25)
            wiggle=.004*sin(34*a+j)+.003*cos(63*a)+.0009*sin(211*a+j)
            h= .68+.24*sin(41*a+j)+.18*sin(233*a)+.11*cos(731*a)
            h*= (.46+.35*cos(13*a+.42*j)+.24*sin(28*a+j))*(.93-.21*j)
            h=max(0,h)
            w=.137+.067*cos(15*a+j)+.028*sin(46*a)
            start=len(b.v)
            for k,(t,c) in enumerate([(-.18,(0,0,0)),(-.052,(.005,.065,.049)),(0,(.028,.67,.36)),(.062,(.042,1.08,.71)),(.25,(.028,.53,.46)),(.54,(.033,.16,.29)),(.85,(.115,.052,.169)),(1.6,(0,0,0))]):
                az=a+wiggle+t*.057*sin(3*a+.4)
                z=base+w*t
                b.v.append((431*cos(az),431*sin(az),431*z))
                cc.append(tuple(h*v for v in c)+(1,))
                u=start+k
                if i and k: b.face(mat,(u-9,u-1,u,u-8))
    ob=colorize(b,'Aurora • curtains',cc,vault)
    for f,t in [(1,-.037),(192,.042)]:
        ob.rotation_euler.z=t
        key(ob,f,'rotation_euler')
    for o in vault.children: change(o,'hide_render',False,True)
aurora()

snow=paint('Blue snow','d8ecf8',.78)
grain(snow,16,.011,.46,('c2dced','f9fffd'))
firn=paint('Wind slabs','c8dbed',.68)
ice=paint('Ice cave','58bdd0',.26,.19,.035,.37)
slate=paint('Blue basalt','263346',.64)
grain(slate,3,.041,.43,('101824','465566'))
shale=paint('Black sand','1c2432',.79)
pumice=paint('Scoria','39465a',.57)
tarmac=paint('Wet asphalt','1e2937',.26,.09,0,.055)
fade(Graph(tarmac).p.inputs['Specular IOR Level'],.218,.054)
fade(Graph(tarmac).p.inputs['Metallic'],.09,.022)
fade(Graph(tarmac).p.inputs['Coat Weight'],.081,.011)
g,n=grain(tarmac,14,.009,.43,('101624','354457'))
d=g.noise(g.vec('MULTIPLY',g.nodes['Texture Coordinate'].outputs['Object'],(.18,1,1),-1140,410),1.47,4,.58,-875,410)
g.link(g.ramp(d,[(.32,'838383'),(.65,'bdbdbd')],-520,410),g.p.inputs['Roughness'])
white=paint('Thermoplastic','ebe0c7',.34,.15,.055)
ochre=paint('Ochre posts','ff8d0f',.33,.21)
rubber=paint('Cold iron','162132',.41,.53)
copper=paint('Salvaged copper','db7638',.32,.52)
lampglass=paint('Lamp glass','ffbe5f',.25,.04,6.32)
signal=paint('Cats eyes','ffb65e',.32,.08,1.58)
cranberry=paint('Lighthouse red','d72d1d',.34,.07,.025,.36)
ivory=paint('Chalk enamel','ffedd0',.3,.21)
sea=paint('Norwegian Sea','146074',.22,.27,0,.127)
grain(sea,.66,.196,.63,('0c2948','237385'),(.37,2.3,1))
def grid(name,nu,nv,pos,mat,sm=True):
    b=Batch()
    for i in range(nu+1):
        for j in range(nv+1):
            a=len(b.v)
            b.v.append(pos(i,j))
            if i and j:
                ids=(a-nv-2,a-1,a,a-nv-1)
                b.face(mat(i,j,b,ids) if callable(mat) else mat,ids,sm)
    return b.finish(name)
def hill(x,y,h=0):
    return noise.noise_vector((x,y,h),noise_basis='PERLIN_ORIGINAL')[0]
def relief(x,y):
    return sum(hill(x*s,y*s,1.3)/s for s in (1,2,4,8,16))
def mountains():
    for layer in range(2):
        rr=[365,226][layer]
        ph=.78*layer
        def pos(i,j):
            a=-1.78+i*.0055
            t=j/48
            r=rr*(.67+.57*t)
            x=r*cos(a); y=r*sin(a)
            z=(.086+.029*sin(7*a+ph)+.029*sin(19*a+ph*7)+.011*sin(48*a-3*ph))
            z+=.17*exp(-((a-2.47+ph*.041)/.134)**4)
            z+=.138*exp(-((a-.67+ph*.15)/.169)**2)
            z+=.12*exp(-((a+.28+ph*.16)/.19)**2)
            z+=.069*exp(-((a-3.24+ph*.15)/.28)**2)
            z=max(.06,z)*(.10+.90*smooth(abs(a-.095)/.39))
            z*=.97 if not layer else .72
            f=relief(x*.046+ph,y*.046+ph)
            g=relief(x*.162,y*.162)
            height=rr*(z+.025*f+.008*g)*max(0,1-abs((t-.68+f*.06)/.62))**1.32
            return x,y,height-9
        def rock(i,j,b,ids):
            a,c,d,e=[V(b.v[h]) for h in ids]
            n=(c-a).cross(e-a).normalized()
            if n.z<0: n.negate()
            if n.z>.83-.43*smooth(a.z/35)+.17*hill(a.x*.21,a.y*.21,a.z*.42): return firn
            return slate if n.z<.48 else pumice
        ob=grid('Ice cap' if not layer else 'Glacial walls',1050,48,pos,firn,True)
        ob.data.flip_normals()
        for idx,mat in enumerate(ob.data.materials):
            m=mat.copy()
            m.name=('Cloud veil • ' if not layer else 'Mist • ')+mat.name
            ob.data.materials[idx]=m
            g=Graph(m)
            geo=g.make('NewGeometry',-1940,-540)
            xyz=g.make('SeparateXYZ',-1620,-540)
            g.link(geo.outputs['Position'],xyz.inputs[0])
            normal=g.vec('DOT_PRODUCT',geo.outputs['Normal'],(0,0,1),-1580,270)
            h=g.math('MULTIPLY',xyz.outputs[2],.013,-1280,-550)
            rockgrain=g.noise(g.vec('MULTIPLY',geo.outputs['Position'],(1,1,1.87),-1600,910),.294,5,.64,-1200,910)
            bias=g.math('MULTIPLY',h,.487,-1070,227)
            s0=g.math('ADD',normal,bias,-865,210)
            s1=g.math('ADD',s0,g.math('MULTIPLY',rockgrain,1.09,-954,665),-672,247)
            blend=g.math('MULTIPLY',s1,.526,-469,269)
            tone=g.ramp(blend,[(.21,'101827'),(.52,'15253c'),(.673,'1e3551'),(.709,'547993'),(.741,'b9d4ea'),(.91,'fff9f2')],-352,340)
            g.link(tone,g.p.inputs['Base Color'])
            g.bump(rockgrain,.51,.51)
            veil=g.ramp(h,[(0,(.92,.92,.92,1)),(.3,(.69,.69,.69,1)),(1,(.20,.20,.20,1))],-960,-550)
            lum=g.mix(color('1a506d' if layer else '468ea9'),color('5a536e' if layer else 'd87967'),0,x=-1120,y=-850)
            fade(lum.node.inputs[0],0,1)
            g.link(g.mix(lum,veil,1,'MULTIPLY',-630,-630),g.p.inputs['Emission Color'])
            fade(g.p.inputs['Emission Strength'],.49,.39)
            g.p.inputs['Specular IOR Level'].default_value=.18
    grid('Fjord',1,1,lambda i,j: (1100*i-550,1100*j-550,-5.26),sea)
mountains()

def path(x):
    u=max(x-24,0)
    p=max(-x-86,0)
    return 12*sin(u*.054)**2-18*sin(u*.023)**2-16*sin(p*.052)**2
def heading(x):
    return atan((path(x+1.31)-path(x-1.31))/2.62)
def road(x,y,z=0):
    a=heading(x)
    w=1-smooth((abs(y)-4)/15)
    return x-y*sin(a)*w,path(x)+y*mix(1,cos(a),w),z
def land(x,y):
    t=abs(y)-3.49
    stagger=.4*sin(x*.31)+.63*sin(x*.117)
    if y>0:
        edge=7.4+stagger+26*exp(-((x+92)/16)**4)+24*exp(-((x-129)/24)**4)
        return -7*smooth((y-edge)/4)+(.28+.19*hill(x*.6,y*.9)+.15*hill(x*.22,y*.22))*smooth(t*1.84)
    v=(.35+.17*hill(x*.73,y*.9)+.12*hill(x*.22,y*.22))*smooth(t*1.51)
    return v+smooth((t-5)/19)*(5.8+2.7*relief(x*.09,y*.11)+3.55*sin(x*.085))+smooth((t-22)/23)*7-25*smooth((t-40)/19)
def simple(b,m,p,size,a=0):
    x,y,z=p
    l,w,h=(q*.5 for q in size)
    b.loft(m,[[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+t) for u,v in ((l,w),(-l,w),(-l,-w),(l,-w))] for t in (-h,h)],False)
def stone(b,p,r,h):
    x,y,z=p
    n=6; a=U(0,1)
    fl=[r*U(.79,1.21) for i in range(n)]
    tilt=U(-.23,.23)
    def row(t,w=1):
        return [(x+w*fl[i]*cos(a+i*tau/n),y+w*fl[i]*sin(a+i*tau/n),z+h*t+min(h,1)*tilt*sin(a+i*tau/n)) for i in range(n)]
    b.loft(choice([slate,slate,pumice,shale]),[row(-.61,1.12),row(.39,1),row(.5,.77)],False)
    if rng.random()<.62:
        b.loft(snow,[row(.444,.904),row(.546,.72),row(.569,.44)],True)
def roadworks():
    lo=-151
    count=735
    grid('Route 1',count,1,lambda i,j: road(lo+i*.5,7.38*(j-.5)),tarmac)
    for y,w in ((3.36,.115),(-3.36,.115)):
        grid('Edge line',count,1,lambda i,j:road(lo+i*.5,y+w*(j-.5),.009),white)
    for side in (-1,1):
        def coord(i,j):
            x=lo+i*.5
            v=abs(j-(0 if side>0 else 60))
            y=side*(3.48+v*.18+.016*v*v+U(-.12,.12))
            if side>0: y=3.48+.534*v+U(-.091,.091)
            if v==0: y=side*(3.41+U(-.042,.12))
            return road(x,y,land(x,y)-(.041 if v==0 else 0))
        def ground(i,j,b,ids):
            a,c,d,e=[V(b.v[h]) for h in ids]
            n=(c-a).cross(e-a).normalized()
            if min(b.v[k][2] for k in ids)<-.18: return slate
            return snow
        grid('Snow bank',count,60,coord,ground)
    b=Batch()
    for i in range(96):
        x=lo+4*i
        for t in range(4):
            u=x+.5*t
            simple(b,white,road(u,0,.009),(.51,.127,.012),heading(u))
        for side in [1,-1]:
            if i%2 or (side<0 and -87<x<56): continue
            p=V(road(x,side*3.86,.562))
            a=heading(x)
            simple(b,ochre,p,(.11,.135,1.124),a)
            simple(b,rubber,p+V((0,0,.424)),(.118,.139,.239),a)
            simple(b,signal,p+V((0,0,.426)),(.122,.099,.136),a)
    b.finish('Edge reflectors')
    b=Batch()
    for i in range(1140):
        x=U(-150,209)
        y=U(7.01,11.4)
        if i<422: y=-U(6,26)
        r=U(.33,1.41) if y>0 else U(.35,1.91)
        if y>0: stone(b,road(x,y,-2.96),r,U(4.7,6.89))
        elif not (-87<x<61 and y>-10): stone(b,road(x,y,land(x,y)-.31),r,r*U(1,3)*(.44 if 52<x<77 else 1))
    for i in range(735):
        x=U(-141,195)
        y=choice([-1,1])*U(3.855,6.9)
        r=U(.043,.31)
        stone(b,road(x,y,land(x,y)-.037),r,r*U(.8,2.25))
    b.finish('Columnar basalt')
    b=Batch()
    for i in range(173):
        x=U(-167,198)
        y=U(31,153)
        size=U(.3,3.3)
        stone(b,(x,y,-5.37),size,size*U(.62,1.5))
    b.finish('Skerries')
roadworks()
def lanterns():
    b=Batch()
    for x in (-138,-115,-92,-69,-46,-23,0,23,47,70,104,117,140,163):
        base=V(road(x,4.49)); a=heading(x)
        def v(y,z):
            return base+V((-y*sin(a),y*cos(a),z))
        b.lathe(rubber,base,[(0,.23),(.72,.21),(.87,.106),(4.3,.071)],2,12)
        for z in (.75,.94,3.99,4.28):
            b.lathe(copper,base,[(z-.032,.129),(z+.036,.129)],2,12)
        b.tube(rubber,v(0,3.54),v(-.73,4.207),.041)
        b.tube(copper,v(.1,4.21),v(-1.12,4.21),.067)
        p=v(-1.12,3.783)
        b.lathe(rubber,p,[(.223,.37),(.302,.32),(.405,.092),(.479,.08)],2,16)
        b.lathe(copper,p,[(.179,.373),(.222,.376)],2,16)
        b.lathe(lampglass,p,[(-.093,.148),(-.063,.202),(.195,.223)],2,16)
        b.lathe(copper,p,[(-.121,.073),(-.092,.179),(-.041,.186)],2,16)
        for q in range(4):
            u=V((cos(q*pi/2),sin(q*pi/2),0))
            b.tube(rubber,p+.181*u+V((0,0,-.05)),p+.225*u+V((0,0,.19)),.017)
        light=lamp('Road lantern',p,'ff943d',495,.42)
        light.data.use_custom_distance=True
        light.data.cutoff_distance=10
        change(light.data,'energy',495,45)
    b.finish('Copper lanterns')
lanterns()
def coastal_lights():
    yellow=paint('Dandelion','ffb13d',.49)
    teal=paint('Heritage plank','137683',.53)
    navy=paint('Mariner','1d395d',.48)
    red=paint('Tin roof','ca3722',.44,.14)
    amber=paint('Curtains','ff9a36',.4,.06,3.65)
    blue=paint('Old glass','193345',.24,.28)
    b=Batch()
    def tower(x,y,size):
        p=V((x,y,0))
        def v(x,y,z): return p+V((x,y,z))*size
        def turn(m,*lev):
            b.lathe(m,p,[(z*size,r*size) for z,r in lev],n=48)
        turn(slate,(-1,2.07),(.69,1.99),(.79,1.96))
        turn(cry,(.79,1.85),(1.13,1.78))
        for i,m in enumerate((ivory,cry,ivory,cry,ivory)):
            r=1.75-i*.156
            z=1.13+i*1.58
            turn(m,(z,r),(z+1.58,r-.156))
            if i in (1,3):
                for t in (-.785,.785,2.35,3.93):
                    for mat,k,w,h in ((ivory,0,.58,.89),(navy,.028,.49,.80),(amber,.05,.346,.65)):
                        simple(b,mat,v((r-.064+k)*cos(t),(r-.064+k)*sin(t),z+.709),(.12*size,w*size,h*size),t)
        turn(rubber,(9.03,1.03),(9.27,1.28),(9.34,1.69),(9.56,1.69))
        turn(cry,(9.56,.96),(9.96,.96))
        turn(lampglass,(9.91,.894),(11.11,.894))
        turn(rubber,(11.11,1.13),(11.24,1.13))
        turn(cry,(11.24,1.11),(11.74,.71),(12.08,.13),(12.45,.071))
        for i in range(16):
            t=i*tau/16
            for r,z1,z2 in ((1.53,9.5,10.29),(.903,9.89,11.16)):
                b.tube(rubber,v(r*cos(t),r*sin(t),z1),v(r*cos(t),r*sin(t),z2),.024*size)
            for z in (9.94,10.27):
                b.tube(copper,v(1.53*cos(t),1.53*sin(t),z),v(1.53*cos(t+tau/16),1.53*sin(t+tau/16),z),.036*size)
        for m,d,w,h in ((ivory,1.82,1.21,2.36),(navy,1.874,.98,2.24)):
            simple(b,m,v(0,-d,1.62),(w*size,.23*size,h*size))
        for z in range(4):
            simple(b,slate,v(0,-2.18-.21*z,.61-.12*z),(1.41*size,.45*size,.20*size))
        lamp('Signal lantern',v(0,0,10.47),'ff9931',657*size*size,1.07)
        lamp('Beacon wash',v(3,-3.7,3),'ffb962',911*size*size,1.6,v(0,0,4.5))
        if x<0:
            m,em=halo('Beacon refraction','ffca73',1,True)
            a=Batch()
            cc=[]
            for j in range(36):
                t=j/35
                start=len(a.v)
                for i in range(32):
                    phi=tau*i/32
                    r=(.37+.078*t*28)*size
                    a.v.append(((1+t*28)*size,r*cos(phi),r*sin(phi)))
                    h=(1-t)**2*.072
                    cc.append((h,h*.68,h*.24,1))
                    if j:
                        k=start+i; l=start+(i+1)%32
                        a.face(m,(k-32,l-32,l,k))
            o=colorize(a,'Sweep • lighthouse',cc)
            o.location=v(0,0,10.47)
            for f,t in [(1,1.06),(192,-3.4)]:
                o.rotation_euler.z=t
                key(o,f,'rotation_euler')
            change(o,'hide_render',False,True)
    cry=paint('Signal paint','ef351d',.42,.09,.05)
    tower(-91,12.78,.976)
    tower(118,path(118)+19,1.29)
    def cottage(x,y,z,ang,scale,wall,church=False):
        def v(u,w,h): return V((x+scale*(cos(ang)*u-sin(ang)*w),y+scale*(sin(ang)*u+cos(ang)*w),z+scale*h))
        def plank(m,u,w,h,l,d,k):
            simple(b,m,v(u,w,h),(scale*l,scale*d,scale*k),ang)
        roof=red if wall in (ivory,teal) else navy
        plank(slate,0,0,-.18,5.61,7.16,1.6)
        plank(wall,0,0,1.922,5.45,7,3.02)
        b.loft(wall,[[v(u,y,h) for u,h in ((-2.725,3.42),(0,5.25),(2.725,3.42))] for y in (-3.5,3.5)],False)
        for q in (-1,1):
            for m,dh in ((roof,.01),(snow,.135)):
                b.loft(m,[[v(q*u,w,5.31-u*.678+dh+k) for u,w in ((0,-3.78),(3.09,-3.78),(3.09,3.78),(0,3.78))][::q] for k in (-.08,.084)],False)
            for d in (-1,1):
                plank(ivory,2.71*q,3.49*d,1.911,.141,.141,3.21)
            for y0 in (-2.18,0,2.18):
                for m,u,w,h in ((ivory,2.742,1.23,1.58),(navy,2.78,1.08,1.43),(choice([amber,lampglass,amber,blue]),2.81,.969,1.29)):
                    plank(m,q*u,y0,1.979,.109,w,h)
                plank(ivory,q*2.89,y0,1.979,.056,.065,1.36)
                plank(ivory,q*2.89,y0,2.122,.056,1.051,.08)
            for x0 in (-1.62,1.62,0):
                z0=1.967 if x0 else 4.092
                for m,f,w in ((ivory,3.54,1.04),(amber,3.58,.81)):
                    plank(m,x0,f*q,z0,w,.081,w)
                plank(ivory,x0,3.636*q,z0,.076,.064,1.012)
                plank(ivory,x0,3.636*q,z0,1.007,.064,.075)
            plank(ivory,0,3.534*q,1.591,1.3,.113,2.25)
            plank(navy,0,3.59*q,1.558,1.07,.123,2.13)
        for q in (-1,1):
            plank(ivory,q*2.996,0,3.283,.148,7.586,.139)
            for i in range(12):
                plank(wall,q*2.739,0,.576+.224*i,.053,6.97,.039)
            plank(navy,0,q*3.716,.479,1.56,.47,.183)
            plank(slate,0,q*3.997,.328,1.79,.356,.125)
            plank(navy,0,q*3.708,2.849,.206,.237,.079)
            plank(lampglass,0,q*3.708,2.747,.133,.159,.159)
            for i in range(12):
                plank(wall,0,q*3.507,.576+.224*i,5.38,.055,.039)
        plank(snow,0,0,5.43,.359,7.59,.166)
        plank(wall,1.17,.95,4.88,.66,.717,1.64)
        plank(roof,1.17,.95,5.73,.759,.81,.222)
        if church:
            plank(ivory,0,-3.336,3.84,2.55,2.64,7.54)
            for q in (-1,1):
                plank(amber,1.29*q,-3.336,6.28,.113,.64,1.08)
                plank(amber,0,-3.336+q*1.336,6.28,.66,.119,1.08)
            plank(roof,0,-3.336,7.62,2.82,2.82,.31)
            b.loft(red,[[v(u*r,-3.336+w*r,h) for u,w in ((1,1),(-1,1),(-1,-1),(1,-1))] for r,h in ((1.395,7.72),(.086,12.33))],False)
            plank(copper,0,-3.336,12.78,.078,.078,1.25)
            plank(copper,0,-3.336,13.01,.88,.078,.078)
        light=lamp('Cabin spill',v(.36,-3.91,2.22),'ff9436',96*scale*scale,.64)
        light.data.use_custom_distance=True
        light.data.cutoff_distance=7.1
    for i,(x,y,a) in enumerate(((-97,15,.65),(-103,10,.23),(-94,6,.45),(-86,8,.44),(-79,9,.31),(-107,3,.7))):
        cottage(x,y,0,a,.756,(red,teal,yellow,navy,red,ivory)[i],i==1)
    for i,(x,y) in enumerate(((111,10),(116,10),(123,13),(124,21),(130,9),(131,17),(138,10),(138,16),(145,10))):
        cottage(x,path(x)+y,0,U(-.24,.32),.77 if i!=5 else 1.07,choice((red,teal,navy,yellow,ivory)) if i!=5 else ivory,i==5)
    for i,x in enumerate((189,80,91,101,114,122,131,141,152,164,179)):
        y=-U(10.13,13.73)
        p=road(x,y)
        cottage(*p[:2],land(x,y)-.57,heading(x)+.12,1.02,choice((red,teal,ivory,yellow)))
    b.finish('The winter village')
coastal_lights()

def harbour():
    timber=paint('Tarred piles','583526',.51)
    trim=paint('Moorings','1a2938',.51,.085)
    marine=paint('Outer harbour','165d63',.43,.11)
    rope=paint('Hemp','d29658',.72)
    b=Batch()
    # Lower pier, pilings and handrails.
    for i in range(41):
        simple(b,timber,(124,28+i*.524,-3.82),(3.16,.509,.324))
    for x in (122.45,125.55):
        for j in range(8):
            y=28+j*2.99
            b.lathe(trim,(x,y,-4.96),[(-1.31,.146),(2.09,.146)],n=9)
            b.lathe(snow,(x,y,-2.87),[(-.04,.151),(.045,.146),(.12,.085)],n=9)
            if j: b.tube(rope,(x,y-3,-3.07),(x,y,-3.07),.033)
        b.tube(trim,(x,29,-3.7),(x,49,-3.7),.15)
    for j in range(16):
        simple(b,timber,(124,27.15+j*.41,.328-.267*j),(2.15,.419,.192))
    b.finish('The lower pier')
    for i,(x,y,a,size) in enumerate(((117,43,.49,1),(127.8,40,1.36,.83),(141,73,.7,1.44),(55,31,1.01,.86),(17,29,.15,1.03),(-80,45,.36,1.24))):
        b=Batch()
        hull=marine if i%2 else cranberry
        def profile(z,r):
            out=[]
            for j in range(20):
                t=j*tau/20
                u=cos(t)
                out.append((r*4.39*u,r*1.58*(1-.23*u)*sin(t),z+.4*max(u,0)**2))
            return out
        b.loft(rubber,[profile(-.96,.58),profile(.28,.934)],True)
        b.loft(hull,[profile(.28,.934),profile(1.18,1)],True)
        b.loft(ivory,[profile(1.18,1),profile(1.31,1.015)],True)
        b.loft(trim,[profile(1.31,.946),profile(1.349,.943)],True)
        simple(b,ivory,(.72,0,1.923),(2.48,2.17,1.44))
        simple(b,marine,(.714,0,2.62),(2.81,2.381,.211))
        simple(b,hull,(1.24,0,3.01),(.34,.37,.82))
        for q in (-1,1):
            for j in range(3):
                simple(b,lampglass,(.007+j*.69,q*1.089,2.29),(.55,.055,.416))
                b.lathe(rubber,(-2+j*1.47,q*1.476,1.06),[(-.136,.32),(.135,.32)],1,12)
        b.tube(copper,(-1.096,0,1.16),(-1.096,0,5.628),.065)
        b.tube(trim,(-2.34,0,4.11),(.496,0,4.11),.043)
        b.tube(trim,(-3.66,0,1.303),(-1.096,0,5.362),.016)
        b.tube(trim,(3.62,0,1.613),(-1.096,0,5.362),.016)
        b.lathe(lampglass,(-1.096,0,5.628),[(0,.087),(.225,.087)])
        o=b.finish('Inshore fishing boat',(x,y,-5.26))
        o.scale=(size,)*3
        for f in range(1,577,9):
            o.location.z=-5.26+.065*sin(f*.057+i)
            o.rotation_euler=(.026*cos(f*.063+i),.018*sin(f*.071+i),a)
            key(o,f,'location','rotation_euler')
    # Jointed gulls gliding above the estuary.
    for i in range(7):
        b=Batch()
        b.lathe(ivory,(0,0,0),[(-.309,.015),(-.07,.078),(.122,.071),(.243,.038)],0,9)
        b.lathe(ochre,(.233,0,.011),[(0,.036),(.111,.002)],0,6)
        body=b.finish('Kittiwake')
        body.scale=(1.6,)*3
        for q in (-1,1):
            b=Batch()
            b.loft(white,[[(-.135,.02*q,0),(.093,.02*q,0),(.014,.02*q,.05)],[(-.121,.37*q,.132),(.081,.37*q,.132),(-.023,.37*q,.166)]],False)
            b.loft(slate,[[(-.121,.37*q,.132),(.081,.37*q,.132),(-.023,.37*q,.166)],[(-.319,.756*q,-.018),(-.269,.766*q,-.018),(-.291,.741*q,.008)]],False)
            wing=b.finish('Pinions',parent=body)
            for f in range(361,577,3):
                wing.rotation_euler.x=q*(.117+.51*sin(f*.363+i)*(.5+.5*sin(f*.071+i))**3)
                key(wing,f,'rotation_euler')
        for f in (361,432,504,576):
            t=(f-361)/215
            body.location=(95+19*t+U(-2,2)+2*i,58-66*t+U(-2,2)+2.3*i,14.3+10*t+3.2*sin(i*4.1+t*4))
            body.rotation_euler=(.169*cos(6*t+i),.076*sin(i+t*13),-1.31+.13*sin(t*6+i))
            key(body,f,'location','rotation_euler')
        change(body,'hide_render',True,False)
        for o in body.children: change(o,'hide_render',True,False)
    # The exposed edge of the headland is made of uneven columns.
    b=Batch()
    for x in (U(101,151) for _ in range(366)):
        y=7.4+.4*sin(x*.31)+.63*sin(x*.117)+24*exp(-((x-129)/24)**4)
        p=road(x,y+U(.27,4.92),-3.83)
        stone(b,p,U(.6,1.43),U(4.6,8.02))
    b.finish('Breakwater')
harbour()

car,wheels=build_car()
coach=car.children[0]
for q in (-1,1):
    beam=lamp('Through snow',(2.13,q*.625,.92),'ffb75c',1360,.097,(8,q*1.12,-.12),False,'SPOT',car)
    beam.data.spot_size=radians(42)
    beam.data.spot_blend=.79
    lamp('Filament',(2.18,q*.625,.92),'ffab41',9,.14,parent=car)
    lamp('Tail',(-2.16,q*.71,.89),'ff3212',16,.153,parent=car)
beauty=lamp('Passing softbox',(3,-4,5),'ffdab0',748,4,(0,0,1),True,parent=car)
edge=lamp('Rim',(-2,2.6,4.32),'69fadd',924,3,(0,0,1),True,parent=car)
change(edge.data,'color',color('69fadd')[:3],color('ffb96f')[:3])
change(beauty.data,'energy',748,436)
change(edge.data,'energy',924,635)
def hatch():
    b=Batch()
    dark=bpy.data.materials['Frost · Seals']
    alloy=bpy.data.materials['Frost · Alloy']
    milk=bpy.data.materials['Frost · Ivory']
    # Compact spade-style wiper and the latches at the ends of the tailgate.
    b.tube(dark,(-1.993,-.341,1.31),(-1.997,.104,1.419),.015)
    b.tube(dark,(-2.001,-.16,1.363),(-2.001,.399,1.484),.012)
    b.lathe(alloy,(-1.994,-.341,1.314),[(-.018,.029),(.018,.029)],0,14)
    b.box(dark,(-2.014,0,.921),(.041,1.12,.52),.076,3,axis=0)
    b.box(milk,(-2.031,0,.924),(.038,1.097,.491),.062,3,axis=0)
    for y in (-.456,.456):
        b.box(alloy,(-2.069,y,1.024),(.043,.113,.052),.017)
    b.box(dark,(-2.061,0,.955),(.042,.261,.071),.019)
    b.box(alloy,(-2.088,0,.971),(.031,.234,.032),.012)
    for x in (-1.31,1.31):
        for q in (1,-1):
            b.lathe(dark,(x,.864*q,.469),[(-.052,.38),(.052,.38)],1,40)
    b.finish('Tailgate fittings',parent=coach)
hatch()

def road_effects():
    # Gradient contact shadows tied to tyre positions.
    mat=paint('Contact','020813',1)
    mat.surface_render_method='BLENDED'
    g=Graph(mat)
    a=g.make('VertexColor',-420)
    a.layer_name='Light'
    g.link(a.outputs[1],g.p.inputs['Alpha'])
    g.p.inputs['Specular IOR Level'].default_value=.01
    b=Batch()
    cc=[]
    def pool(p,l,w,amt):
        x,y,z=p
        for j,(r,t) in enumerate(((.07,1),(.25,.89),(.53,.65),(.72,.29),(.928,.043),(1,0))):
            first=len(b.v)
            for i in range(24):
                a=tau*i/24
                b.v.append((x+cos(a)*l*r,y+sin(a)*w*r,z))
                cc.append((.02,.02,.02,t*amt))
                if j:
                    k=first+i
                    h=first+(i+1)%24
                    b.face(mat,(k-24,k,h,h-24))
            if j==0: b.face(mat,tuple(range(first,first+24)))
    pool((0,0,.017),2.67,1.27,.79)
    for w in wheels:
        x,y=w.location[:2]
        pool((x,y,.019),.612,.371,.976)
    colorize(b,'Contact patches',cc,car)
    # Polarised glass with sky and dashboard reflected across its top edge.
    g=Graph(bpy.data.materials['Frost · Polarised'])
    v=g.make('TexCoord',-1420).outputs['Object']
    h=g.vec('DOT_PRODUCT',v,(.062,-.028,1),-1230)
    t=g.math('SUBTRACT',h,1.054,-930)
    c=g.ramp(t,[(.05,'0a111f'),(.397,'122332'),(.536,'1e3e56'),(.63,'326073'),(.698,'69919b'),(.729,'388394'),(.82,'245879')])
    g.link(c,g.p.inputs['Base Color'])
    g.link(c,g.p.inputs['Emission Color'])
    g.p.inputs['Emission Strength'].default_value=.149
    g.p.inputs['Metallic'].default_value=.21
    # Two soft headlight shafts and a short wake of kicked-up powder.
    m,em=halo('Light cones','ffca51',1,True)
    fade(em.inputs[1],1,.12)
    b=Batch()
    cc=[]
    for q in (-1,1):
        for k in range(23):
            for j in range(14):
                t=j/13
                start=len(b.v)
                for i in range(23):
                    a=tau*i/23
                    r=(.132+.78*t)*(.19+.048*k)
                    b.v.append((2.09+t*5.8,q*(.625+t*.18)+cos(a)*r,.92-.95*t+sin(a)*r))
                    h=(1-t)**3*.009*(1-k/23)**.71
                    cc.append((h,h*.61,h*.24,1))
                    if j:
                        l=start+i
                        n=start+(i+1)%23
                        b.face(m,(l-23,n-23,n,l))
    colorize(b,'Lamps • scattering',cc,car)
    m,em=halo('Snow dust','c3efff',1,True)
    b=Batch(); cc=[]
    for q in (-1,1):
        for i in range(270):
            t=U(.03,1)**1.58
            p=V((-1.54-t*3.1,q*(.874+U(-.23,.13)+U(.14,.71)*t),.048+U(0,.24)*t**.53))
            h=(1-t)*U(.017,.08)
            r=U(.025,.093)*(1+t)
            start=len(b.v)
            b.v.append(p)
            cc.append((.46*h,.81*h,h,1))
            for j in range(8):
                a=tau*j/8
                b.v.append(p+V((r*cos(a),.32*r*cos(a),.51*r*sin(a))))
                cc.append((0,0,0,1))
                b.face(m,(start,start+1+j,start+1+(j+1)%8))
    wake=colorize(b,'Powder • slipstream',cc,car)
    for f in range(1,577,2):
        wake.scale=(1+.041*sin(f*.76),1+.028*sin(f*.39),1+.163*cos(f*.78))
        key(wake,f,'scale')
road_effects()

# The passenger seat is a separate macro set in the same file.
cab_scale=.43
cab_pos=V((0,690,14))
def cabin():
    rng=Random(1845)
    U=rng.uniform
    root=new('Passenger seat',loc=cab_pos)
    root.scale=(cab_scale,)*3
    dinner=new('Midnight picnic',parent=root)
    chalk=paint('Pressed pulp','fff4dc',.49)
    grain(chalk,72,.003,.21)
    red=paint('Vermilion print','da2518',.43,.02)
    gold=paint('Warm foil','f7b151',.27,.62)
    cup=paint('Dip bowl','0e5056',.26,.13,0,.46)
    bone=paint('Bone','f6c680',.45)
    batter=paint('Fried crust','ca660f',.47,.03,0,.119)
    crumbs=paint('Rice flour','ed812a',.43,.012,0,.075)
    toast=paint('Roast valleys','8a360d',.64)
    for m,c0,c1 in ((batter,'772608','e98717'),(crumbs,'903208','ffa820'),(toast,'45190a','ae430e')):
        g,n=grain(m,13,.024,.51,(c0,c1))
        fine=g.noise(g.nodes['Texture Coordinate'].outputs['Object'],91,4,.63,-910,-430)
        g.bump(g.mix(n,fine,.43,x=-591,y=-442),.014,.56)
    ketchup=paint('Paprika dip','c5250a',.19,0,0,.51)
    b=Batch()
    # Rolled rim and base, contiguous tapered paper gores.
    b.lathe(chalk,(0,0,0),[(.01,.553),(.028,.579),(.091,.579),(.106,.57)],n=96)
    b.lathe(chalk,(0,0,0),[(1.001,.759),(1.02,.801),(1.047,.819),(1.069,.815),(1.087,.796),(1.088,.771),(1.058,.752)],n=120,caps=False)
    b.lathe(toast,(0,0,0),[(.864,.718),(.944,.742)],n=96)
    b.lathe(gold,(0,0,0),[(.113,.577),(.137,.582)],n=96,caps=False)
    b.lathe(gold,(0,0,0),[(.968,.763),(.989,.769)],n=96,caps=False)
    for j in range(18):
        for k in range(9):
            a=(j+k/9)*tau/18
            h=len(b.v)
            for u in (a,a+tau/162):
                for z,r in ((.074,.565),(1.039,.776)):
                    b.v.append((r*cos(u),r*sin(u),z))
            b.face(red if j%2 else chalk,(h,h+2,h+3,h+1),True)
    # Embossed star compass with a warm brass edge.
    dial=Batch()
    for m,p,r in ((gold,.004,.205),(cup,-.011,.184),(gold,-.023,.033)):
        dial.lathe(m,(0,p,0),[(-.008,r),(.008,r)],1,64)
    for i in range(8):
        a=i*tau/8
        u=V((cos(a),0,sin(a)))
        v=V((-sin(a),0,cos(a)))
        c=V((0,-.022,0))
        h=len(dial.v)
        dial.v.extend([c+u*(.16 if i%2==0 else .107),c+u*.055+v*.023,c,c+u*.055-v*.023])
        dial.face(chalk if i%2==0 else gold,(h,h+1,h+2,h+3))
    o=dial.finish('Compass • stamped foil',(0,-.68,.559),dinner)
    o.rotation_euler.x=.216
    b.finish('Rolled paper',parent=dinner)
    b=Batch()
    def ellipsoid(mat,p,r,n=14):
        rings=[]
        for i in range(9):
            u=(i/8-.5)*3.07
            rings.append([p+V((cos(u)*r[0]*cos(t*tau/n),cos(u)*r[1]*sin(t*tau/n),sin(u)*r[2])) for t in range(n)])
        b.loft(mat,rings)
    def piece(p,r,ang,drum):
        mat=Euler(ang).to_matrix()
        def local(q): return V(p)+mat@V(q)
        def shell(t,a):
            u=cos(t); v=sin(t)
            d=1-.25*v if drum else 1
            q=V((r[0]*u*cos(a)*d,r[1]*u*sin(a)*d,r[2]*v))
            n=hill(6*q.x+2.1,6*q.y,7*q.z)
            f=hill(19*q.x,19*q.y+2.9,20*q.z+2)
            q*=1+.142*n+.071*f+.029*sin(7*a+4*t)
            return local(q)
        b.loft(batter,[[shell((i/28-.5)*3.086,j*tau/53) for j in range(53)] for i in range(29)])
        if drum:
            p1=local((0,0,r[2]*.73))
            p2=local((.021,0,r[2]+.18))
            b.tube(bone,p1,p2,.056,16)
            for q in (-1,1):
                ellipsoid(bone,local((.021+q*.046,0,r[2]+.177)),(.062,.061,.076))
        # Crisp ridges in three scales, with uneven broken edges and exposed valleys.
        for k in range(758 if drum else 489):
            t=atan2((a:=U(-.997,.997)),sqrt(1-a*a))
            a=U(0,tau)
            c=shell(t,a)
            normal=mat@V((cos(t)*cos(a),cos(t)*sin(a),sin(t)))
            u=normal.orthogonal().normalized()
            v=normal.cross(u)
            length=U(.007,.032)*(1.19 if drum else .93)
            width=length*U(.48,1.29)
            height=length*U(.31,1.22)
            tilt=U(-.35,.35)
            off=U(0,tau)
            shape=[]
            for j in range(5):
                theta=j*tau/5+off+U(-.19,.19)
                shape.append(U(.54,1.35)*(u*length*cos(theta)+v*width*sin(theta)))
            rows=[[c+pt*w+normal*(height*h+tilt*pt.dot(u)+.23*pt.dot(v)*cos(a+h)) for pt in shape] for w,h in ((.79,-.45),(1,.31),(.51,1))]
            b.loft(rng.choice((batter,batter,batter,crumbs,crumbs,toast)),rows,False)
    piece((-.382,.146,1.319),(.312,.308,.462),(.173,-.605,.14),True)
    piece((.383,.158,1.367),(.279,.283,.414),(-.186,.568,.21),True)
    piece((0,.265,1.244),(.256,.241,.302),(.1,-.1,0),False)
    piece((-.395,-.307,1.132),(.245,.207,.241),(.125,.23,.19),False)
    piece((.382,-.274,1.167),(.279,.246,.259),(.11,-.38,.07),False)
    piece((.023,-.339,1.223),(.219,.236,.311),(.22,.61,-.26),False)
    b.finish('Buttermilk crunch',parent=dinner)
    b=Batch()
    # Folded napkin and two packets tucked beside a ceramic sauce cup.
    for i in range(4):
        b.box(chalk,(-.65,-.09,-.013+.013*i),(1.65,1.33,.014),.024,2,(0,0,.13+i*.009))
    b.lathe(cup,(-1.031,-.47,.05),[(0,.203),(.037,.226),(.213,.271),(.245,.263),(.255,.233)],n=48)
    b.lathe(ketchup,(-1.031,-.47,.05),[(.254,.227),(.261,.216),(.263,.134),(.286,.089),(.298,.055),(.309,.016)],n=48)
    for i in range(11):
        b.box(rng.choice((crumbs,toast,batter)),(-U(.715,1.37),U(-.79,.41),.053),(.028,.021,.023),.005,1,(0,0,U(0,tau)))
    b.finish('Paprika dip and napkins',parent=dinner)
    upholstery=paint('Midnight leather','133b49',.46,.09,0,.11)
    thread=paint('Hand stitching','d9a56f',.52)
    grain(upholstery,31,.004,.24,('0a2532','1a3a44'))
    leather=paint('Walnut piping','622515',.32,.14,0,.29)
    paintwork=paint('Cabin lacquer','a32d19',.29,.21,0,.32)
    belt=paint('Webbing','1e2028',.54)
    grain(belt,43,.006,.28,('0c131b','262732'),(1,4,1))
    b=Batch()
    b.box(upholstery,(0,-.31,-.286),(4.48,3.49,.547),.27,5)
    for i in range(11):
        b.box(upholstery,(-1.91+i*.382,-.397,-.129),(.389,3.12,.222),.102,3)
    for x in (-2.092,2.092):
        b.box(leather,(x,-.271,.003),(.426,3.361,.478),.193,3)
    b.box(upholstery,(0,1.315,.215),(5.82,.558,1.417),.218,5)
    b.box(leather,(0,1.307,.949),(5.942,.57,.157),.072,3)
    b.box(paintwork,(0,1.49,1.108),(5.975,.234,.249),.088,3)
    b.box(rubber,(0,1.493,1.235),(5.923,.196,.063),.026,2)
    b.box(rubber,(-1.792,1.507,2.644),(.318,.29,3),.09,4,(0,.199,0))
    b.box(paintwork,(-1.967,1.467,2.644),(.214,.216,3),.077,3,(0,.199,0))
    b.box(rubber,(-1.459,1.01,.631),(.931,.129,.251),.081,3)
    b.box(ivory,(-1.448,.927,.674),(.714,.089,.093),.037,3)
    for i in range(63):
        b.tube(thread,(-2.683+i*.084,1.026,.949),(-2.633+i*.084,1.026,.949),.006,6)
    b.box(upholstery,(1.816,.278,1.295),(.633,2.41,3.259),.286,4,(0,.16,0))
    for i in range(6):
        b.box(upholstery,(1.516,.278,.213+i*.436),(.287,2.25,.469),.141,3,(0,.16,0))
    b.box(belt,(1.326,-.978,1.94),(.222,.051,3.879),.024,2,(0,.248,0))
    b.box(rubber,(.981,-.952,.375),(.313,.129,.43),.059,3,(0,.19,0))
    b.box(cranberry,(.998,-1.019,.441),(.214,.059,.181),.029,3,(0,.19,0))
    b.box(gold,(.975,-1.021,.279),(.179,.037,.037),.009,2,(0,.19,0))
    b.finish('Cabin • midnight teal',parent=root)
    # Outside the side glass. Two rows of defocused lights moving at different depths.
    far=paint('Blue hour','0b3152',.84,0,.49)
    city=paint('Harbour lights','ff962c',.21,.07,5)
    green=paint('Arctic light','65ead7',.24,.02,2)
    b=Batch()
    simple(b,far,(0,27,4),(67,.38,24))
    b.finish('Night beyond the glass',parent=root)
    for j in range(2):
        b=Batch()
        for i in range(75):
            x=i*.772-25
            y=U(6,9) if j==0 else U(12,16)
            z=U(1.56,3.3) if not j else U(1.42,5.69)
            r=U(.045,.145)
            b.lathe(rng.choice((lampglass,city,city,green,green,signal)),(x,y,z),[(-.033,r),(.033,r)],1,12)
        o=b.finish('Fishing boats • bokeh',parent=root)
        for f,x in ((193,-7.4),(288,6.4)):
            o.location.x=x
            key(o,f,'location')
    def softbox(name,p,c,w,r,target):
        return lamp(name,p,c,w*cab_scale**2,r*cab_scale,target,True,parent=root)
    softbox('Map lamp',(-1.86,-1.97,3.29),'ffd088',150,1.63,(0,0,1.16))
    softbox('Dome',(1.206,-.791,3.245),'fff2bd',41,1.03,(0,0,1.06))
    softbox('Blue rim',(1.16,.991,2.604),'98edff',87,1.25,(0,0,.96))
    sweep=softbox('Passing light',(-2.72,-.106,2.59),'ffac52',89,1.22,(0,0,1.22))
    for f in range(193,289):
        t=(f-193)/95
        sweep.data.energy=(23+114*sin(2*pi*t)**8)*cab_scale**2
        key(sweep.data,f,'energy')
        dinner.rotation_euler.z=.027*sin(t*7)-.046
        dinner.location.z=.004+.004*sin(t*26)
        key(dinner,f,'rotation_euler','location')
    m,em=halo('Steam','fff3cd',1,True)
    for i in range(4):
        b=Batch(); cc=[]
        for j in range(32):
            t=j/31
            x=(i-1.5)*.199+.062*sin(6*t+1.77*i)+.062*cos(12*t+.87*i)
            z=1.388+.078*(i%2)+.97*t
            for k in range(9):
                u=(k-4)/4
                b.v.append((x+u*(.036+.141*t),-.014,z))
                h=(1-abs(u))**1.72*(1-t)**1.22*(.53+.47*sin(i+7*t))*.283
                cc.append((h,h*.89,h*.78,1))
                l=len(b.v)-1
                if j and k: b.face(m,(l-10,l-9,l,l-1))
        steam=colorize(b,'Puffs • steam',cc,dinner)
        for f in range(193,289,3):
            t=(f-193)/95
            steam.location.z=.09*sin(t*12+i)
            steam.location.x=.092*sin(t*9+i*3)
            steam.rotation_euler.z=.78*sin(6*t+i)
            key(steam,f,'location','rotation_euler')
cabin()

def staging(f):
    if f<=96:
        t=(f-1)/95
        d=V((mix(22,7.6,t),mix(-8.6,-4.15,t),mix(4.3,1.58,t)))
        target=V((0,mix(-2.57,-.43,t),mix(3.74,1.13,t)))
        return d,target,32+t*4,1.45,0
    if f<=192:
        t=(f-97)/95
        t+=.869*t**5*(1-t)
        u=t**1.41
        d=V((mix(5.36,.16,u),mix(-2.22,-3.77,smooth(t*1.53))+2.23*smooth((t-.65)/.35),.62+.387*t+.184*sin(t*pi)))
        target=V((mix(.56,.064,t),-.33-.55*t*t,.905-.061*t))
        return d,target,34-8*t,1.73,-.21*(1-t)
    if f<=288:
        t=(f-193)/95
        eye=V((mix(.58,-.897,t),mix(-5.51,-3.27,t),mix(1.513,2.328,t)))
        target=V((mix(-.221,-.055,t),-.04,.951+.41*t))
        return eye*cab_scale,target*cab_scale,46,1.31+.62*t,-.118-.063*t
    if f<=360:
        t=(f-289)/71
        d=V((2.6-6.9*t,-5.56+.77*t,2.43-1.24*t))
        target=V((.51,-.24,1.04))
        return d,target,34,1.83,-.54
    t=(f-361)/215
    u=t*t*(2-t)
    d=V((-7.81-89*u,-1.25-15*u,2.2+27*u))
    target=V((21*u,1.50+11*u,1.42+12.4*u))
    return d,target,34-3*u,1.52+.64*t,0

def animate():
    length=0; pos=None
    for f in range(1,577):
        if f<=288: x=-80+min(f-1,192)*.411
        else: x=2+(f-289)*.416
        p=V(road(x,-1.65))
        length+=(p-pos).length if pos else 0
        pos=p
        a=heading(x)
        car.location=p
        car.rotation_euler.z=a
        key(car,f,'location','rotation_euler')
        for wheel in wheels:
            wheel.rotation_euler.y=length/.40
            key(wheel,f,'rotation_euler')
        coach.location.z=.007*sin(f*.37)+.003*sin(f*.61)
        coach.rotation_euler.y=.003*sin(f*.24)
        key(coach,f,'location','rotation_euler')
        eye,look,fl,aperture,focus=staging(f)
        rot=Euler((0,0,a*(1-smooth((f-361)/69)))).to_matrix()
        for boundary in (96,192,288,360):
            if f in (boundary-1,boundary,boundary+1,boundary+2):
                rr.motion_blur_shutter=0 if f in (boundary,boundary+1) else .27
                key(rr,f,'motion_blur_shutter')
        if 193<=f<=288:
            p=cab_pos
            rot=Euler((0,0,0)).to_matrix()
        cam.location=p+rot@eye
        cam.rotation_quaternion=(rot@(look-eye)).to_track_quat('-Z','Y')
        lens.lens=fl
        lens.dof.focus_distance=(eye-look).length+focus
        lens.dof.aperture_fstop=aperture
        key(cam,f,'location','rotation_quaternion')
        key(lens,f,'lens')
        key(lens.dof,f,'focus_distance','aperture_fstop')
animate()
tree=bpy.data.node_groups.new('Glow • halation','CompositorNodeTree')
scene.compositing_node_group=tree
tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layers=tree.nodes.new('CompositorNodeRLayers')
layers.location=(-400,0)
glare=tree.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value='Fog Glow'
glare.inputs['Size'].default_value=.59
glare.inputs['Threshold'].default_value=.91
glare.inputs['Strength'].default_value=.84
out=tree.nodes.new('NodeGroupOutput')
out.location=(330,0)
tree.links.new(layers.outputs['Image'],glare.inputs['Image'])
tree.links.new(glare.outputs['Image'],out.inputs[0])
scene.frame_set(1)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                space.params.directory=b' '*256
                space.params.directory=b'//'
            if space.type=='VIEW_3D':
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
if not args.preview or args.save:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(work/'shot.blend'),compress=True)
if args.preview:
    rr.resolution_percentage=args.scale
    ee.taa_render_samples=args.samples
    for f in args.preview:
        scene.frame_set(f)
        rr.filepath=str(work/f'preview_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
