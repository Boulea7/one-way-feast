"""The last metres • three wind-up road models for the Iceland insert."""
import argparse
from cmath import exp, phase
from math import cos, sin, pi, radians, tau, sqrt
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

here = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(here), str(here.parent / "frostcar")]
from roads import Plate
from vehicle import Batch, build_car, new, paint

parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--scale", type=int, default=33)
parser.add_argument("--samples", type=int, default=6)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
work = args.directory.resolve()
assert bpy.app.background and not bpy.data.filepath and "--factory-startup" in sys.argv
work.mkdir(parents=True, exist_ok=True)
sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = "Last metres • Watchmaker"
s.render.engine = "BLENDER_EEVEE"
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 3840, 2160, 100
s.render.fps, s.frame_start, s.frame_end = 24, 1, 384
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.color_depth = "8"
s.render.image_settings.compression = 12
s.render.filepath = "//frames/shot_####"
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.render.use_motion_blur = True
s.render.motion_blur_shutter = .23
s.eevee.taa_render_samples = 16
s.eevee.shadow_ray_count = 3
s.eevee.shadow_pool_size = '1024'
s.eevee.use_fast_gi = True
s.eevee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
s.eevee.fast_gi_distance = .6
s.eevee.fast_gi_ray_count = 2
s.world = bpy.data.worlds.new("Dusk")
s.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.024,.048,.099,1)
rng = random.Random(1288)
uniform = rng.uniform


