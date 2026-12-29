"""White Beach, a motorised relief map. Blender 5.3, no render-time dependencies."""
import json
from math import cos, pi, radians, sin, sqrt, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--')+1:]
src, minis, target = [Path(a).resolve() for a in args[:3]]
plan = json.loads(src.read_bytes())
R = random.Random(353)
U, choice = R.uniform, R.choice
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
s = bpy.context.scene
s.name = 'White Beach  •  447 metres'
s['map'] = plan['credit']+' · '+plan['stamp']
s['map_sha256'] = plan['map_sha256']
s['scale'] = '100 ground metres per unit. Diagrammatic elevations, towers, palms and boats.'
s['route'] = 'Two brands · fieldcheck · v1.7.0'
s.render.engine = 'CYCLES'
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 3840, 2160, 100
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.render.fps = 24
s.render.film_transparent = False
s.render.use_stamp = False
s.render.use_stamp_filename = False
s.render.use_persistent_data = True
s.render.threads_mode = 'FIXED'
s.render.threads = 2
s.frame_start, s.frame_end = 1, 384
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.view_settings.exposure = -.14
s.cycles.max_bounces = 5
s.cycles.diffuse_bounces = 2
s.cycles.glossy_bounces = 3
s.cycles.samples = 24
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = .055
s.cycles.use_denoising = True
s.cycles.sample_clamp_indirect = 4
s.cycles.blur_glossy = .5
s.world = bpy.data.worlds.new('Midday bounce')
s.world.color = (.417, .515, .655)


def rgb(c):
    return tuple((n/255)**2.2 for n in bytes.fromhex(c)) + (1,)


def material(name, c, rough=.5, metal=0., coat=.0, grain=None, glow=0):
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    bsdf = tree.nodes['Principled BSDF']
    m.diffuse_color = bsdf.inputs['Base Color'].default_value = rgb(c)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Coat Weight'].default_value = coat
    if glow:
        bsdf.inputs['Emission Color'].default_value = rgb(c)
        bsdf.inputs['Emission Strength'].default_value = glow
    if grain:
        f, d, t = grain
        tx = tree.nodes.new('ShaderNodeTexNoise')
        tx.location = (-585, -85)
        tx.inputs['Scale'].default_value = f
        tx.inputs['Detail'].default_value = 2.2
        tx.inputs['Distortion'].default_value = 1.5
        space = tree.nodes.new('ShaderNodeTexCoord')
        space.location = (-850, -85)
        tree.links.new(space.outputs['Object'], tx.inputs['Vector'])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-255, -80)
        bump.inputs['Distance'].default_value = d
        bump.inputs['Strength'].default_value = t
        tree.links.new(tx.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def palette(name, colors, *params):
    return [material(f'{name} {i+1:02}', c, *params) for i, c in enumerate(colors.split())]


def chapter(name):
    global col
    col = bpy.data.collections.new(name)
    s.collection.children.link(col)


def add(name, data=None, loc=(0,0,0), parent=None):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def fillet(obj, width, segments=2):
    if width:
        modifier = obj.modifiers.new('Cut edge', 'BEVEL')
        modifier.width = width
        modifier.segments = segments
        modifier.limit_method = 'ANGLE'
        modifier.angle_limit = radians(27)
        modifier.harden_normals = True
        modifier.use_clamp_overlap = False
        obj.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
    return obj


def circle(x, y, r, n=48):
    return [(x+r*cos(tau*i/n), y+r*sin(tau*i/n)) for i in range(n)]


class Mesh:
    def __init__(self):
        self.vertices, self.faces, self.indices, self.mats = [], [], [], []

    def index(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, v, m):
        self.faces.append(list(range(len(self.vertices), len(self.vertices)+len(v))))
        self.vertices.extend(v)
        self.indices.append(self.index(m))

    def block(self, ring, low, high, m, top=None):
        j, n = len(self.vertices), len(ring)
        self.vertices.extend((x, y, z) for z in (low, high) for x, y in ring)
        self.faces.extend([list(range(j+n-1, j-1, -1)), list(range(j+n, j+2*n))])
        mat = self.index(m)
        self.indices.extend([mat, self.index(top or m)])
        for i in range(n):
            a, b = j+i, j+(i+1)%n
            self.faces.append([a,b,b+n,a+n])
            self.indices.append(mat)

    def make(self, name, bevel=0, segments=2, smooth=False, parent=None):
        if not self.vertices:
            return
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.vertices, [], self.faces)
        for m in self.mats:
            data.materials.append(m)
        for p, i in zip(data.polygons, self.indices):
            p.material_index = i
            p.use_smooth = smooth
        data.update()
        ob = add(name, data, parent=parent)
        return fillet(ob, bevel, segments)


