"""Workshop, desk set and the lighted meridian. Units are paper lengths."""
from math import cos, pi, sin, tau, radians
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

from craft import KEEL, WIDTH, pigment

scene = bpy.context.scene
rng = Random(7339)
u = rng.uniform


def collection(title):
    global layer
    layer = bpy.data.collections.new(title)
    scene.collection.children.link(layer)
    return layer


def obj(name, data=None, at=(0,0,0), parent=None):
    o = bpy.data.objects.new(name,data)
    layer.objects.link(o)
    o.parent = parent
    o.location = at
    if data is None:
        o.empty_display_size = .1
    return o


def mesh(name, vertices, faces, mat, at=(0,0,0), parent=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
    data.update()
    return obj(name,data,at,parent)


def soften(o,r):
    if r:
        mod = o.modifiers.new('Roundover','BEVEL')
        mod.width, mod.segments, mod.harden_normals = r,3,True
        o.modifiers.new('Clean faces','WEIGHTED_NORMAL')
    return o


def box(name, at, size, mat, parent=None, r=0.):
    v = [(x*size[0]/2,y*size[1]/2,z*size[2]/2)
         for z in (-1,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f = [(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)] + [(0,3,2,1),(4,5,6,7)]
    return soften(mesh(name,v,f,mat,at,parent),r)


def spun(name, at, path, mat, parent=None, n=64):
    v = [(r*cos(tau*j/n),r*sin(tau*j/n),z) for r,z in path for j in range(n)]
    f = [(a+j,a+(j+1)%n,a+n+(j+1)%n,a+n+j)
         for a in range(0,len(v)-n,n) for j in range(n)]
    f.extend((tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))))
    return mesh(name,v,f,mat,at,parent,True)


def cylinder(name, at, radius, top, mat, parent=None, fillet=.0015, n=64):
    r,t,d = radius,top,min(fillet,.3*top,.4*radius)
    path = [(r-d,0),(r-.27*d,.27*d),(r,d),(r,t-d),(r-.27*d,t-.27*d),(r-d,t)]
    return spun(name,at,path,mat,parent,n)


def orb(name, at, r, mat, parent=None, n=24):
    return spun(name,at,[(r*cos(pi*j/16),r*sin(pi*j/16)) for j in range(-8,9)],
                mat,parent,n)


def wire(name, data, r, mat, parent=None, cyclic=False, corners=2):
    curve = bpy.data.curves.new(name,'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = r
    curve.bevel_resolution = corners
    for points in data:
        line = curve.splines.new('POLY')
        line.points.add(len(points)-1)
        line.points.foreach_set('co',[float(w) for xyz in points for w in (*xyz,1.)])
        line.use_cyclic_u = cyclic
    curve.use_fill_caps = True
    curve.materials.append(mat)
    return obj(name,curve,parent=parent)


def ring(name, radius, z, tube, mat, parent=None, n=128):
    return wire(name,[[(radius*cos(tau*i/n),radius*sin(tau*i/n),z) for i in range(n)]],
                tube,mat,parent,True)


def finish(title, col, rough=.4, metal=0., varnish=0., light=0.):
    m = bpy.data.materials.new(title)
    m.diffuse_color = pigment(col)
    if bpy.app.version < (5,0,0):
        m.use_nodes=True
    bsdf = m.node_tree.nodes['Principled BSDF'].inputs
    bsdf['Base Color'].default_value = pigment(col)
    bsdf['Roughness'].default_value = rough
    bsdf['Metallic'].default_value = metal
    bsdf['Coat Weight'].default_value = varnish
    if light:
        bsdf['Emission Color'].default_value = pigment(col)
        bsdf['Emission Strength'].default_value = light
    return m


def node(tree, kind, x, y):
    a = tree.nodes.new('ShaderNode'+kind)
    a.location = (x,y)
    return a


def noise(tree, vector, stretch, xy, detail=2.):
    x,y = xy
    mul = node(tree,'VectorMath',x-240,y)
    mul.operation='MULTIPLY'
    tree.links.new(vector,mul.inputs[0])
    mul.inputs[1].default_value = stretch
    n = node(tree,'TexNoise',x,y)
    n.inputs['Scale'].default_value = 1.
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = .58
    tree.links.new(mul.outputs[0],n.inputs[0])
    return n.outputs[0]


def bump(tree, height, depth, power=.35):
    normal = node(tree,'Bump',-300,-215)
    normal.inputs['Distance'].default_value = depth
    normal.inputs['Strength'].default_value = power
    tree.links.new(height,normal.inputs['Height'])
    tree.links.new(normal.outputs[0], tree.nodes['Principled BSDF'].inputs['Normal'])


def finish_paper(shell, plate, paper):
    # The flying close-up catches a hot-stamped bevel on the lower edge.
    for poly in shell.data.polygons:
        if poly.material_index==1:
            d,y,z = paper.raw[list(poly.vertices)].mean(axis=0)
            if KEEL*d < abs(y) < WIDTH*d and WIDTH*d-abs(y)<.0095:
                poly.material_index = 6 if WIDTH*d-abs(y)<.006 else 7
    for i,m in enumerate(shell.data.materials):
        t = m.node_tree
        pin = t.nodes['Principled BSDF'].inputs
        uv = node(t,'TexCoord',-1170,-195).outputs['UV']
        fibre = noise(t,uv,(476.,899.,1.),(-605,-192),2.75)
        bump(t,fibre,.00025,.55)
        rough = node(t,'MapRange',-300,48)
        mid = pin['Roughness'].default_value
        rough.inputs[3].default_value,rough.inputs[4].default_value = mid-.12,mid+.12
        t.links.new(fibre,rough.inputs[0])
        t.links.new(rough.outputs[0],pin['Roughness'])
        pin['Sheen Weight'].default_value = .015 if i!=6 else .005
        pin['Specular IOR Level'].default_value = .178
        if i in (6,7):
            pin['Metallic'].default_value = .51
            pin['Coat Weight'].default_value = .31
            pin['Emission Color'].default_value = pigment('ffb127')
            pin['Emission Strength'].default_value = .245 if i==6 else .132
        # Low-amplitude fibre density modulates the printed ink and ivory.
        ink = node(t,'MixRGB',-295,345)
        ink.blend_type = 'MULTIPLY'
        ink.inputs[0].default_value = .092
        ink.inputs[1].default_value = pin['Base Color'].default_value
        t.links.new(fibre,ink.inputs[2])
        t.links.new(ink.outputs[0],pin['Base Color'])
        if i==0:
            pic = bpy.data.images.new('Route letterpress',width=1,height=1)
            pic.source = 'FILE'
            pic.filepath = '//letterpress.png'
            payload = plate.read_bytes()
            pic.pack(data=payload,data_len=len(payload))
            sample = node(t,'TexImage',-720,242)
            sample.image = pic
            sample.extension = 'EXTEND'
            t.links.new(uv,sample.inputs[0])
            t.links.new(sample.outputs['Color'],ink.inputs[1])


def walnut():
    m = finish('Café walnut · quarter sawn','8c5030',.46,0.,.061)
    t = m.node_tree
    uv = node(t,'TexCoord',-1710,130).outputs['Object']
    broad = noise(t,uv,(1.13,15.,7.),(-1150,306),3.)
    pores = noise(t,uv,(11.,202.,65.),(-1150,-58),2.7)
    pore = node(t,'MixRGB',-847,245)
    pore.blend_type = 'MIX'
    pore.inputs[0].default_value = .48
    t.links.new(broad,pore.inputs[1])
    t.links.new(pores,pore.inputs[2])
    curl = node(t,'TexWave',-1150,-463)
    curl.wave_type='BANDS'
    curl.bands_direction='Y'
    t.links.new(uv,curl.inputs['Vector'])
    curl.inputs['Scale'].default_value = 7.63
    curl.inputs['Distortion'].default_value = 7.4
    curl.inputs['Detail'].default_value = 3.12
    curl.inputs['Detail Scale'].default_value = .56
    ripple = node(t,'MixRGB',-777,-140)
    ripple.inputs[0].default_value = .067
    t.links.new(pore.outputs[0],ripple.inputs[1])
    t.links.new(curl.outputs[0],ripple.inputs[2])
    ramp = node(t,'ValToRGB',-488,250)
    r = ramp.color_ramp
    r.elements.remove(r.elements[1])
    for i,(at,col) in enumerate(((.175,'321a15'),(.385,'59281b'),(.53,'74412a'),
                                  (.63,'89502f'),(.82,'b06b3f'))):
        el = r.elements.new(at) if i else r.elements[0]
        el.position,el.color = at,pigment(col)
    t.links.new(ripple.outputs[0],ramp.inputs[0])
    t.links.new(ramp.outputs[0],t.nodes['Principled BSDF'].inputs['Base Color'])
    t.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .235
    bump(t,pores,.00084,.32)
    return m


brass = finish('Satin brass','e8a64f',.255,.83,.14)
polish = finish('Rolled gilt bevel','ffcf72',.171,.86,.20)
copper = finish('Oxidised bronze','a05e31',.37,.66)
black = finish('Black oxide','202127',.32,.41)
red = finish('Signal red enamel','d50019',.285,.07,.32)
gold = finish('Yellow enamel','ffb709',.285,.04,.29)
navy = finish('Peacock lining','113441',.41,.12,.08)
ivory = finish('Bone china','fff4da',.225,0.,.31)
cream = finish('Oat paper','fff3da',.67)
ochre = finish('Beeswax','d38b39',.52)
milk = finish('Opaline glass','ffe4b2',.31,0.,.12,2.2)
amber = finish('Carbon filament','ffad46',.24,.05,.13,5.2)
ruby = finish('Ruby glass','ff1012',.235,0.,.19,1.65)
timber = walnut()


def compass():
    """Flush brass marquetry keeps the spine clear of the graduations."""
    for r,t,m in ((.452,.0015,copper),(.489,.0027,polish),(.501,.001,brass),
                  (.542,.002,brass),(.557,.0046,polish),(.583,.0013,brass)):
        ring('Bearing · inlaid rail',r,-t-.00010,t,m,n=256)
    for step,m in [(1,brass),(5,polish)]:
        lines = []
        for i in range(0,180,step):
            a = i*tau/180
            r = .508 if step==5 else .526
            lines.append([(d*cos(a),d*sin(a),-.00117 if step==5 else -.00073) for d in [r,.538]])
        wire('Course graduations',lines,.00112 if step==5 else .00065,m,corners=1)
    for i in range(16):
        a = (i+.35)*tau/16
        r = .436 if i%4==0 else .347 if i%2==0 else .246
        def tip(q, b=0.):
            return q*cos(a+b),q*sin(a+b),-.00061
        for sign,m in ((1,brass),(-1,copper)):
            mesh('Compass rose',[tip(.03),tip(r),tip(.105,.191*sign)],[(0,1,2)[::sign]],m)
    for r,t in [(.034,.012),(.052,.002)]:
        ring('Hub',r,-t-.00008,t,polish)


def pencil():
    body = obj('Drafting pencil',at=(-.697,-.573,.0189))
    body.rotation_euler = (0,pi/2,radians(-5))
    spun('Graphite', (0,0,0), [(.0004,0),(.0047,.017),(.0047,.026)],black,body,24)
    spun('Pared cedar',(0,0,0),[(.0047,.017),(.0183,.078)],ochre,body,12)
    cylinder('Varnished cedar',(0,0,.076),.0188,.626,red,body,n=12)
    cylinder('Gilt ferrule',(0,0,.701),.0192,.061,brass,body,n=48)
    cylinder('Soft eraser',(0,0,.761),.0183,.054,cream,body,.004)
    for j in range(3):
        ring('Grips',.019,.724+.007*j,.001,polish,body,48)
    for j in range(2):
        cylinder('Maker band',(0,0,.15+j*.008),.0191,.0032,polish,body,n=12)


def seal():
    stamp = obj('Ticket stamp',at=(-.826,.278,0))
    cylinder('Ebonite pad',(0,0,.0002),.127,.021,black,stamp,.004)
    spun('Brass stamp',(0,0,0),[(.109,.02),(.13,.022),(.135,.025),(.135,.069),
         (.131,.075),(.08,.08),(.049,.095),(.046,.14)],brass,stamp)
    ring('Stamp ring',.132,.062,.0035,polish,stamp)
    spun('Bakelite handle',(0,0,0),[(.043,.13),(.06,.14),(.057,.179),(.041,.206),
          (.041,.224),(.051,.255),(.087,.29),(.096,.318),(.093,.35),(.078,.367),
          (.05,.378),(.007,.382)],red,stamp)
    cylinder('Collar',(0,0,.118),.062,.025,polish,stamp)
    cylinder('Cap',(0,0,.375),.043,.009,brass,stamp)


def paperclips():
    for x,y,a in [(-.67,-.284,36),(-.782,-.31,13),(.71,.4,-35)]:
        clip = obj('Wire paper clip',at=(x,y,.0031))
        clip.rotation_euler.z=radians(a)
        arc = lambda x,y,r,a: [(x+r*cos(a+i*pi/16),y+r*sin(a+i*pi/16),0) for i in range(17)]
        path = [(-.034,.024,0)] + arc(.049,0.,.024,-pi/2)[::-1]
        path += arc(-.054,-.003,.021,pi/2)[::-1] + arc(.028,-.006,.017,-pi/2)[::-1]
        path += [(-.024,-.023,0)]
        wire('Round wire',[path],.003,polish,clip)


def coffee():
    cup = obj('First departure · espresso',at=(.182,.892,0))
    spun('Saucer',(0,0,0),[(.09,0),(.166,.001),(.179,.006),(.226,.017),(.253,.035),
         (.263,.046),(.262,.053),(.255,.056),(.222,.04),(.157,.024),(.111,.023)],ivory,cup)
    ring('Saucer lining',.251,.055,.002,polish,cup)
    spun('Espresso cup',(0,0,.023),[(.067,0),(.091,.003),(.094,.023),(.12,.039),
         (.131,.088),(.144,.204),(.143,.212),(.134,.213),(.129,.149),(.094,.045)],ivory,cup)
    ring('Gilt lip',.143,.233,.0026,polish,cup)
    ring('Cabin service',.14,.195,.008,red,cup)
    ring('Cabin service trim',.14,.181,.0024,polish,cup)
    brew = finish('Espresso','451b07',.176,0.,.31)
    cylinder('Coffee',(0,0,.203),.1335,.009,brew,cup)
    ring('Crema',.127,.211,.005,ochre,cup)
    wire('Porcelain handle',[[(.135+.092*cos(a),0,.128+.063*sin(a))
                              for i in range(38) for a in [(i/37-.5)*pi*1.16]]],.018,ivory,cup)
    cup.rotation_euler.z = radians(-12)


def desk():
    collection('03 · Polished walnut and the cartographer’s tools')
    for i in range(-5,6):
        box('Walnut leaf',(u(0.,3.),.725*i,-.064),(20.,.724,.126),timber,r=.0025)
    box('Apron',(1.6,0,-.15),(20.,7.92,.08),copper)
    compass()
    pencil()
    seal()
    paperclips()
    coffee()
    # Tiny chads left by the punch fall outside the sheet, away from the rail.
    for i in range(19):
        sign = 1 if i%3 else -1
        x,y = u(-.42,.38),sign*u(.466,.702)
        if x*x+y*y < .589**2 or abs(x-.182)+abs(y-.892) < .345:
            continue
        cylinder('Punch chad',(x,y,.0001),u(.006,.011),.0011,rng.choice([red,cream,cream,gold]),n=16)


def gate():
    collection('05 · Brass meridian and runway')
    center = obj('Meridian · hub',at=(4.45,-.112,.041))
    def arc(r,x):
        return [(x,r*cos(i*pi/180),r*sin(i*pi/180)) for i in range(181)]
    for r,w,m in [(.954,.015,polish),(.982,.024,navy),(1.012,.014,brass),
                  (1.027,.006,polish)]:
        wire('Meridian · rolled lip',[arc(r,0.)],w,m,center)
    ticks = [[(.025,r*cos(j*pi/180),r*sin(j*pi/180))
              for r in (.96 if j%5==0 else .975,.997)]
             for j in range(1,180)]
    wire('One-degree scale',ticks,.0019,polish,center,corners=1)
    for j in range(0,180,12):
        y,z = cos(j*pi/180),sin(j*pi/180)
        if j:
            orb('Stud · bronze',(0,.948*y,.948*z),.023,copper,center)
            orb('Lamp · warm',(0,.932*y,.932*z),.016,amber,center)
    for dy in (-.98,.98):
        cylinder('Foot · lacquer',(0,dy,-.041),.161,.034,navy,center,.008)
        cylinder('Foot · gilt',(0,dy,-.018),.16,.015,polish,center)
        cylinder('Foot · spindle',(0,dy,-.004),.096,.083,brass,center,.009)
        cylinder('Foot · collar',(0,dy,.071),.102,.015,polish,center,.005)
    for side in (1,-1):
        for i in range(14):
            at = (.805+i*.412,side*.69-.08,.0003)
            if side>0 and i<6:
                continue
            foot = obj('Guide lights',at=at)
            cylinder('Reflector',(0,0,0),.035,.012,brass,foot,.003,32)
            ring('Socket',.024,.013,.002,polish,foot,36)
            if side<0:
                box('Signal · red',(0,0,.017),(.03,.03,.019),ruby,foot,.005)
            else:
                orb('Signal · amber',(0,0,.014),.017,amber,foot)


def tray():
    collection('04 · In-flight catering')
    service = obj('Lacquer tray',at=(1.985,1.195,0))
    service.rotation_euler.z = radians(-3.)
    def lap(offset,z):
        return [(x+(.132+offset)*cos(a),y+(.132+offset)*sin(a),z)
                for j,(x,y) in enumerate(((1.095,.366),(-1.095,.366),(-1.095,-.366),(1.095,-.366)))
                for i in range(12) for a in ((j+i/11)*pi/2,)]
    sections = [lap(o,z) for o,z in [(0,0),(.018,.006),(.061,.062),(.061,.076),
                (.05,.082),(.043,.078),(.014,.036),(0,.035)]]
    n = len(sections[0])
    verts = sum(sections,[])
    faces = [(a+j,a+(j+1)%n,a+n+(j+1)%n,a+n+j)
             for a in range(0,len(verts)-n,n) for j in range(n)]
    faces.extend((tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))))
    soften(mesh('Enamel tray',verts,faces,red,parent=service),.003)
    wire('Gilt line',[lap(.054,.08)],.0034,polish,service,True)
    mesh('Paper doily',lap(-.01,.036),[tuple(range(n))],cream,parent=service)
    wire('Liner',[lap(-.028,.0368)],.0015,red,service,True)
    src = Path(__file__).resolve().parents[1]/'food'/'miniatures.blend'
    with bpy.data.libraries.load(str(src),link=False) as (archive,dst):
        dst.collections = [c for c in archive.collections if c.startswith(('01 ','02 '))]
    assert len(dst.collections)==2
    for group in dst.collections:
        layer.children.link(group)
        root, = [o for o in group.objects if not o.parent]
        root.animation_data_clear()
        root.parent = service
        burger = group.name.startswith('01 ')
        root.location = (-.698,-.014,.036) if burger else (.715,.06,.031)
        root.rotation_euler.z = radians(-8 if burger else 14)
        root.scale = (.322 if burger else .304,)*3
    potato = finish('Golden potato','ffbc30',.44)
    # Descending rows of fries in an open greaseproof sleeve.
    sleeve = obj('Serve of fries',at=(.024,-.008,.036),parent=service)
    sleeve.rotation_euler.z = radians(-18)
    spun('Paper sleeve',(0,0,0),[(.144,0),(.151,.017),(.186,.302),(.187,.31),
         (.183,.312),(.145,.012)],red,sleeve)
    ring('Sleeve trim',.185,.298,.005,cream,sleeve)
    for i in range(-2,3):
        for j in range(-2,3):
            if i*i+j*j > 7: continue
            h = u(.367,.505)
            fry = box('Shoestring',(.055*i,.055*j,h/2),(.048,.051,h),potato,sleeve,.006)
            fry.rotation_euler = (-.035*j,.037*i,u(-.08,.08))
    for x,y,q in [(.04,-.322,-3),(-.042,-.4,-1),(.106,-.36,9)]:
        fry = box('Loose shoestring',(x,y,.061),(.432,.046,.048),potato,service,.005)
        fry.rotation_euler.z = radians(q)


