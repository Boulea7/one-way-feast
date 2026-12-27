"""A walnut counter at an open casement. Daybreak outside, supper by moonrise."""
from math import cos, sin, pi, radians, tau
from random import Random
import bpy

from lacquer import (
    Shader, V, X, Y, ORIGIN, aim, ball, box, color, disc, glow, group, key,
    keyset, lamp, lathe, mesh, mix, obj, paint, prism, ramp, spline, tube, wire
)


def append(scene, path, prefixes):
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.collections = [name for name in src.collections if name.startswith(prefixes)]
    if len(dst.collections) != len(prefixes):
        raise ValueError(f'Unexpected collections in {path.name}: {dst.collections}')
    for layer in dst.collections:
        scene.collection.children.link(layer)
    return dst.collections


def supper(scene, desk, meals):
    # Leave the atlas intact, including the v1.2 station references on the pins.
    # This is the long-standing souvenir from the cover. No totals are typeset.
    groups = append(scene, desk, ('02  /','03  /','04  /','05  /'))
    for i, group_ in enumerate(groups):
        for o in group_.objects:
            if o.parent is None:
                o.location += V((3.54,2.265,0))
    for name in ('lacquer.png','emboss.png'):
        img = bpy.data.images[name]
        # Preserve the embedded PNG. Unpacking would write a sidecar in the
        # working directory and re-packing could pick a stale copy.
        if not img.packed_file:
            payload = (desk.parent / name).read_bytes()
            img.pack(data=payload, data_len=len(payload))
        assert img.packed_file and tuple(img.size) == (8192,4096)
        img.filepath_raw = '//'+name
        for packed in img.packed_files:
            packed.filepath = '//'+name
    tray = bpy.data.objects['Tray']
    foods = append(scene,meals,('01 ·','02 ·'))
    for g in foods:
        root, = [o for o in g.objects if not o.parent]
        root.animation_data_clear()
        root.parent = tray
        if g.name.startswith('01'):
            root.location = (-1.92,-.025,.087)
            root.rotation_euler.z = radians(4)
            root.scale = (.91,)*3
            burger = root
        else:
            root.location = (1.94,.04,.07)
            root.rotation_euler.z = radians(-9)
            root.scale = (.89,)*3
            bucket = root
    Shader(bpy.data.materials['Vermilion letterpress']).bsdf.inputs[
        'Base Color'].default_value = color('e4002b')
    # A small, inertial turn after the last spin of the dial.
    globe = bpy.data.objects['World • degrees east']
    keyset(globe,'rotation_euler',[(f,(0,0,radians(yaw))) for f,yaw in
           [(1,-264),(247,-264),(310,-204),(342,-156),(386,-130),(481,-127)]])
    return burger, bucket


def walnut():
    mat = paint('Walnut • quartersawn', '764429', .37, .035, .19)
    g = Shader(mat)
    vec = g.coord(x=-2240)
    # Wavy grain on a much longer scale than cut pores and scratches.
    shear = g.noise(vec,.27,x=-2020,y=320)
    drift = g.vector('MULTIPLY',shear,(.009,.37,.06),-1780,320)
    v = g.vector('ADD',vec,drift,-1580)
    flow = g.vector('MULTIPLY',v,(.46,7.6,13.),-1350,250)
    n = g.noise(flow,1.,4.6,.6,-1110,270)
    pores = g.noise(g.vector('MULTIPLY',v,(7.,98.,11.),-1370,-330),
                    1.,2.6,.628,-1110,-160)
    grain = g.tint(n, pores,.21,'MIX',-880,330)
    grain_color = g.map(grain,[(.255,'3a160f'),(.403,'5f2d1c'),(.53,'804128'),
                                (.608,'874e2e'),(.73,'62311d')],-570,440)
    g.plug(g.bsdf.inputs['Base Color'], grain_color)
    g.plug(g.bsdf.inputs['Roughness'],g.map(pores,[(.19,(.52,)*4),(.84,(.273,)*4)],-670,70))
    g.bump(g.tint(n,pores,.564,'MIX',-780,-275),.017,.205)
    return mat