def extrude(name, rings, a, b, mat, bevel=0, segments=2, parent=None):
    obj = Mesh()
    for ring in rings:
        obj.block(ring, a, b, mat)
    return obj.make(name, bevel, segments, parent=parent)


def curves(name, rows, mat, r=.01, parent=None, resolution=2):
    d = bpy.data.curves.new(name, 'CURVE')
    d.dimensions = '3D'
    d.bevel_resolution = resolution
    d.bevel_depth = r
    d.materials.append(mat)
    d.use_fill_caps = True
    for row in rows:
        line = d.splines.new('POLY')
        line.points.add(len(row)-1)
        for p, xyz in zip(line.points, row):
            p.co = (*xyz[:3], 1)
            if len(xyz)==4:
                p.radius = xyz[3]
    return add(name, d, parent=parent)


def tube(name, row, mat, r, parent=None):
    return curves(name, [row], mat, r, parent)


def disk(name, x,y,z,r,h,m, parent=None, bevel=.002, n=88):
    return extrude(name,[circle(x,y,r,n)],z,z+h,m,bevel,3,parent)


def text(name, word, pos, size, mat, rot=(0,0,0), depth=.002):
    d = bpy.data.curves.new(name, 'FONT')
    d.body = word
    d.align_x = 'CENTER'
    d.align_y = 'CENTER'
    d.size = size
    d.extrude = depth
    d.bevel_depth = depth*.5
    d.bevel_resolution = 2
    d.materials.append(mat)
    ob = add(name, d, pos)
    ob.rotation_euler = rot
    return ob


brass = material('Sunlit brass','e6a453',.25,.82,.22)
gold = material('Pale gilt','ffcb68',.22,.77,.28)
patina = material('Petrol enamel','143b40',.26,.1,.45)
trim = material('Off-white enamel','fff9ed',.29,.08,.3)
scarlet = material('Tomato red','e4002b',.27,0,.35)
yellow = material('Mango yellow','ffbc0d',.24,0,.45)
orange = material('Papaya','fe692c',.28,.05,.23)
sapphire = material('Blue sail','0a689a',.29,.05,.16)
turq = material('Pool tiles','4dcecf',.13,0,.8)
milk = material('Milk glass','fffbee',.39,0,.18)
paper = material('Alabaster paper','f3e7d3',.67,0,.06,(88,.008,.38))
sand = material('Powder sand','ffdd97',.68,0,.04,(67,.009,.46))
grass = material('Pistachio','98bc66',.63)
path = material('Boardwalk','d5a274',.55)
land = material('Carved limestone','eed5a8',.71,0,0,(59,.005,.34))
sea = palette('Lagoon','066397 027faf 009eba 16bac5 4bd2cd 9ee9db',.31,0,.21,(13,.009,.38))
foam = material('Surf','edfffa',.32,0,.18)
surf = material('Crest','92edde',.31,0,.1)
chapter('01  /  Pendant case')
base = plan['plate']
extrude('Oak table', [[(-150,-150),(150,-150),(150,150),(-150,150)]],-.71,-.368,paper)
extrude('Underside', base,-.368,-.251,patina,.032,5)
extrude('Gilt binding',base,-.298,-.231,brass,.008,3)
extrude('Lacquer body',base,-.244,-.038,patina,.012,4)
extrude('Second binding',base,-.064,-.013,gold,.009,4)
extrude('Ivory inset',base,-.027,.0,trim,.004,3)
text('Inset lettering','B O R A C A Y    /    W H I T E    B E A C H', (0,-3.213,-.147),.105,gold,(pi/2,0,0))
for i,x in enumerate([-2.51,2.51]):
    for j in range(3):
        tube(f'Inlay {i}.{j}',[(x+j*.08,-3.214,-.193),(x+j*.08,-3.214,-.106)],gold,.014)