def room():
    collection('06 · The departure lounge')
    wood = finish('Dark panel','351e19',.35,0.,.158)
    blue = finish('Painted trim','22404a',.35,0.,.15)
    sky = finish('Late afternoon','ffcf8a',.45,0.,0.,1.35)
    t = sky.node_tree
    p = t.nodes['Principled BSDF']
    xyz = node(t,'TexCoord',-1040,85)
    split = node(t,'SeparateXYZ',-765,85)
    t.links.new(xyz.outputs['Generated'],split.inputs[0])
    ramp = node(t,'ValToRGB',-460,85)
    t.links.new(split.outputs['Z'],ramp.inputs[0])
    ramp.color_ramp.elements[0].color=pigment('ffa457')
    ramp.color_ramp.elements[1].color=pigment('6a9db7')
    ramp.color_ramp.elements.new(.32).color=pigment('ffe0a8')
    for slot in ('Base Color','Emission Color'):
        t.links.new(ramp.outputs[0],p.inputs[slot])
    for number,(x,y,yaw) in enumerate(((2.2,3.58,0),(-2.96,-.16,pi/2),(8.54,-.16,-pi/2))):
        wall = obj('Cabin gallery',at=(x,y,0))
        wall.rotation_euler.z = yaw
        box('Teal wall',(0,.17,1),(15,.1,8),navy,wall)
        for z,r,m in [(.111,.113,wood),(.17,.012,brass),(.296,.026,blue),
                      (2.02,.11,wood),(1.928,.02,brass),(2.28,.036,blue)]:
            box('Wainscot',(0,.01,z),(15,.142,r),m,wall,.004)
        cols = range(-4,5) if not number else range(-2,3)
        for k in cols:
            xx = 1.651*k
            box('Recess',(xx,.086,1.14),(1.49,.095,1.56),blue,wall,.014)
            half = .643
            arch = [(xx-half,.011,.467),(xx+half,.011,.467)]
            arch += [(xx+half*cos(pi*i/48),.011,1.166+half*sin(pi*i/48)) for i in range(49)]
            mesh('Window',arch,[tuple(range(len(arch)))],sky,parent=wall)
            wire('Window frame',[arch],.019,brass,wall,True)
            box('Crossbar',(xx,.0,1.166),(1.31,.033,.024),blue,wall)
            box('Mullion',(xx,.0,1.135),(.035,.033,1.36),blue,wall)
            x = xx+.822
            box('Fluted pilaster',(x,.0,1.112),(.099,.21,1.609),wood,wall,.008)
            for z in (.558,1.47):
                cylinder('Sconce',(x,-.144,z),.082,.074,brass,wall)
                orb('Opal',(x,-.144,z+.125),.083,milk,wall)
            for j in range(8):
                orb('Aisle pin lights',(xx-.699+j*.2,-.074,.235),.018,
                    amber if j%3 else milk,wall,16)
        # Bentwood backs, seen only at grazing angles between the lamp globes.
        for i in cols:
            chair = obj('Bentwood chair',at=(i*1.32+.16,-.591,-.426),parent=wall)
            chair.rotation_euler.z = u(-.18,.18)
            wire('Bentwood',[[(-.417,0,-.27),(-.417,0,.48)] +
                 [(.417*cos(pi*j/48),0,.48+.22*sin(pi*j/48)) for j in range(48,-1,-1)] +
                 [(.417,0,-.27)]],.035,wood,chair)
            box('Back pad',(0,0,.424),(.779,.072,.381),blue,chair,.035)