def mat(name, color, rough=.39, metal=0, emit=0, coat=0, grain=0):
    m = paint("Dial • "+name, color, rough, metal, emit, coat)
    if grain:
        nt = m.node_tree
        co = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = grain
        n.inputs["Detail"].default_value = 2
        nt.links.new(co.outputs['Object'], n.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .18
        bump.inputs["Distance"].default_value = .13/grain
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"],nt.nodes.get("Principled BSDF").inputs["Normal"])
    return m


case = mat("Midnight", "0b2034", .32, .24, coat=.28, grain=6)
teal = mat("Petrol", "0c535b", .29, .25, coat=.34)
steel = mat("Rhodium", "546c7a", .31,.77)
gold = mat("Gold", "ffc272", .26,.78)
bronze = mat("Copper", "b56537", .3,.77)
snow = mat("Frost", "b9dfed", .65, grain=24)
cream = mat("Sugar", "fff7e7", .52, grain=36)
ice = mat("Sea ice", "5ab7c9", .37,.12)
asphalt = mat("Tarmac", "1b3046", .5, grain=46)
kerb = mat("Kerb", "44667b", .43)
milk = mat("Milk", "fff0d2", .36,.08)
red = mat("Poppy", "eb4324", .31,.12,coat=.47)
leaf = mat("Jade", "165857", .56)
bark = mat("Cedar", "954527", .45, grain=20)
pastry = mat("Crust", "ea7720", .47, grain=43)
crumb = mat("Crumbs", "ffb443", .5)
warm = mat("Window", "ff932d", .24,.05,1.84)
light = mat("Bulb", "ffc577", .22,.03,6.3)
mint = mat("Mint", "34ffd4", .31,0,1.61)
amber = mat("Amber", "ff990d", .31,0,1.92)
rose = mat("Rose", "ff2c24", .23,0,1.57)


def pt(p,z):
    return (p.real,p.imag,z)


def disc(b,m,p,z,r,h,n=48):
    b.lathe(m,pt(p,z),[(0,r),(h,r)],n=n)


def donut(b,m,p,z,r,w,n=72,h=None):
    b.lathe(m,pt(p,z),[(sin(i*tau/8)*(h or w),r+w*cos(i*tau/8))
                       for i in range(9)],n=n,caps=False)


def orb(b,m,p,r,rx=None,n=12):
    b.lathe(m,p,[(sin(i*pi/10)*(rx or r),r*max(.002,cos(i*pi/10))) for i in range(-5,6)],n=n)


def bar(b,m,a,c,z,w,h,r=.006):
    b.box(m,pt((a+c)/2,z),(abs(a-c),w,h),r,1,(0,0,phase(c-a)))


def light_at(name, pos, power, size, tint, target=None, parent=None, shade=False):
    l = bpy.data.lights.new(name,"AREA" if target else "POINT")
    l.energy, l.color, l.use_shadow = power,tint,shade
    o = new(name,l,pos,parent)
    if target:
        l.shape="DISK"
        l.size=size
        o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    else:
        l.shadow_soft_size=size
    return o


def key(o,f,*names):
    for name in names:
        o.keyframe_insert(data_path=name,frame=f)


def set_size(o,frames):
    for f,k in frames:
        o.scale=(k,k,k)
        key(o,f,"scale")


def dial(x,y):
    b = Batch()
    b.lathe(case,(x,y,0),[(-1.88,4.87),(-1.83,5.07),(-1.74,5.14),(-1.3,5.14),
             (-1.15,5.03),(-1.12,4.93)],n=192)
    for r,z,w,m in [(5.12,-1.7,.05,gold),(5.123,-1.37,.045,bronze),(4.95,-1.1,.05,gold),
                    (4.86,-1.19,.09,steel)]:
        donut(b,m,complex(x,y),z,r,w,192)
    b.finish("Instrument • housing")
    b=Batch()
    b.lathe(teal,(0,0,0),[(-1.6,4.76),(-.64,4.76),(-.46,4.84),(-.29,4.84),
                          (-.23,4.78),(-.19,4.68)],n=192)
    for r,z,w,m in [(4.77,-.84,.044,bronze),(4.75,-.74,.035,gold),(4.85,-.46,.04,bronze),
                    (4.8,-.25,.055,gold),(4.38,-.172,.042,gold),(4.32,-.15,.022,steel)]:
        donut(b,m,0j,z,r,w,192)
    for j in range(120):
        u=exp(1j*tau*j/120)
        bar(b,bronze,4.73*u,4.815*u,-.963,.105,.64,.012)
        if j%10==0:
            disc(b,case,u*4.57,-.19,.122,.024,20)
            disc(b,gold,u*4.57,-.17,.097,.038,20)
            bar(b,bronze,u*(4.5-.023j),u*(4.64+.023j),-.131,.024,.008)
        else:
            bar(b,gold if j%5==0 else bronze,u*(4.45 if j%5==0 else 4.52),u*4.69,-.178,.037,.02)
    b.lathe(ice,(0,0,0),[(-.19,4.31),(-.07,4.31),(-.04,4.26)],n=192)
    b.lathe(snow,(0,0,0),[(-.09,4.27),(-.03,4.25),(0,4.2)],n=192)
    return b




def clockwork(x,y,side):
    b=Batch()
    for i in range(20):
        u=exp(1j*tau*i/20)
        bar(b,bronze,u*.715,u*.947,0,.124,.161,.022)
        bar(b,gold,u*.797,u*.937,.082,.111,.023)
    for r,w,m in [(.746,.088,bronze),(.711,.023,gold),(.789,.021,gold),(.329,.031,gold)]:
        donut(b,m,0j,.048,r,w,96)
    for i in range(5):
        u=exp(1j*tau*i/5)
        bar(b,bronze,u*.145,u*.704,0,.178,.147,.02)
        bar(b,gold,u*.147,u*.699,.083,.161,.027)
    disc(b,teal,0j,-.113,.316,.239)
    disc(b,bronze,0j,.119,.194,.106)
    disc(b,gold,0j,.221,.141,.051)
    bar(b,case,-.09,.09,.274,.053,.009)
    o=b.finish("Chronometer • pinion",(x,y,-1.514))
    for f in range(1,385):
        o.rotation_euler.z=side*(.004*f+ease(f,68,126)*4.6+ease(f,146,211)*2.5+ease(f,273,305)*3)
        key(o,f,"rotation_euler")
    b=Batch()
    disc(b,case,0j,-.04,1.019,.116)
    donut(b,steel,0j,.073,1.018,.036)
    b.finish("Chronometer • socket",(x,y,-1.879))


def compare_points(plate,parent):
    for p,m,frames in [(plate.street,amber,[(1,1),(14,1),(25,.0001)]),
                       (plate.near,mint,[(31,.0001),(46,1),(66,1),(79,.0001)])]:
        u=(p-plate.store)/abs(p-plate.store)
        for j in range(8,36):
            q=plate.store+u*j*.148
            if abs(q-plate.store)>abs(p-plate.store)-.42:
                break
            b=Batch()
            disc(b,teal,0j,0,.061,.016,16)
            disc(b,m,0j,.015,.039,.019,16)
            o=b.finish("Comparison • dotted ruler",pt(q,.092),parent)
            set_size(o,frames)


def chevrons(plate,parent):
    a,b=plate.cut
    d=(b-a)/abs(b-a)
    for i in range(3):
        shape=Batch()
        for sign in (-1,1):
            bar(shape,case,-.043+sign*.069j,.041,0,.054,.018)
        ob=shape.finish("D • direction",pt(a+d*(.303+.287*i),.092),parent)
        set_size(ob,[(215,.0001),(228,1),(265,1),(275,.0001),(286,.0001),
                     (299,1),(329,1),(345,.0001)])
        for f,angle in [(1,0),(275,0),(286,pi),(384,pi)]:
            ob.rotation_euler.z=phase(d)+angle
            key(ob,f,"rotation_euler")


def drifts(b,p,scale):
    for i in range(6):
        q=p+scale*exp(1j*uniform(0,tau))*uniform(0,.132)
        orb(b,cream if i%3==0 else snow,pt(q,.002),
            scale*uniform(.078,.169),scale*uniform(.042,.132))


def facade(b):
    # Porcelain snow clumps along the ridge, strings of tiny brass lights.
    for i in range(-7,8):
        r=uniform(.039,.124)
        orb(b,cream,(.17*i,-.817,1.278),r,.055)
    for sign in [-1,1]:
        x=sign*1.427
        b.loft(bark,[[(x,sign*y,z) for y,z in [(-.818,1.19),(.818,1.19),(0,1.736)]]
                     for x in (1.243*sign,1.388*sign)],False)
        b.lathe(warm,(x,0,1.381),[(-.013,.129),(.013,.129)],axis=0,n=24)
        b.lathe(gold,(x,0,1.381),[(-.018,.134),(.018,.134)],axis=0,n=24,caps=False)
        b.box(teal,(x,0,1.381),(.049,.263,.018))
        b.box(teal,(x,0,1.381),(.049,.018,.263))
        for j in [-1,1]:
            b.tube(gold,(x,0,1.744),(x,j*.826,1.217),.018)
        for i in range(8):
            orb(b,light,(sign*1.34,(i-3.5)*.16,.972),.023,n=8)
        for j in range(2):
            xx=sign*(j+1)*.475
            b.box(bark,(xx,-.76,.393),(.403,.024,.03))
            b.box(bronze,(xx,-.768,.452),(.111,.019,.093),.008)
            for angle in [-.049,0,.049]:
                b.tube(leaf,(xx,-.771,.491),(xx+angle,-.771,.586-abs(angle)),.026)
        b.box(gold,(sign*.047,-.791,.396),(.021,.021,.129))


def food(b):
    # Fluted enamel bucket and three individually breaded pieces.
    b.lathe(milk,(0,0,0),[(0,.307),(.04,.329),(.54,.43)],n=72)
    for j in range(0,16,2):
        b.loft(red,[[(cos(tau*(j+i/5)/16)*r,sin(tau*(j+i/5)/16)*r,z)
                    for i in range(6)] for z,r in [(.04,.331),(.54,.432)]],caps=False)
    for r,z in [(.32,.037),(.434,.54)]:
        donut(b,milk,0j,z,r,.027,64)
    for j in range(3):
        u=exp(1j*(j*tau/3+.32))
        base=u*.202
        z=.631+j*.031
        a=Vector(pt(base,z))
        p=Vector(pt(u*.39,z+.34))
        b.tube(milk,a,p,.05)
        for d in (-.05,.05):
            orb(b,milk,p+Vector(pt(1j*d*u,0)),.065)
        orb(b,pastry,a,.211,.232)
        for i in range(57):
            v=uniform(-.66,1)
            q=base+exp(1j*uniform(0,tau))*.20*sqrt(1-v*v)
            orb(b,crumb if i%4==0 else pastry,pt(q,z+.217*v),uniform(.023,.053),n=6)


def diner(p,parent,scale):
    b=Batch()
    box=b.box
    box(teal,(0,0,.095),(2.78,1.58,.19),.08)
    box(bark,(0,0,.646),(2.56,1.31,1.04),.04)
    for j in range(27):
        x=(j-13)*.094
        box(bronze,(x,-.664,.61),(.017,.017,.89),.005,1)
    for j in (-2,-1,0,1,2):
        x=j*.475
        h=.62 if j else .82
        z=.89-h*.5
        box(teal,(x,-.688,z),(.466,.067,h+.05),.02)
        box(warm,(x,-.728,z),(.394,.024,h-.042),.016)
        box(gold,(x,-.749,z+.117),(.421,.024,.033))
        box(bronze,(x,-.754,z),(.022,.022,h))
        box(cream,(x,-.762,z-h*.5),(.495,.129,.044),.02)
    for d in (-1,1):
        for j in (-1,0,1):
            box(teal,(1.282*d,j*.394,.56),(.07,.37,.67))
            box(warm,(1.32*d,j*.394,.56),(.017,.33,.596))
            box(gold,(1.34*d,j*.394,.678),(.01,.351,.027))
        box(red,(1.267*d,-.691,.592),(.087,.117,.989),.03)
        for z in (.18,.99):
            box(gold,(1.267*d,-.691,z),(.12,.138,.075))
    for j in range(-8,9):
        m=red if j%2==0 else milk
        box(m,(j*.148,-.831,.994),(.149,.392,.053),.019,ang=(.29,0,0))
        box(m,(j*.148,-1.01,.893),(.149,.063,.128),.032,axis=1)
    for j in range(-8,9):
        orb(b,light,(j*.148,-1.024,.814),.022,n=8)
    box(teal,(0,0,1.12),(2.86,1.62,.166),.072)
    box(gold,(0,0,1.126),(2.88,1.64,.044),.02)
    for sign in (-1,1):
        angle=(-sign*.573,0,0)
        box(teal,(0,.408*sign,1.43),(2.85,1.061,.12),.05,ang=angle)
        for j in range(-8,9):
            box(ice,(.159*j,.423*sign,1.488),(.024,1.04,.029),.01,ang=angle)
        box(cream,(0,.423*sign,1.523),(2.842,1.055,.102),.05,3,ang=angle)
    b.tube(red,(-1.47,0,1.789),(1.47,0,1.789),.068,n=16)
    box(bronze,(.978,.195,1.796),(.302,.292,.69),.026)
    for z in [1.92,2.13]:
        box(case,(.978,.195,z),(.376,.358,.084),.02)
    box(cream,(.978,.195,2.19),(.39,.372,.073),.036)
    disc(b,teal,0j,1.672,.481,.194)
    donut(b,gold,0j,1.84,.466,.042)
    facade(b)
    diner=b.finish("Diner • cedar & snow",pt(p,0),parent)
    diner.scale=(scale,)*3
    b=Batch()
    food(b)
    b.finish("Diner • supper",(0,0,1.854),diner)
    light_at("Diner • porch",(0,-.95,.52),31,.45,(1,.309,.059),parent=diner)
    light_at("Diner • bucket",(-.63,-.582,2.76),13,.33,(1,.58,.221),parent=diner)
    return diner


def roads(b,plate,width):
    pairs=plate.roads+plate.links+[plate.cut]
    for z,w,m in [(.009,width+.09,kerb),(.02,width,asphalt)]:
        for p,q in pairs:
            bar(b,m,p,q,z,w,.013,.003)
        for p in set(sum(pairs,())):
            disc(b,m,p,z-.006,w*.499,.013,24)
    for p,q in pairs:
        n=max(1,round(abs(q-p)/(.64*width)))
        for j in range(n):
            a=p+(q-p)*(j+.22)/n
            c=p+(q-p)*(j+.69)/n
            bar(b,snow,a,c,.03,.022,.005,.002)


def parking(b,loc,n,w,h,angle=0,parked=()):
    d=exp(1j*angle)
    bar(b,kerb,loc-w*n*d/2,loc+w*n*d/2,.004,h,.022)
    for j in range(n+1):
        p=loc+(j-n/2)*w*d
        bar(b,cream,p-d*.46j*h,p+d*.46j*h,.018,.022,.007)
        if j==n:
            break
        p+=w*d*.5
        bar(b,cream,p+d*(.41j*h-.35*w),p+d*(.41j*h+.35*w),.021,.042,.037)
        if j in parked:
            for m,z,r,x,y in [(teal,.19,.16,.907,.90),(asphalt,.345,.14,.801,.62),(cream,.45,.109,.75,.49)]:
                b.box(m,pt(p,z*w),(.83*w*x,.88*h*y,.286*w),r*w,2,(0,0,angle))
            for k in (-1,1):
                orb(b,milk,pt(p+d*(k*w*.206-.383j*h),.229*w),w*.061,n=6)


def spruce(b,p,h):
    disc(b,bark,p,0,.064*h,.376*h,8)
    for z,r in [(.184,.278),(.37,.251),(.58,.193)]:
        b.lathe(leaf,pt(p,z*h),[(0,r*h),(.064*h,r*h),(.40*h,.016*h)],n=10,s=False)
        b.lathe(cream,pt(p,z*h),[(.098*h,r*.96*h),(.127*h,r*.962*h),(.445*h,.015*h)],n=10,s=False)
    orb(b,snow,pt(p,.019),.267*h,.113*h)


def arrange(b,plate,parent,width):
    def free(p,h):
        for a,q in plate.roads+plate.links+[plate.cut]:
            t=clamp(((p-a)/(q-a)).real)
            if abs(a+(q-a)*t-p)<width*.5+.092+h*.27:
                return False
        return True
    k=plate.letter
    if k=="D":
        parking(b,1.02-2.53j,6,.519,.842,.251,(0,4))
        parking(b,-1.205+.489j,5,.477,.786,-1.076,(4,))
        lamps=[2.731+1.523j,-.317-.833j,2.966-1.674j,-2.14-1.904j]
    elif k=="G":
        parking(b,-1.642+1.835j,4,.32,.482,-.068,(2,))
        parking(b,-.941-1.96j,8,.413,.701,-.068,(0,3,4))
        lamps=[.47-.643j,-2.18+.774j,1.6-.391j]
    else:
        parking(b,1.49-1.713j,8,.314,.472,.259,(0,5))
        parking(b,1.73+1.539j,5,.264,.458,.24,(1,))
        lamps=[-.814-1.545j,2.37+2.24j,-1.784+1.157j]
    for p in lamps:
        assert free(p,.22), (k,p)
        drifts(b,p,.65)
        disc(b,teal,p,0,.097,.2,12)
        disc(b,bronze,p,.19,.038,.61,12)
        disc(b,gold,p,.71,.117,.057,12)
        b.lathe(light,pt(p,.752),[(0,.094),(.205,.128)],n=8)
        b.lathe(teal,pt(p,.954),[(0,.167),(.036,.17),(.12,.045)],n=8)
        orb(b,amber,pt(p,1.077),.041)
        light_at("Copper • lamp",pt(p,.778),19,.21,(1,.40,.117),parent=parent)
    for angle,h in {"B":[(36,.97),(43,.67),(115,1.28),(128,.98),(161,.79),
                             (215,.81),(236,.51),(279,1.21),(286,.73),(335,.72)],
                    "D":[(22,.75),(35,.87),(52,1.01),(98,.76),(140,1.16),
                         (149,.74),(206,.67),(216,.88),(252,.96),(260,.59),(338,.65)],
                    "G":[(26,1.12),(33,.817),(68,1.03),(76,.674),(101,.89),(140,.667),
                         (163,1.223),(226,.83),(236,1.117),(278,.812),(287,.533)]}[k]:
        # Keep even the small snow-covered crowns clear of the street inlays.
        for delta in (0,4,-4,8,-8,12,-12):
            if free(3.79*exp(1j*radians(angle+delta)),h):
                angle+=delta
                break
        else:
            continue
        spruce(b,3.79*exp(1j*radians(angle)),h)
        drifts(b,3.72*exp(1j*radians(angle)),h)
    for j in range(92):
        p=exp(1j*uniform(0,tau))*uniform(3.6,4.16)
        if any(abs(a+(q-a)*min(1,max(0,((p-a)/(q-a)).real))-p)<.51
               for a,q in plate.roads+plate.links):
            continue
        r=uniform(.045,.203)
        b.lathe(steel if j%4==0 else cream,pt(p,-.017),
                [(-r*.24,r*.92),(r*.316,r),(r*.671,r*.69),(r*.87,r*.31)],n=7,s=False)


def beacon(parent,p,m,name,flag=None):
    b=Batch()
    disc(b,teal,0j,0,.277,.121)
    donut(b,gold,0j,.122,.256,.029)
    disc(b,m,0j,.128,.189,.047)
    disc(b,bronze,0j,.167,.046,1.17,16)
    if flag:
        orb(b,gold,(0,0,1.468),.086)
        disc(b,bronze,0j,1.26,.043,.217,16)
        side=-1
        for i in range(6):
            for j in range(4):
                x=(i+.5)*.155*side
                b.box((teal if (i+j)%2 else mint) if flag=="G" else mint,
                      (x,-.054*sin(i*1.28),.848+j*.15),(.166,.093,.157),.012,1)
        if flag=="B":
            for sign in [-1,1]:
                b.tube(teal,(-.318,-.106,1.067+sign*.169),(-.588,-.106,1.067),.054)
    else:
        b.lathe(gold,(0,0,.77),[(0,.06),(.227,.275),(.336,.256)],n=48)
        orb(b,m,(0,0,1.235),.369,n=36)
        donut(b,gold,0j,1.23,.368,.024)
    return b.finish(name,pt(p,.046),parent)


def alert(parent,p):
    b=Batch()
    for sign in [-1,1]:
        for m,r,y in [(case,.172,0),(rose,.108,-.102)]:
            b.tube(m,(-.442,y,-.442*sign),(.442,y,.442*sign),r,n=16)
            for d in [-1,1]:
                orb(b,m,(.442*d,y,.442*sign*d),r,n=16)
    o=b.finish("D • impossible",pt(p,1.429),parent)
    o.rotation_euler.x=-.689
    set_size(o,[(306,.0001),(313,.79),(319,.636),(351,1.31),(365,1.18)])
    return o


def cut_edge(plate,parent,width,beat):
    a,q=plate.cut
    b=Batch()
    w=max(.101,width*.243)
    bar(b,rose,0j,q-a,.0,w*1.55,.032)
    for p in [0j,q-a]:
        disc(b,rose,p,-.014,w*1.31,.033,24)
    o=b.finish("Single way • "+plate.letter,pt(a,.058),parent)
    set_size(o,[(beat-8,.0001),(beat,1)])
    b=Batch()
    donut(b,rose,0j,0,abs(q-a)*.5+.23,.043,64)
    o=b.finish("Pulse • "+plate.letter,pt((a+q)/2,.107),parent)
    set_size(o,[(beat-5,.0001),(beat+2,1.21),(beat+12,1)])
    if plate.letter=="D":
        set_size(o,[(214,1),(231,.0001)])
    for f,power in [(beat-7,0),(beat,21),(beat+12,10)]+([(294,8),(313,30),(328,12)] if plate.letter=="D" else []):
        if f==beat-7:
            l=light_at("Signal",pt((a+q)/2,.37),0,.469,(1,.05,.024),parent=parent)
        l.data.energy=power
        key(l.data,f,"energy")


def popups(plate,parent):
    k=plate.letter
    b=Batch()
    for p,m in [(plate.street,amber),(plate.near,mint)]:
        donut(b,teal,p,.058,.344,.06)
        donut(b,m,p,.106,.341,.035)
    b.finish("Access • sockets",parent=parent)
    if k=="D":
        o=beacon(parent,plate.street,amber,"D • street")
        set_size(o,[(1,1),(15,1),(25,.0001)])
        o=beacon(parent,plate.near,mint,"D • closer")
        set_size(o,[(35,.0001),(49,1.15),(55,1),(211,1),(229,.0001)])
        alert(parent,sum(plate.cut)/2)
    else:
        f=169 if k=="B" else 205
        o=beacon(parent,plate.near,mint,k+" • endpoint",k)
        set_size(o,[(f-17,.0001),(f,1.53),(f+7,1.32)])


def animate_car(plate,parent):
    a,b,c,d=plate.drive
    car,wheels=build_car()
    car.name="D • turning"
    car.parent=parent
    light_at("Road • low beams",(2.46,0,.887),2.14,.184,(1,.567,.22),parent=car)
    size=.237
    platter=Batch()
    disc(platter,asphalt,0j,0,.588,.041)
    donut(platter,gold,0j,.046,.544,.021)
    donut(platter,mint,0j,.045,.441,.032)
    for j in range(12):
        u=exp(1j*tau*j/12)
        bar(platter,gold,u*.461,u*.505,.046,.023,.017)
    table=platter.finish("D • turntable",pt(d,.051),parent)
    for f in range(1,385):
        u=ease(f,225,277)
        v=ease(f,277,301)
        w=ease(f,301,340)
        t=(u-w)*(abs(b-a)+abs(c-b)+abs(d-c))
        p=a
        direction=phase(b-a)
        dist=0
        for left,right in [(a,b),(b,c),(c,d)]:
            q=right-left
            p+=q*clamp((t-dist)/abs(q))
            direction+=(phase(q)-direction)*ease(t,dist-.336,dist+.336)
            dist+=abs(q)
        car.scale=(size*ease(f,212,228),)*3
        car.location=pt(p,.032+.044*ease(t,.961,1.702)+.054*ease(t,dist-.908,dist-.329))
        car.rotation_euler.z=direction+v*pi
        table.rotation_euler.z=v*pi
        key(table,f,"rotation_euler")
        key(car,f,"location","rotation_euler","scale")
        for wheel in wheels:
            wheel.rotation_euler.y=(t+2*w*dist)/(.4*size)
            key(wheel,f,"rotation_euler")
    for f,z in [(211,-.14),(233,.081),(331,.081),(347,-.14)]:
        table.location.z=z
        key(table,f,"location")


def clamp(u):
    return max(0,min(1,u))


def ease(t,a,b):
    u=clamp((t-a)/(b-a))
    return u*u*(3-2*u)


def make_plate(letter,x,y,beat,scale,width):
    plate=Plate(letter)
    b=dial(x,y)
    roads(b,plate,width)
    parent=new("Plate "+letter,loc=(x,y,0))
    arrange(b,plate,parent,width)
    b.finish("Local roads • "+letter,parent=parent)
    offset={"D":.337+.125j,"B":.096-.036j,"G":.011+.075j}[letter]
    house=diner(plate.store+offset,parent,scale)
    house.rotation_euler.z={"D":.41,"B":-.413,"G":-.074}[letter]
    popups(plate,parent)
    cut_edge(plate,parent,width,beat)
    for field,point in [("store",plate.store),("near",plate.near),("street",plate.street),
                        ("cut",sum(plate.cut)/2),("roof",plate.store+offset),("dial",0j)]:
        new(letter+"."+field,loc=pt(point,3*scale if field=="roof" else .117),parent=parent)
    if letter=="D":
        compare_points(plate,parent)
        chevrons(plate,parent)
        animate_car(plate,parent)
    for f in range(1,385):
        lift=ease(f,beat-34,beat-2)
        parent.location.z=-.86*(1-lift) if x else -.082*(1-lift)
        parent.rotation_euler.z=(1-lift)*(1.32 if x<0 else -1.22 if x>0 else .041)
        key(parent,f,"rotation_euler","location")


make_plate("B",-10.59,1.18,109,.536,.214)
make_plate("D",0,0,121,.875,.679)
make_plate("G",10.59,1.18,133,.632,.413)

b=Batch()
b.box(case,(0,0,-2.48),(120,120,1.12),.21)
for d in [-1,1]:
    for j in range(3):
        bar(b,gold if j==1 else bronze,-30+d*(6.79+j*.224)*1j,
            30+d*(6.79+j*.224)*1j,-1.931,.141 if j==1 else .04,.179)
    for i in range(-36,37):
        p=i*.69+d*7.568j
        disc(b,teal,p,-1.918,.121,.103,16)
        orb(b,amber if i%5==0 else gold,pt(p,-1.824),.071)
b.finish("Watch • base")
for sign in (-1,1):
    clockwork(sign*5.66,-2.38,sign)
    clockwork(sign*4.913,3.491,-sign)
    light_at("Grazing",(sign*13,-10,.72),468,6,(1,.49,.154) if sign<0 else (.184,.659,1),
             (sign*8,-3,-1.43))
light_at("Footlight",(0,-9,.536),191,4,(1,.521,.198),(0,-4,-1.51))
light_at("Blue hour",(-4,-6,11),487,5,(.42,.71,1),(0,0,0),shade=True)
light_at("Skylight",(12,7,10),703,6,(.289,.613,1),(6,0,0),shade=True)
light_at("Twilight",(-15,8,9),667,5,(1,.463,.172),(-9,0,0),shade=True)
light_at("Softbox",(2,-6,7),90,4,(1,.699,.374),(0,0,1),shade=True)
light_at("Rim",(1,6,5),330,3,(.098,.704,1),(0,0,0),shade=True)
cam=new("Macro",bpy.data.cameras.new("Macro"))
s.camera=cam
cam.data.clip_end=200
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=8
for f in range(1,385):
    wide=ease(f,60,111)-ease(f,209,251)+ease(f,325,368)
    close=ease(f,203,256)
    angle=radians(35+9*ease(f,1,73)+9*wide-2*close)
    pan=radians(-9+11*ease(f,1,113)-4*ease(f,115,219)+12*ease(f,226,317)-10*ease(f,318,362))
    focus=Vector((-.65+close*2.21,.39-1.218*close,.67))*(1-wide)+Vector((0,.734,.12))*wide
    width=(10.45-.58*ease(f,1,69)-3.76*close)**(1-wide)*(36.96-.002*(f-112))**wide
    lens=51+29*wide
    d=width*lens/36
    sight=Vector((sin(pan)*cos(angle),-cos(pan)*cos(angle),sin(angle)))
    cam.location=focus+d*sight
    cam.rotation_euler=(-sight).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=lens
    cam.data.dof.focus_distance=d
    cam.data.dof.aperture_fstop=.48+wide*.12
    key(cam,f,"location","rotation_euler")
    key(cam.data,f,"lens")
    key(cam.data.dof,f,"focus_distance","aperture_fstop")

comp=bpy.data.node_groups.new("Glow","CompositorNodeTree")
s.compositing_node_group=comp
comp.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
source=comp.nodes.new("CompositorNodeRLayers")
glare=comp.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value="Fog Glow"
glare.inputs["Size"].default_value=.51
glare.inputs["Threshold"].default_value=1.22
glare.inputs["Strength"].default_value=.51
output=comp.nodes.new("NodeGroupOutput")
comp.links.new(source.outputs["Image"],glare.inputs["Image"])
comp.links.new(glare.outputs["Image"],output.inputs[0])
for frame,event in [(1,"D • 48.728 m"),(25,"Release • public access"),(49,"D • 30.981 m"),
                    (73,"Open the cabinet"),(109,"B • 37"),(121,"D • 2"),(133,"G • 7"),
                    (169,"B • departure"),(205,"G • arrival"),(229,"D • service aisle"),
                    (277,"D • turn"),(301,"D • return"),(313,"D • conflict"),(368,"No trail")]:
    s.timeline_markers.new(event, frame=frame)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA"
            space.overlay.show_overlays=False
            space.shading.color_type="MATERIAL"
        for space in area.spaces:
            if space.type=="FILE_BROWSER" and space.params:
                space.params.directory=b" "*256
                space.params.directory=b"//"
s.frame_set(208)
if args.preview:
    s.render.resolution_percentage=args.scale
    s.eevee.taa_render_samples=args.samples
    for f in args.preview:
        s.frame_set(f)
        s.render.filepath=str(work/f"preview_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(work/"shot.blend"),compress=True)