chapter('02  /  Reef and grains')
extrude('Sea', plan['water'], -.015, .006, sea[0], .003)
for i, layers in enumerate(plan['shoals']):
    extrude(f'Depth layer {i+1}', layers, .005, .008+.0025*i, sea[i+1], .0008)
extrude('Island',plan['land'], .004, .055, land,.003,2)
extrude('White Beach',plan['sand'],.053,.064,sand,.0014)
extrude('Resort garden',plan['parks'],.055,.058,grass)
extrude('Pools • coping',plan['pools'],.057,.065,trim)
extrude('Water surfaces',plan['pools'],.064,.068,turq,.001)
curves('Foam line', [[(*p,.035) for p in v]for v in plan['coast']],foam,.019)
for i,line in enumerate(plan['ripples'][:5]):
    curves(f'Foam {i+1}', [[(*p,.024 if i<2 else .018) for p in line]],surf,.0045 if i<3 else .003)
for layer, mat, radius, height in [('main',trim,.047,.034),('road',paper,.033,.044),('path',path,.009,.063)]:
    curves(layer, [[(*p,height) for p in v]for v in plan[layer]],mat,radius)


chapter('03  /  Station 2')
eaves = palette('Pitched tile','a5472c d66c4a e58b51 659591 457482 5c9090 d49663 e27a4d',.52)
facades = palette('Plaster','fffae6 ffefcb fff4e2 ebf4e5 f8deb9 dccdb2',.68)
portholes = palette('Shade','377275 6e9f9b 3b6d70 8db4b1',.22,.08,.25)
houses, windows, roofs = Mesh(), Mesh(), Mesh()
for ring, levels in plan['buildings']:
    z = .064+levels*.035
    houses.block(ring, .053, z, choice(facades))
    roof = choice(eaves+[milk]*8+[land]*4)
    roofs.block(ring, z-.001, z+.011, milk, roof)
    rect = len(ring)==4
    lengths = [(Vector(a)-Vector(b)).length for a,b in zip(ring, ring[1:]+ring[:1])]
    if rect and min(lengths)>.048 and roof in eaves:
        c = [Vector((*p, z+.011))for p in ring]
        if lengths[0] > lengths[1]:
            c = c[1:]+c[:1]
        h = min(.034, min(lengths)*.42)
        a, b, c1, d = c
        mid = (a+b+c1+d)*.25
        x1, x2 = [pt.lerp(mid,.28)+Vector((0,0,h)) for pt in ((a+b)*.5,(c1+d)*.5)]
        for face in [(a,b,x1),(b,c1,x2,x1),(c1,d,x2),(d,a,x1,x2)]:
            windows.face(face,roof)
    for a,b,span in zip(ring,ring[1:]+ring[:1],lengths):
        if span < .05:
            continue
        unit = (Vector(b)-Vector(a))/span
        side = Vector((unit.y,-unit.x))
        for i in range(int(span/.037)):
            cx = Vector(a).lerp(Vector(b),(i+.5)/int(span/.037))+side*.00065
            for j in range(levels):
                u = z-.035*j-.008
                p, q = cx-unit*.01,cx+unit*.01
                windows.face([(*p,u-.017),(*q,u-.017),(*q,u),(*p,u)],choice(portholes))