def light(name, origin, aim, power, size, rgb, shadow=True):
    data = bpy.data.lights.new(name,'AREA')
    data.shape = 'RECTANGLE'
    data.size, data.size_y = size
    data.energy, data.color = power,rgb
    data.use_shadow = shadow
    source = obj(name,data,origin)
    source.rotation_euler = (Vector(aim)-Vector(origin)).to_track_quat('-Z','Y').to_euler()
    return data


def lighting():
    collection('07 · Silk, sun and sky')
    scene.world = bpy.data.worlds.new('Afternoon · skylight')
    scene.world.color = (.128,.159,.21)
    light('Key · window',(1.36,2.52,2.87),(0,0,0),205,(1.51,2.4),(1.,.75,.50))
    light('Softbox · receipt',(-1.91,-1.82,2.44),(.3,0,.1),96,(2.6,2.6),(.94,.965,1.))
    light('Strip · polished edges',(-2.,.87,1.47),(0,0,.1),56,(.301,1.37),(1.,.75,.42),False)
    light('Return · chestnut',(2.85,-2.6,.64),(2.3,.3,.34),52,(2.7,1.0),(1.,.76,.55),False)
    light('Rim · flight',(4.65,2.65,3.2),(3.75,.0,.2),298,(1.26,2.32),(1.,.84,.63))
    light('Sky · meridian',(6.89,-2.45,3.1),(5.68,0,.28),226,(3.12,2.87),(.78,.89,1.))
    # Broad bounce cards replace the missing second light bounce in Eevee.
    # Their upward orientation keeps direct light off the tabletop.
    for x,y,power,extent in [(.08,-.051,4.18,(1.14,.91)), (4.49,-.12,36.,(3.08,1.81)),
                             (6.68,-.14,26.,(1.48,1.69))]:
        lamp = light('Walnut return',(x,y,.004),(x,y,.93),power,extent,(1.,.78,.58),False)
        lamp.specular_factor = .13
    card = light('Card inside the fold',(-.673,-.071,.165),(.18,.01,.078),
                 7.2,(.62,.563),(.88,.92,1.),False)
    card.specular_factor = .21
    line = light('Meridian glint',(6.91,-.953,.246),(6.463,-.22,1.09),
                 35.,(.26,.73),(1.,.71,.395),False)
    line.diffuse_factor = .18
    light('Last glint',(7.48,1.32,2.277),(6.15,0,.7),107,(.522,1.25),(1.,.77,.47),False)


def make_table():
    desk()
    tray()
    gate()
    room()
    lighting()