def counter():
    group('10 • Café counter')
    wood = walnut()
    obj_ = obj('Counter',None)
    box('Walnut slab',(0,-7.59,-.204),(58,28.0,.408),wood,obj_,.062)
    gilt = paint('Cherry inlay', 'da9144', .27,.76,.17)
    for y in (5.734,5.818):
        box('Veneer inlay',(0,y,.001),(56,.028,.002),gilt,obj_)
    black = paint('Casement • blackened oak','213434',.34,.08,.22,44)
    gold = paint('Window edge','e3a13a',.34,.78,.28)
    box('Sill',(0,6.652,.082),(56,.62,.287),black,None,.052)
    for x in (-6.438,-1.823,1.33,12.3):
        box('Mullion',(x,6.704,3.4),(.188,.289,7.2),black,None,.024)
        box('Beading',(x,6.558,3.566),(.118,.072,6.871),gold,None,.019)
        box('Rebate',(x,6.514,3.566),(.076,.043,6.873),black,None,.012)
    box('Top rail',(-3.17,6.73,5.13),(8.6,.245,.25),black,None,.04)
    # Each awning panel is a sloping cloth with its own scalloped lower valance.
    cream = paint('Awning • canvas','fff3c6',.68,grain=53)
    red = paint('Awning • cherry cloth','d4002a',.62,grain=51)
    for j in range(16):
        x = -9.6+.613*j
        mat = cream if j%2 else red
        top = mesh('Rayure',[(x+dx,y,z) for y,z in [(6.61,5.255),(9.72,4.62)]
                            for dx in (0,.613)],[(0,2,3,1)],mat)
        top.modifiers.new('Woven layer','SOLIDIFY').thickness = .016
        edge = [(x,4.62),(x+.613,4.62),(x+.613,4.293)]
        edge += [(x+.3065+.3065*cos(t),4.293-.176*sin(t))
                 for k in range(1,21) for t in (pi*k/20,)]
        prism('Scalloped canvas',edge,.023,mat,(0,9.72,0),b=.007,rot=X)
        tube('Piped hem',[(a,9.702,b+.024) for a,b in edge[2:]],.009,cream)
    return wood


def drape():
    group('16 • Closing hours')
    root = obj('Silk partition',None,(-9.4,6.38,0))
    # The same window is open for the approach. Draw the curtain while facing
    # into the clock, to make an unlettered shadowed area for the end titles.
    keyset(root, 'location',[(199,(-9.4,6.38,0)),(311,(1.273,6.38,0))])
    linen = paint('Velvet • blue-black','102a31',.756,grain=28,alt=('1a3838',.31))
    pin = Shader(linen).bsdf.inputs
    pin['Sheen Weight'].default_value = .114
    pin['Sheen Tint'].default_value = color('114555')
    pin['Specular IOR Level'].default_value = .081
    gold = paint('Old gold • braid','b66a28',.52,.37,.18)
    def pleat(x,z):
        return (x+.087*sin(.65*x+.741*z),.115*sin(x*4.32+.22*z)+
                .049*sin(7.873*x+.15*z)-.062*cos(2.784*x-.03*z),z)
    verts=[pleat(-14+j*14/380,-1+i*10/58) for i in range(59) for j in range(381)]
    faces=[(idx,idx+1,idx+382,idx+381) for i in range(58) for j in range(380)
           for idx in (381*i+j,)]
    mesh('Café curtain',verts,faces,linen,parent=root,smooth=True)
    for u in (-.15,-.096,-.03):
        tube('Hand braid',[(x,y-.006,z) for i in range(59)
                          for x,y,z in (pleat(u,-1+i*10/58),)],.009,gold,root)