houses.make('Hotels  /  generalised levels',.0018)
roofs.make('Penthouses',.0018)
windows.make('Shade and ridgelines')
chapter('04  /  Trade winds')
leaf = palette('Coconut','0a7254 359545 78ac30 8cbc45 389955 126f47 217748 48893b',.47)
stems = palette('Coco bark','946147 976744 b8844f',.63)
fronds, boles = Mesh(), [[], [], []]
for i,(x,y) in enumerate(plan['trees']):
    row = []
    height = U(.065,.185)
    shift = Vector((U(-.03,.03),U(-.03,.03),0))
    for a in range(8):
        t = a/7
        top = Vector((x,y,.053+t*height))+shift*t*(1.9-t)
        row.append([*top,1-.42*t])
    choice(boles).append(row)
    rotation = U(0,tau)
    # Curved fronds have a folded centre, asymmetrical crowns and pointed tips.
    for j in range(11):
        theta = rotation + 2.4*j + U(-.19,.19)
        direction = Vector((cos(theta),sin(theta),0))
        perp = Vector((-sin(theta),cos(theta),0))
        reach = U(.36,.61)*height
        color = choice(leaf) if j<8 else choice(leaf[1:4])
        droop = U(.18,.46) if j<8 else U(-.43,-.12)
        for k in range(6):
            t = k/5
            ridge = top+direction*reach*t+Vector((0,0,reach*(.3*sin(pi*t)-droop*t*t)))
            half = (.001+.19*sin(pi*t)**.79)*reach
            left = ridge+perp*half-Vector((0,0,half*.54))
            right = ridge-perp*half-Vector((0,0,half*.63))
            if k:
                fronds.face([last, ridge,left,l],color)
                fronds.face([r,right,ridge,last],color)
            l, last, r = left,ridge,right
fronds.make('Windward palms')
for i,rows in enumerate(boles):
    curves(f'Stand {i+1}',rows,stems[i],.0055,resolution=0)
parasols, stalks = Mesh(), []
cx = plan['coast'][0]
for a,b in zip(cx,cx[1:]):
    d = Vector(b)-Vector(a)
    p = d.normalized()
    normal = Vector((-p.y,p.x))
    for j in range(int(d.length/.105)):
        pt = Vector(a)+p*(.06+j*.105)+normal*U(.061,.089)
        if pt.x < -2.83 or pt.x > 2.82 or min((Vector(pin)-pt).length for pin in plan['pins']) < .17:
            continue
        stripe = choice([orange,scarlet,scarlet,yellow,sapphire])
        stalks.append([(*pt,.06),(*pt,.113)])
        ring = circle(*pt,.039,12)
        for k,(c,d2) in enumerate(zip(ring,ring[1:]+ring[:1])):
            parasols.face([(*pt,.117),(*c,.099),(*d2,.099)],milk if k%2 else stripe)
parasols.make('Parasols')
curves('Bamboo parasol poles',stalks,path,.0022,resolution=0)

chapter('05  /  Paraw')
rope = material('Cable','695451',.65)
blue = material('Royal trim','204981',.31,0,.23)
# Each twin outrigger sits on the water. Compound curvature across both sails.
def paraw(name, x,y, scale, theta, stripe, waterline=.014):
    keel = add(name,None,(x, y, waterline))
    keel.empty_display_size = .12
    keel.rotation_euler[2] = radians(theta)
    keel.scale = (scale,)*3
    hull = Mesh()
    for wing in [0,1,-1]:
        wide = .043 if not wing else .009
        prev = None
        for j in range(21):
            t = j/10-1
            h = .054 if not wing else .011
            f = .92+.08*cos(pi*t)
            y0 = wing*.17
            section = [(t*(.272-.032*abs(wing)),y0+wide*side*(.064+.94*(1-t*t)),
                        h*(z*f+.46*t**4)) for side,z in ((-1,.92),(-.81,.14),(0,-.15),(.81,.14),
                                                          (1,.92), (1,1),(-1,1))]
            if j:
                for k in range(7):
                    q = (k+1)%7
                    m = milk if k<4 else (path if k==5 and not wing else stripe)
                    hull.face([prev[k],prev[q],section[q],section[k]],m)
            prev = section
    hull.make('Hull and outriggers',parent=keel)
    for pos in (-.123,.125):
        tube('Bamboo brace', [(pos,i,z)for i,z in ((-.172,.01),(-.133,.041),(0,.06),(.133,.041),(.172,.01))],
             trim,.0055,keel)
    tube('Spar',[(-.03,0,.035),(-.057,0,.55)],rope,.005,keel)
    tube('Sheets',[(-.258,0,.066),(-.058,0,.54),(.268,0,.064)],rope,.00125,keel)
    tube('Boom',[(-.194,-.07,.095),(-.032,.0,.075)],rope,.003,keel)
    sails = Mesh()
    for side in (-1,1):
        for j in range(24):
            t = j/23
            base = Vector((-.032,-.003,.076 if side<0 else .106))
            tip = Vector((-.206,-.072,.095)) if side<0 else Vector((.255,0,.076))
            cap = Vector((-.071,0,.501)) if side<0 else Vector((-.047,0,.523))
            span = []
            for k in range(9):
                v = k/8
                q = base.lerp(tip, v).lerp(cap, t)
                q.y -= .048*sin(pi*v)*(1-t)**.6
                span.append(q)
                if j and k:
                    m = stripe if (j<7 or 8<j<13 or 18<j) else milk
                    if side==1:
                        m = milk if (j<11 or 15<j) else stripe
                    sails.face([last[k-1],last[k],q,span[k-1]],m)
            last = span
    sails.face([(-.062,0,.55),(-.151,.019,.531),(-.062,0,.512)],scarlet)
    sails.make('Lateen rig',parent=keel)
    wake = []
    for q in [-1,1]:
        for i in range(11):
            t = U(-.34,.095)
            side = q*(U(.033,.066)+.11*max(0,-t))
            wake.append([(t,side,.012,.05),(t+.065,side*.93,.013,.93),(t+.12,side*.87,.012,.05)])
    curves('Spindrift',wake,foam,.0028,parent=keel,resolution=1)
    return keel


hero_boat = paraw('Amihan',.305,-2.09,1.04,17,yellow,.011)
paraw('Reef',1.68,-1.15,.72,-143,scarlet)
paraw('Current',-.96,-2.39,.46,39,blue)
paraw('Blue hour',2.19,-2.31,.44,69,milk,.007)
swell = []
for i in range(760):
    x,y = U(-2.64,2.75),U(-3.131,.03)
    if y > -.08+.49*x-1.17 or y < -.54-x*.912-4:
        continue
    length = U(.012,.103)
    z = U(.012,.022)
    w = U(.25,.92)
    swell.append([(x,y,z,.01),(x+length*.45,y+.014,z+.0008,w),(x+length,y+.03,z,.01)])
curves('Light on water',swell,surf,.0031,resolution=1)


chapter('06  /  Mechanical markers')
# Append local food sculpts once. Instanced twice for the double stop.
with bpy.data.libraries.load(str(minis),link=False) as (found,selected):
    selected.collections = ['01 · Double sesame','02 · Crispy bucket']
sculpts = selected.collections
for group in sculpts:
    for ob in group.objects:
        if ob.parent is None:
            assert ob.name.startswith('Turntable')
            ob.animation_data_clear()
            ob.location = (0.,0.,0.)
            ob.rotation_euler = (0.,0.,0.)
    group.instance_offset = (0,0,0)
    print('Sculpt',group.name,len(group.objects))
pins = plan['pins']
red = material('Carmine route','e4002b',.235,.08,.36,glow=.15)
sun = material('Saffron route','ffbc0d',.227,.24,.48,glow=.14)
light = material('Beacon','fff399',.31,.1,.26,glow=1.95)


def motion(obj, field, values):
    for frame, value in values:
        setattr(obj,field,value)
        obj.keyframe_insert(data_path=field,frame=frame)


# The tethered yellow paraw rocks subtly about its waterline.
for frame in range(1,386,4):
    t = (frame-1)/24
    hero_boat.rotation_euler = (.026*sin(t*3.82),.012*cos(t*2.34),radians(17)+.023*sin(t*2.77))
    hero_boat.keyframe_insert(data_path='rotation_euler',frame=frame)
    hero_boat.location = (.265+.04*sin(t*1.58),-2.093,.011+.0031*sin(t*3.39))
    hero_boat.keyframe_insert(data_path='location',frame=frame)