def sky():
    group('17 • Beyond the casement')
    canvas = paint('Apricot sunrise to indigo', 'ae6559')
    g = Shader(canvas)
    v = g.coord('Object',-2400)
    z = g.component(v,2,-2170)
    height = g.math('MULTIPLY_ADD',z,.038,-1920)
    height.node.inputs[2].default_value = .49
    dawn = g.map(height,[(0.,'da5e30'),(.47,'ff9b3e'),(.584,'ffc97a'),(.67,'f59a67'),
                         (.796,'9d7192'),(.91,'434974'),(1.,'2c3c60')],-1690,490)
    dusk = g.map(height,[(0,'ca3823'),(.34,'ff8034'),(.424,'f98b51'),(.492,'ab5260'),
                         (.587,'423961'),(.697,'233354'),(.86,'0d1d38'),(1,'061a32')],-1690,110)
    blend = g.tint(dawn,dusk,0.,x=-1420,y=230)
    keyset(blend.node.inputs[0],'default_value',[(134,0.),(304,1.)])
    mist = g.vector('MULTIPLY', v,(.75,.3,7.3),-2140,-315)
    clouds = g.noise(mist,.13,4.2,.61,-1920,-290)
    vein = g.map(clouds,[(.41,'000000'),(.536,'030303'),(.644,'4a4a4a'),(.763,'959595')],
                 -1690,-300)
    hue = g.tint(blend,'f3816a',vein,x=-1160,y=260)
    # The halo scales are expressed in world units on the distant sky, so they
    # stay anchored to the sun's and moon's positions throughout the pullback.
    light = g.vector('DISTANCE',v,(-4.9,35.,5.03),-1800,-640)
    a = g.math('MULTIPLY',light,.051,-1470,-650)
    sun = g.map(a,[(.059,(19,13,7,1)),(.064,(3.7,1.78,.49,1)),(.156,(1.5,.65,.167,1)),
                  (.38,(.462,.12,.021,1)),(.88,(.0,.0,.0,1))],-1240,-510)
    day = g.tint(hue,sun,1,'ADD',-900,230)
    keyset(day.node.inputs[0],'default_value',[(114,1.),(300,0.)])
    moonpos = (15.62,35.,2.85)
    dist = g.vector('DISTANCE',v,moonpos,-1440,-870)
    moon = g.map(g.math('MULTIPLY',dist,.109,-1220,-940),
                 [(0.,(.78,.44,.22,1)),(.112,(.43,.229,.11,1)),(.18,(.19,.083,.041,1)),
                  (.36,(.037,.021,.018,1)),(.82,(0.,0.,0.,1))],-972,-695)
    night = g.tint(day, moon,0.,'ADD',-620,195)
    amount = g.luminous(night)
    keyset(night.node.inputs[0],'default_value',[(184,0.),(300,1.)])
    keyset(amount.inputs[1],'default_value',[(1,1.36),(245,1.2),(328,1.324),(522,.698)])
    backdrop = mesh('Painted sky',[(x,35,z) for z in (-60,60) for x in (-154,154)],
                    [(0,1,3,2)],canvas)
    backdrop.visible_shadow=False
    moonshade = paint('Moon • porcelain ash','fff7e6')
    g = Shader(moonshade)
    mare = g.noise(g.coord(),1.68,5.6,.624)
    body = g.luminous(g.map(mare,[(.302,'c6a377'),(.493,'f1dca8'),(.64,'fff8da')]),3.5)
    keyset(body.inputs[1],'default_value',[(300,2.7),(375,2.9),(528,3.66)])
    # The pearl moves across the sky as the evening deepens.
    luna = ball('Full moon',(14.83,31,3.2),1.188,moonshade,n=96)
    luna.visible_shadow=False
    keyset(luna,'location',[(274,(14.83,31,1.6)),(382,(14.83,31,3.035)),(543,(14.83,31,3.26))])
    keyset(luna,'scale',[(240,(.0001,)*3),(292,(1.,)*3)])
    return luna