for i,(x,y) in enumerate(pins):
    f = [97,193,241][i]
    first = f-16
    accent = yellow if i<2 else scarlet
    station = add(f'PH-{i+1:02}  /  {plan["visits"][i]["seq"]}',None,(x,y,0))
    station.empty_display_size = .115
    station['store_id'] = plan['visits'][i]['id']
    station['leg_m'] = float(plan['visits'][i]['leg_km'])*1000
    disk('Anchor',0,0,.057,.118,.028,brass,station)
    disk('Top bearing',0,0,.082,.095,.022,accent,station)
    # Single post supports a round porcelain plate at route height.
    disk('Riser',0,0,.092,.048,.281,gold,station)
    disk('Collar',0,0,.276,.082,.065,brass,station,.008)
    platter = add('Service',None,(0,0,.329),station)
    platter.empty_display_size = .1
    platter.scale = ((.93 if i==0 else .766),)*3
    disk('Saucer',0,0,-.002,.406,.084,accent,platter,.018)
    disk('Brass rim',0,0,.070,.417,.024,gold,platter,.008)
    disk('Marker top',0,0,.084,.391,.02,trim,platter,.007)
    ring = [(*pt,.103)for pt in circle(0,0,.361,91)]
    tube('Glaze',ring+[ring[0]],accent,.008,platter)
    food = add('Double sesame' if i<2 else 'Crispy bucket',None,(0,0,.100),platter)
    food.empty_display_size = .12
    food.instance_type = 'COLLECTION'
    food.instance_collection = sculpts[int(i==2)]
    food.scale = ((.244 if i<2 else .234),)*3
    motion(station,'scale',[(first,(.0001,)*3),(f,(1.,1.,1.)),(f+4,(1.015,)*3),(f+11,(1.,)*3)])
    motion(station,'location',[(first,(x,y,.054)),(f,(x,y,0.))])
    base = (33,-38,10)[i]
    motion(food,'rotation_euler',[(first,(0.,0.,radians(base-47))),
                                   (f+22,(0.,0.,radians(base))),
                                   (384,(0.,0.,radians(base+22)))])
for i in [0,1]:
    a,b = [Vector((*p,.315)) for p in pins[i:i+2]]
    route = []
    for q in range(129):
        t = q/128
        pos = a.lerp(b,t)
        pos.z += (.2 if i==0 else .061)*sin(t*pi)
        route.append(pos)
    f,g = [(110,189),(203,238)][i]
    stem = tube(f'Arc {i+1}',route,sun if not i else red,.028 if not i else .037)
    dark = material('Amber' if not i else 'Berry','963606' if not i else '750518',.29,.14,.35)
    basewire = tube(f'Arc {i+1}  /  lower edge',
                    [(q.x, q.y-.002, q.z-.015) for q in route], dark,.024 if not i else .032)
    # Small travelling reflection on the growing enamel wire.
    spot = add(f'Arc {i+1}  /  glint',None)
    spot.empty_display_size = .03
    for j in range(13):
        c = j/6-1
        r = .054*sqrt(1-c*c)+.0004
        disk('Glimmer',0,0,c*.053,r,.011,(dark if j in (4,5) else light),spot,0,20)
    for frame in range(f,g+1):
        t = (frame-f)/(g-f)
        t = t*t*(3-2*t)
        for wire in [stem,basewire]:
            wire.data.bevel_factor_end = t
            wire.data.keyframe_insert(data_path='bevel_factor_end',frame=frame)
        pos = a.lerp(b,t)
        pos.z += (.2 if i==0 else .061)*sin(t*pi)
        spot.location = pos
        spot.keyframe_insert(data_path='location',frame=frame)
    motion(spot,'scale',[(f,(0.,)*3),(f+4,(1.,)*3),(g-4,(1.,)*3),(g,(0.,)*3)])

chapter('07  /  Afternoon sun')


def lamp(name, loc, color, energy, size, aim, kind='AREA'):
    data = bpy.data.lights.new(name,kind)
    obj = add(name,data,loc)
    obj.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    data.energy = energy
    data.color = rgb(color)[:3]
    if kind=='AREA':
        data.shape = 'DISK'
        data.size = size
    else:
        data.angle = radians(size)
    return obj


lamp('Sun',(-4.9,-1.2,5.5),'ffebcc',3.45,6,(0,0,0),'SUN')
lamp('Softbox',(-3.,-4.,6.),'fff3da',310,5,(0,0,0))
lamp('Reflected sky',(5.,-3.,3.),'c0eaff',95,4,(0,0,0))
lamp('Rim light',(-4.,4.5,4.7),'ffeeda',537,2.52,(0,0,.15)).visible_glossy = False

chapter('08  /  Camera moves')
lens = bpy.data.cameras.new('Macro prime')
cam = s.camera = add('Miniature unit',lens)
lens.dof.use_dof = True
lens.dof.aperture_blades = 8
lens.clip_start = .012
lens.clip_end = 230
# frame, focus X Y Z, horizontal field on the subject plane, azimuth, elevation,
# focal length and f-stop. Independent cuts use consecutive frames.
moves = [
    ('Outrigger',[
        (1,.07,-2.08,.234,1.57,-119,19,86,4.6),
        (46,.087,-1.932,.194,1.85,-105,23,76,4.7),
        (78,.107,-1.721,.155,2.53,-91,35,70,5.1)]),
    ('Double sesame',[
        (79,-2.02,1.024,.402,2.29,-73,40,75,4.5),
        (101,-1.847,1.119,.614,2.065,-83,23,71,4.2),
        (130,-1.696,1.01,.595,2.334,-92,20,78,4.7),
        (151,-.775,.725,.504,2.97,-100,34,77,4.9),
        (176,.838,.121,.376,2.696,-105,38,74,5.4),
        (192,1.278,.097,.533,2.273,-97,26,78,4.9)]),
    ('The last hundred',[
        (193,1.289,.099,.535,2.276,-96,25.7,80,4.6),
        (220,1.582,.228,.457,2.39,-82,31,75,5.2),
        (243,1.663,.25,.531,2.38,-75,26,79,5.1),
        (268,1.69,.27,.538,2.32,-67,22,82,5.1),
        (288,1.627,.252,.475,2.89,-65,31,80,5.3)]),
    ('White Beach',[
        (289,.13,.426,.343,6.06,-70,40,69,6.3),
        (324,.048,.06,.289,6.596,-79,43,73,6.7),
        (355,.019,-.278,.218,6.87,-86,41,80,7.2),
        (384,.008,-.428,.193,7.04,-90,39,82,7.1)]),
]
for title, keys in moves:
    s.timeline_markers.new(title,frame=keys[0][0])
    for frame,x,y,z,width,az,el,fl,ap in keys:
        h,e = radians(az),radians(el)
        distance = width*fl/lens.sensor_width
        arm = Vector((cos(h)*cos(e),sin(h)*cos(e),sin(e)))*distance
        cam.location = Vector((x,y,z))+arm
        cam.rotation_euler = (-arm).to_track_quat('-Z','Y').to_euler()
        lens.lens = fl
        lens.dof.aperture_fstop = ap
        lens.dof.focus_distance = distance
        for target_id,field in [(cam,'location'),(cam,'rotation_euler'),(lens,'lens'),
                                (lens.dof,'focus_distance'),(lens.dof,'aperture_fstop')]:
            target_id.keyframe_insert(data_path=field,frame=frame)
s.render.filepath = '//frames/white-beach-'
s.frame_set(359)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == 'FILE_BROWSER' and space.params:
                space.params.directory = b'//'
            if space.type == 'VIEW_3D':
                space.region_3d.view_perspective = 'CAMERA'
                space.overlay.show_overlays = False
                space.shading.color_type = 'MATERIAL'
                space.shading.light = 'STUDIO'
                space.shading.show_cavity = True
# Remove Blender's append history, including non-operative weak file paths.
for group in (bpy.data.collections,bpy.data.meshes,bpy.data.materials):
    for block in list(group):
        if block.library_weak_reference:
            name = block.name
            local = block.copy()
            block.user_remap(local)
            group.remove(block)
            local.name = name
for lib in list(bpy.data.libraries):
    assert not lib.users_id
    bpy.data.libraries.remove(lib)
bpy.data.orphans_purge(do_recursive=True)
assert not bpy.data.libraries and not bpy.utils.blend_paths()
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
print('Created',target,len(s.objects),'objects')