def rooftops():
    """Several rows of real silhouettes and window lights at different depths."""
    rng = Random(1219)
    rand = rng.uniform
    tones = [glow('Skyline • '+c,c,[(1,.99),(290,.46),(524,.338)])
             for c in ('ba6452','8d4750','7d424d','56313c','36283b','202539','12243c','182838')]
    windows = [glow('Shutter • '+c,c,[(1,.41),(283,.81),(394,k),(528,k*1.24)])
               for c,k in [('ffa439',3.8),('ffdda3',4.9),('f56226',1.56),('84b6ce',.97)]]
    for depth, y in enumerate((29.4,24.6,19.2,14.8)):
        x = -17
        coords, faces, slots = [],[],[]
        def panel(points, tone):
            faces.append(tuple(range(len(coords),len(coords)+len(points))))
            slots.append(tone)
            coords.extend(points)
        while x < 41:
            w = rand(.834,2.42)
            z = rand(.41,2.86)-depth*.855
            # The occupied left-hand skyline is higher at sunrise.
            if x < 3:
                z += 1.117
            layer = 2*depth+rng.randrange(2)
            panel([(x,y,-17),(x+w,y,-17),(x+w,y,z),(x,y,z)],layer)
            if rng.random()<.686:
                panel([(x-.07,y,z),(x+w+.07,y,z),(x+w*.494,y,z+rand(.27,.84))],layer)
            if rng.random()<.25:
                panel([(a,y,b) for a,b in [(x+.3,z),(x+.48,z),(x+.48,z+.798),
                                            (x+.3,z+.798)]],layer)
            for i in range(7):
                for j in range(max(1,int((w-.224)//.409))):
                    if rng.random()<.58:
                        continue
                    left = x+.202+j*.409
                    hi = z-.24-.506*i
                    panel([(a,y-.043,b) for a,b in [(left,hi-.233),(left+.139,hi-.233),
                                                    (left+.139,hi),(left,hi)]],
                          len(tones)+rng.randrange(len(windows)))
            x+=w-.02
        facade = mesh('Row of houses',coords,faces,tones+windows)
        facade.visible_shadow=False
        for face, index in zip(facade.data.polygons,slots):
            face.material_index=index
    # A few light strings, placed well behind the spectacle of the globe.
    wiremat=paint('Festoon cord','2a191c',.64)
    bulbs=[glow('Terrace • '+c,c,[(1,.68),(285,1.6),(377,p),(528,p*1.25)])
           for c,p in [('ff962c',7.7),('ffda93',9.1),('f35228',4.5)]]
    for row in range(2):
        y = 12.34+2.60*row
        cable=[]
        for j in range(32):
            x = -4.53+j*.733+row*.297
            z = 1.22-.63*row+.63*cos(x*.461+row*1.77)
            cable.append((x,y,z))
            if rng.random()>.18:
                r = rand(.032,.081)
                ball('Patio light',(x,y,z-.078),r,rng.choice(bulbs),n=12,scale=(1,1,1.24))
        tube('Patio light cord',cable,.009,wiremat,detail=1)


def lights(scene):
    group('18 • Dawn to supper')
    world = scene.world = bpy.data.worlds.new('Daylight')
    keyset(world,'color',[(1,(.187,.229,.298)),(129,(.262,.278,.35)),(182,(.169,.165,.222)),
                          (313,(.104,.142,.227)),(515,(.051,.084,.168))])
    sun = bpy.data.lights.new('Sundial • daylight','SUN')
    sun.color=color('ffbb67')[:3]
    sun.angle=radians(5.2)
    ob = obj('Sun path',sun)
    # Actual azimuth sweeps over the dial. Three additional dawns during the
    # page turns suggest a timelapse before the final light falls on the tray.
    keys = [(1,-143,14,2.98), (92,-131,21,3.4), (104,-108,24,3.71),
            (134,2,73,2.21),(168,111,25,3.25),(190,134,13,2.12),
            (199,151,4,0.),(207,235,14,1.59),(218,360,63,2.45),(229,490,14,1.52),
            (234,540,5,0.),(243,614,20,1.84),(251,720,67,2.54),(261,840,18,1.54),
            (268,900,8,0.),(280,950,30,1.67),(297,1080,61,2.53),
            (343,1189,27,2.89),(389,1210,16,1.94),(523,1215,10,1.22)]
    for f in range(1,529,2):
        a, alt, power = spline(f,keys)
        x,y = radians(a),radians(alt)
        ob.rotation_euler = (-V((sin(x)*cos(y),-cos(x)*cos(y),sin(y)))).to_track_quat(
            '-Z','Y').to_euler('XYZ',ob.rotation_euler)
        hue=V(color('ff9a4f')[:3]).lerp(V(color('fff1d1')[:3]),ramp(alt,9,67))
        sun.color = hue
        sun.energy = power
        key(ob,f,'rotation_euler')
        key(sun,f,'energy','color')
    lamp('Softbox • key',(-4.77,-4.66,7.38),(5.56,3.76),'ffeac8',
         [(1,932),(125,796),(184,742),(276,775),(352,265),(528,128)],(0,0,.58))
    lamp('Glass light',(5.6,4.07,5.71),(3.,3.2),'ffb464',
         [(1,775),(143,949),(217,728),(286,782),(344,174),(395,88)],(0,0,.73),False)
    lamp('Cool card',(4.72,-2.414,4.375),(2.63,4.12),'b9e5ff',
         [(1,347),(157,326),(317,256),(391,96)],(0,0,.86),False)
    lamp('Window • plane',(-7.02,5.149,5.439),(1.1,3.4),'ffab4e',
         [(1,633),(38,508),(80,102),(118,0)],(-3.49,5.13,2.91),False)
    lamp('Paper bounce',(-2.3,1.5,1.7),(2.,1.87),'ffcd85',
         [(1,119),(22,73),(54,22),(68,0)],(-4.1,5.08,2.68),False)
    lamp('Stove • silk',(2.18,-5.6,7.88),(5.6,5.33),'ffeacb',
         [(1,0),(256,0),(320,221),(358,848),(514,962)],(6.1,.6,2.19))
    lamp('Supper • amber',(10.74,5.82,8.72),(3.15,5.91),'ffba6f',
         [(1,0),(159,36),(261,84),(335,1268),(421,1644)],(6.02,1.,2.99))
    lamp('Supper • cool edge',(12.55,-4.13,5.24),(3.21,5.78),'c4e7ff',
         [(1,0),(250,0),(340,348),(401,581)],(6.12,.28,2.11),False)
    lamp('Globe • kicker',(2.68,5.56,6.9),(1.2,3.27),'ffb957',
         [(1,0),(295,0),(349,508),(412,833)],(5.97,3.7,3.2))
