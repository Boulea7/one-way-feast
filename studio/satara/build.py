"""A tape measure over Satara · 20 s, 24 fps. Run in Blender 5.3 background mode."""
from math import cos, sin, sqrt, atan2, radians, pi, tau, hypot
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure
import vehicles

args = sys.argv[sys.argv.index('--')+1:]
target = Path(args[0]).resolve()
minis = HERE.parent / 'food/miniatures.blend'
plan = measure.plan(*[Path(t) for t in args[1:2]])
R = random.Random(3134)
U, choice = R.uniform, R.choice
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
s = bpy.context.scene
s.name = 'NH48  ·  Satara'
s['map'] = 'Road alignments © OpenStreetMap contributors, ODbL 1.0. Foursquare OS + KFC India references.'
s['scale'] = '1 m / unit. Illustrative architecture, vehicles, landscape and road widths.'
s['separation_m'] = plan['length']
s['point_ids'] = ', '.join(plan['ids'])
s['edition'] = 'v1.8.0'
s.render.engine = 'CYCLES'
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 3840, 2160, 100
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.render.fps = 24
s.render.film_transparent = False
s.render.use_stamp = False
s.render.use_stamp_filename = False
s.render.use_persistent_data = True
s.render.use_motion_blur = True
s.render.motion_blur_shutter = .29
s.render.threads_mode = 'FIXED'
s.render.threads = 2
s.frame_start, s.frame_end = 1, 480
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.view_settings.exposure = -.27
s.cycles.max_bounces = 5
s.cycles.diffuse_bounces = 2
s.cycles.glossy_bounces = 3
s.cycles.samples = 24
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = .055
s.cycles.use_denoising = True
s.cycles.sample_clamp_indirect = 4
s.cycles.blur_glossy = .5
s.world = bpy.data.worlds.new('Blue fill')
s.world.color = (.33, .43, .62)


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


def text(name, word, pos, size, mat, rot=(pi/2,0,0), depth=.018, parent=None):
    d = bpy.data.curves.new(name, 'FONT')
    d.body = word
    d.align_x = 'CENTER'
    d.align_y = 'CENTER'
    d.size = size
    d.extrude = depth
    d.bevel_depth = depth*.5
    d.bevel_resolution = 2
    d.materials.append(mat)
    ob = add(name, d, pos, parent)
    ob.rotation_euler = rot
    return ob


def box(name, x, y, z, length, depth, height, mat, bevel=0, parent=None):
    w, t = .5*length, .5*depth
    ob = extrude(name, [[(-w,-t), (w,-t), (w,t), (-w,t)]], 0, height, mat, bevel, 3, parent)
    ob.location = x,y,z
    return ob


def bundle(name, coll, pt, size=1, angle=0, parent=None):
    ob = add(name, None, pt, parent)
    ob.instance_type = 'COLLECTION'
    ob.instance_collection = coll
    ob.empty_display_size = .5
    ob.rotation_euler.z = angle
    ob.scale = (size,)*3
    return ob


def animate(ob, field, waypoints):
    for t,v in waypoints:
        setattr(ob, field, v)
        ob.keyframe_insert(data_path=field, frame=t)


def ellipsoid(batch, pos, scale, mat, sides=10, levels=6):
    # Two triangles per cap segment with welded rings for a smooth silhouette.
    j = len(batch.vertices)
    x,y,z = pos
    w,d,h = scale
    mi = batch.index(mat)
    batch.vertices.append((x,y,z-h))
    for i in range(1,levels):
        v = -pi/2+pi*i/levels
        for k in range(sides):
            a = tau*k/sides
            batch.vertices.append((x+w*cos(v)*cos(a),y+d*cos(v)*sin(a),z+h*sin(v)))
    end = len(batch.vertices)
    batch.vertices.append((x,y,z+h))
    for k in range(sides):
        a,b = j+1+k,j+1+(k+1)%sides
        batch.faces.append([j,b,a])
        for i in range(levels-2):
            batch.faces.append([a,b,b+sides,a+sides])
            a,b = a+sides,b+sides
        batch.faces.append([a,b,end])
        batch.indices.extend([mi]*levels)


def placement(name, x, y, z=0, yaw=0, parent=None):
    ob = add(name, None, (x,y,z), parent)
    ob.empty_display_size = .3
    ob.rotation_euler.z = yaw
    return ob


def line(name, row, mat, r=.02, parent=None):
    return curves(name, [row], mat, r, parent, 2)


def hoop(name, x,y,z, radius, mat, r=.03, parent=None):
    curve = [(*p,z) for p in circle(x,y,radius,72)]
    return line(name, curve+curve[:1], mat, r, parent)


def unit(name, x, y, height, mat, parent=None, r=.08):
    disk(name, x,y,0,r,height,mat,parent,.012,16)


ivory = material('Eggshell','fff5df',.46,.02,.16,(2.3,.06,.11))
cream = material('Cream enamel','fffcf2',.28,.05,.4)
gold = material('Spun brass','e7a247',.28,.78,.4)
yellow = material('Marigold','ffbc0d',.29,0,.4,glow=.13)
red = material('Lacquer red','e4002b',.29,0,.29,glow=.1)
hot = material('Chilli','a81324',.41,.01,.15)
light = material('Soft bulbs','ffe4a6',.23,.07,.17,glow=2.9)
charcoal = material('Graphite','252934',.32,.15,.32)
indigo = material('Midnight sign','15343a',.4,.09,.23)
petrol = material('Teal paint','168f8b',.32,.03,.44)
rim = material('Nickel','bac8bc',.22,.7,.45)
wood = palette('Sandalwood','c27339 7d442e 9b5430 e4a459',.55,0.,0.,(3,.052,.16))
glas = palette('Sky in windows','13525c 13555b 237881 144755',.19,.18,.52)
tarmac = material('Basalt asphalt','48505b',.69,0,0,(2.9,.036,.58))
kerb = material('Concrete','d0c6aa',.61,0,0,(1.8,.045,.3))
terrace = material('Sandstone','e4b880',.61,0,0,(1.6,.046,.37))
terracotta = material('Ochre','c96637',.52)
peach = material('Pavement','edcc9c',.59,0.,0.,(1.9,.05,.24))
turf = material('Dry moss','8fab45',.72,0,0,(2,.07,.69))
hedge = palette('Evergreen','226245 307747 569446 88ab4a',.63)
leaf = palette('Crown','126649 1e6941 3e822b 679e32 b3bc39 649b2e 548e39',.49)
plot = palette('Soil','9ba644 aab444 7c9c39 759c3d 849f42 b8ab40',.61)
hills = palette('Folded hills','548677 60947c 91ad83 7bb0a3 96b9a5 b1c4ae',.71)
pots = palette('Ceramics','f49840 e05428 217974',.32,.08,.22)
roof = palette('Corrugated','eead4e e86137 428c82 c44725',.42)
marigold = palette('Bougainvillea','ed4582 c72155 f7744b ffa605 f9bf08',.47)
trail = material('Copper',"aa6841",.36,.57,.21)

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

chapter('01   |   National Highway 48')
box('Laterite',0,0,-4,640,620,3.96,terracotta)
box('Turf',0,0,-.42,630,610,.42,turf)
road = plan['roads'][0]
theta = road['angle']


def here(u,v,z=0):
    return Vector((cos(theta)*u-sin(theta)*v, road['at']+sin(theta)*u+cos(theta)*v, z))


def roadcoords(x,y):
    return cos(theta)*x+sin(theta)*(y-road['at']), -sin(theta)*x+cos(theta)*(y-road['at'])


axes = []
for i, hw in enumerate(plan['roads']):
    axis = placement('OSM '+hw['way'],0,hw['at'],0,hw['angle'])
    axes.append(axis)
    box('Running surface',0,0,-.075,390,9.2,.145,tarmac,.046,axis)
    for side in [-1,1]:
        box('Fog line',0,side*3.68,.07,383,.15,.019,ivory,.007,axis)
        box('Edge',0,side*4.51,.069,389,.08,.009,kerb,0,axis)
    marks = Mesh()
    for ix in range(-24,25):
        x = ix*7
        marks.block([(x,-.066),(x+2.8,-.066),(x+2.8,.066),(x,.066)],.0705,.082,cream)
    marks.make('Interrupted centreline',.004,1,parent=axis)
    for ix in range(-12,13):
        x = ix*12+4
        if i == 0 and -15 < x < 63:
            continue
        box('Guidepost',x,4.93,0,.21,.20,1.06,ivory,.048,axis)
        box('Black band',x,4.93,.65,.22,.215,.27,charcoal,.019,axis)
        box('Cats eye',x-.115,4.93,.68,.035,.137,.18,yellow,.016,axis)

strip = (plan['roads'][1]['at']-road['at'])*cos(theta)/2
median = axes[0]
box('Median kerb',0,strip,-.04,324,2.1,.35,kerb,.072,median)
box('Median planting bed',0,strip,.28,315,1.82,.12,hedge[1],.045,median)
paint = Mesh()
for j in range(-112,113):
    x = 1.25*j
    for v in [-1,1]:
        y = strip+1.05*v
        paint.block([(x,y-.03),(x+1.235,y-.03),(x+1.235,y+.03),(x,y+.03)],.02,.29,
                    charcoal if j%2 else ivory)
paint.make('Painted kerb stones',.012,1,parent=median)
leaves = Mesh()
for i in range(-75,76):
    x = 1.47*i+.26
    if i % 5 != 0:
        ellipsoid(leaves, (x,strip,.54),(.92,.70,U(.30,.58)),choice(hedge[1:]))
        if i%4 == 2:
            for j in range(8):
                ellipsoid(leaves,(x+U(-.54,.54),strip+U(-.44,.44),U(.81,1.02)),(.15,.13,.16),choice(marigold),6,4)
leaves.make('Median  ·  flowers', smooth=True, parent=median)


def milestone(x, y, number):
    tower = placement('Distance marker  ·  NH48', x,y,.015,radians(-14),median)
    height = 1.78
    box('Marker shoe',0,0,0,1.55,.56,.31,charcoal,.079,tower)
    box('Mineral whitewash',0,0,.24,1.38,.41,height-.24,ivory,.063,tower)
    # The domed upper section is cast separately.
    ring = [(.691*cos(pi*k/32), .69*sin(pi*k/32)) for k in range(33)]+[(-.691,-.16),(.691,-.16)]
    cap = extrude('Yellow crown',[ring],-.22,.22,yellow,.047,3,tower)
    cap.rotation_euler.x = pi/2
    cap.location.z = height
    text('Road','NH 48',(0,-.234,height+.129),.39,charcoal,depth=.012,parent=tower)
    text('District','SATARA',(0,-.224,1.235),.265,indigo,depth=.009,parent=tower)
    text('Reference',number,(0,-.224,.765),.438,indigo,depth=.011,parent=tower)
    for a in (-.53,.53):
        box('Accent',a,-.231,.789,.055,.05,.33,hot,.019,tower)


milestone(28.5,5.47,'MH')
milestone(-55,5.47,'MH')
milestone(94,5.47,'MH')
for x in (-38,-13,62,90):
    unit('Signpost',x,5.3,2.41,indigo,median)
    sign = placement('Chevrons',x,5.3,2.25,-.79,median)
    box('Reflector',0,0,-.59,.90,.114,1.18,yellow,.047,sign)
    for t in (-1,1):
        line('Bend',[(.16,-.068,0),(-.18,-.068,t*.41)],charcoal,.093,sign)

chapter('02   |   Passing traffic')
fleet = {i: vehicles.build(i) for i in ('lorry','auto')}


def motor(kind, path, u, v, speed):
    # Uniform speed on the long straight segment through the set.
    ob = bundle(kind+' · moving',fleet[kind],(u,v,.07),parent=axes[path])
    ob['metres_per_second'] = speed
    animate(ob,'location',[(f,(u+(f-1)*speed/24,v,.07)) for f in (0,482)])
    if kind == 'lorry':
        # Turn the asymmetric brass lugs about the circular, axially symmetric
        # wheels. Vehicle +X, spin about +Y. One revolution per circumference.
        for x in (-2.935,-1.805,2.725):
            hub = placement('Driven axle',x,0,.49,parent=ob)
            metal = Mesh()
            for side in [-1,1]:
                for j in range(5):
                    t = j*tau/5
                    ellipsoid(metal,(.179*cos(t),side*1.231,.179*sin(t)),(.027,.016,.027),
                              rim if j else gold,9,5)
                # Single enamel timing mark, rolling with the rim.
                ellipsoid(metal,(-.252,side*1.216,0),(.038,.014,.036),yellow,10,6)
            metal.make('Animated hub nuts',smooth=True,parent=hub)
            animate(hub,'rotation_euler',[(f,(0.,(f-1)*speed/(24*.49),0.)) for f in (0,482)])

    return ob


truck = motor('lorry',0,2.5,1.83,9.0)
motor('auto',0,-15.8,1.8,8.1)
motor('lorry',0,-114.,-1.8,10.2)
motor('auto',0,-97.,1.8,7.8)
motor('lorry',1,-141,1.71,10.5)
motor('auto',1,-87.,-1.67,8.4)
motor('auto',1,-170,1.64,8.)


chapter('03   |   Roadside forecourt')
# A U-shaped access drive and a continuous paved terrace behind the frontage.
def from_ground(name, xs, height, mat, bevel=.02):
    points = list(xs)
    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points, points[1:]+points[:1]))
    if area < 0:
        points.reverse()
    extrude(name,[points],-.034,height,mat,bevel,2)


def approach(x, y0, y1):
    return (x, road['at']+x*sin(theta)/cos(theta)+y1/cos(theta) if y0 is None else y0)


from_ground('Forecourt  ·  paved lay-by',
            [(-41,-12),approach(-41,None,7.6),approach(39,None,7.6),(39,-8),(37,-9),(-34,-9)],
            .048,terrace,.02)
# Two short driveway cuts connect to the near carriageway.
for x in (-32,18):
    if x < 0:
        u = -9
    else:
        u = 42
    a,b = [here(u+j,4.37) for j in (-4.3,4.3)]
    from_ground('Road apron',[(a.x,a.y),(b.x,b.y),(x+4,-12),(x-4,-12)],.071,tarmac,.015)
box('Mews',-1.9,-13.7,.044,71.5,8.9,.055,tarmac,.014)
box('Service loop',0,0,-.035,75.5,20,.142,kerb,.04)
box('Tiled pedestrian terrace',0,1,.082,71.5,19.88,.176,peach,.08)
for y in (-8.86,10.84):
    box('Band',0,y,.217,71.25,.26,.079,cream,.033)
# Raised inlaid plaza sits between the two reference points.
box('Promenade',0,-.4,.257,27,11.8,.11,terrace,.045)
for dx in [-1,1]:
    for i in range(5):
        a = dx*(5.8+i*.87)
        box('Zebra',a,-13.26,.1,.44,6.57,.013,ivory,.005)
    for i in range(12):
        x = dx*(1.2+i*2.83)
        box('Gutter',x,-9.28,.108,1.58,.14,.024,choice([cream,yellow]),.01)
for x in range(-32,34,4):
    if abs(x) in (8,32):
        continue
    box('Road paint',x,-13.7,.10,1.78,.104,.016,ivory,.006)
bundle('Taxi queue 01',fleet['auto'],(-17.2,-11.06,.10),1,radians(-5))
bundle('Taxi queue 02',fleet['auto'],(-21.1,-11.14,.10),1,radians(6))
bundle('Delivery',fleet['auto'],(29.,-11.15,.10),1,pi)
for x in [-31., -12, 12.,31.]:
    mast = placement('Crook lamp',x,-8.3,.258,pi if x>0 else 0)
    disk('Sleeve',0,0,0,.235,.58,indigo,mast,.044)
    line('Frame',[(0,0,.32),(0,0,3.83),(.07,0,4.06),(.24,0,4.23),(.53,0,4.29),(1.18,0,4.29)],indigo,.079,mast)
    line('Neck',[(.50,0,4.29),(1.09,0,4.29)],gold,.086,mast)
    disk('Shade',1.19,0,4.07,.405,.24,indigo,mast,.073,32)
    disk('Pearl',1.19,0,4.01,.291,.075,light,mast,.028,32)


def picnic(x,y,shade):
    brolly = placement('Café terrace',x,y,.26,U(-.55,.55))
    for i in range(3):
        disk('Table',0,0,[0,.08,.79][i],[.44,.074,.74][i],[.1,.7,.11][i],
             [indigo,rim,wood[0]][i],brolly,.038,32)
    for w in (-1,1):
        for i in (-1,1):
            box('Stool leg',.39*i,w*1.22,0,.13,.21,.44,indigo,.022,brolly)
        box('Seat',0,w*1.22,.41,1.35,.53,.14,wood[3],.044,brolly)
    unit('Parasol',0,0,2.87,cream,brolly,.045)
    panels = Mesh()
    for i in range(12):
        a,b = tau*i/12,tau*(i+1)/12
        def p(angle,r,z):
            return (r*cos(angle),r*sin(angle),z)
        fabric = cream if i%2 else shade
        panels.face([(0,0,2.83),p(a,1.46,2.33),p(b,1.46,2.33)],fabric)
        panels.face([p(b,1.46,2.33),p(a,1.46,2.33),p(a,1.46,2.09),
                     p(.5*(a+b),1.455,2.01),p(b,1.46,2.09)],fabric)
    panels.make('Canvas panels',parent=brolly)
    disk('Finial',0,0,2.81,.098,.185,gold,brolly,.033,24)
    for j in range(2):
        disk('Soda',.33*(-1)**j,.15,.90,.105,.31,shade,brolly,.018,20)
        disk('Lid',.33*(-1)**j,.15,1.195,.115,.042,cream,brolly,.012,20)


for i,x in enumerate((-17.8,-26.3,17.9,26.4)):
    picnic(x,-6.72,red if i<2 else yellow)


def gazebo(x,index):
    left = index == 0
    m = red if left else yellow
    ink = cream if left else charcoal
    main = placement('KFC  ·  Wade' if left else "McDonald's  ·  Khed",x,0,.258)
    main['id'] = plan['ids'][index]
    # Storefront doors and glazing face the shared parking apron.
    box('Podium',0,.59,0,14.3,9.58,.30,cream,.105,main)
    box('Service core',0,1.47,.24,12.73,7.56,3.48,ivory if left else wood[2],.21,main)
    box('Skirting',0,.18,.26,13.1,8.17,.65,hot if left else charcoal,.098,main)
    box('Glass front',0,-3.31,.84,12.68,1.12,2.84,glas[0],.17,main)
    for i in range(-4,5):
        x0 = i*1.362
        box('Inset panes',x0,-3.872,.89,1.278,.092,2.23,choice(glas),.028,main)
        for yy in (1.066,2.72):
            box('Rail',x0,-3.955,yy,1.40,.141,.06,gold if left else cream,.017,main)
        box('Mullion',x0-.681,-3.976,.73,.095,.154,2.65,ink,.025,main)
        if abs(i)==3:
            for j in range(3):
                box('Blinds',x0,-3.96,2.36-j*.23,1.23,.044,.116,cream,.016,main)
    for w in (-1,1):
        box('Pilaster',w*6.332,-3.21,.3,.62,1.99,3.14,cream if left else charcoal,.08,main)
        box('Glazed flanks',w*6.39,.743,.97,.126,4.97,2.39,glas[2],.045,main)
        for j in range(5):
            box('Side fin',w*6.53,-1.67+1.2*j,.86,.20,.090,2.56,cream if left else wood[3],.03,main)
        for k in range(3):
            box('Side stripes',w*6.405,3.49+.54*k,.31,.338,.32,3.45,m,.04,main)
        box('Entry',w*.598,-4.03,.28,1.15,.165,2.62,glas[3],.07,main)
        box('Door edge',w*.057,-4.13,.30,.074,.10,2.5,rim,.02,main)
        box('Pull handle',w*.33,-4.19,1.16,.062,.128,.62,yellow,.026,main)
        box('Entry post',w*1.25,-4.10,.239,.15,.43,2.95,indigo,.05,main)
        for k in range(4):
            box('Stacked tile',w*6.08,-4.215,.52+k*.658,.99,.31,.45,
                red if left else wood[1+k%3],.058,main)
    for i in (1,2):
        box('Front steps',0,-4.35+i*.16,(i-1)*.147,3.87-i*.27,1.43-i*.35,.16,ivory,.043,main)
    box('Upper cornice',0,.27,3.275,14.74,9.37,.437,charcoal,.14,main)
    box('Fascia',0,.234,3.61,14.86,9.36,1.52,red if left else charcoal,.205,main)
    box('Roofline',0,.217,5.035,15.31,9.62,.41,cream if left else m,.17,main)
    box('Membrane',0,.22,5.39,14.59,9.05,.168,hot if left else charcoal,.063,main)
    box('Crown',0,.19,5.483,13.96,8.77,.128,ivory if left else wood[0],.055,main)
    box('Canopy',0,-4.63,3.19,14.16,1.33,.21,m,.076,main)
    for i in range(-11,12):
        tile = cream if left and not i%2 else m
        box('Valance',i*.606,-5.227,2.87,.607,.142,.478,tile,.049,main)
    # Linear ribs and light-catching brass pins at both ends of the sign.
    for w in (-1,1):
        for i in range(3):
            box('Speed stripe',w*(5.27+.535*i),-4.467,3.65,.322,.135,1.309,cream if left else wood[3],.055,main)
        for h in [3.82,4.73]:
            box('Trim',w*4.14,-4.488,h,1.03,.124,.064,yellow,.027,main)
    text('Wordmark','KFC' if left else "McDonald’s",
         (0,-4.506,4.31),1.46 if left else 1.12,cream if left else yellow,depth=.041,parent=main)
    bulbs = Mesh()
    for j in range(29):
        ellipsoid(bulbs,(-6.53+j*.466,-4.61,5.205),(.073,.063,.072),light,9,5)
    bulbs.make('Bulbs',smooth=True,parent=main)
    # A clockwork food marker exactly concentric with each ground reference.
    for z,r,h,metal in [(5.57,3.65,.33,charcoal),(5.87,3.41,.17,gold),
                        (6,3.30,.46,m),(6.39,3.41,.21,cream),(6.55,3.12,.14,ivory)]:
        disk('Mechanical plinth',0,0,z,r,h,metal,main,.054)
    hoop('Bright rim',0,0,6.28,3.3,light,.051,main)
    for w in (-1,1):
        for i in range(4):
            box('Vents',w*5.32,1.95+i*.38,5.58,1.84,.265,.187,cream if left else wood[3],.058,main)
    food = bundle('Bucket' if left else 'Sesame',sculpts[1-index],(0,0,6.67),2.08 if left else 2.16,0,main)
    angle = -1.15 if left else .4
    animate(food,'rotation_euler',[(f,(0,0,angle+(f-1)*.0064)) for f in (0,482)])
    return main


chapter('04   |   Survey 313/4')
stops = [gazebo(x,i) for i,(x,y) in enumerate(plan['pins'])]


chapter('05   |   Brass rule · projected centre marks')
x0,x1 = [p[0] for p in plan['pins']]
measure_y = -13.82
for i,x in enumerate((x0,x1)):
    m = yellow if i else red
    block = placement('Pin · '+plan['ids'][i],x,measure_y,.123)
    disk('Enamel stud',0,0,0,1.27,.29,indigo,block,.10)
    if i:
        disk('Round badge',0,0,.25,1.106,.22,cream,block,.062)
        disk('Round core',0,0,.42,.84,.20,m,block,.062)
    else:
        box('Square badge',0,0,.25,2.17,2.17,.23,cream,.10,block)
        box('Square core',0,0,.43,1.62,1.62,.19,m,.081,block)
    disk('Pivot',0,0,.615,.211,.124,gold,block,.044)
    for j in range(4):
        box('Extension',0,1.81+.70*j,.009,.21,.46,.061,cream,.024,block)
    tick = 276 if i == 0 else 381
    animate(block,'scale',[(1,(.0001,)*3),(tick-7,(.0001,)*3),
                           (tick,(1.13,)*3),(tick+6,(1,)*3),(481,(1,)*3)])
# The unfurl animation is linear from zero to 45.048158 m.
width = x1-x0
rail = placement('Rule · from K to M',x0,measure_y,.133)
box('Ink shadow',width/2,0,0,width,1.48,.111,indigo,.043,rail)
box('Tape',width/2,0,.084,width,1.25,.084,yellow,.025,rail)
animate(rail,'scale',[(1,(.00001,)*3),(276,(.00001,)*3),(277,(.00001,1,1)),(381,(1,1,1)),(481,(1,1,1))])
for j in range(1,45):
    size = .81 if j%5==0 else .456
    ob = box('Metre %02d'%j,x0+j,measure_y+.572-size/2,.293,.096 if j%5 else .169,size,.044,
             hot if j%5==0 else charcoal,.012)
    tick = 277+104*j/width
    animate(ob,'scale',[(1,(.00001,)*3),(tick-.5,(.00001,)*3),(tick+1,(1,)*3),(481,(1,)*3)])
slider = placement('Travelling head',x0,measure_y,.159)
box('Traveller',0,0,.004,.477,1.82,.24,gold,.094,slider)
box('Cursor',0,0,.23,.245,1.46,.11,red,.045,slider)
animate(slider,'location',[(277,(x0,measure_y,.159)),(381,(x1,measure_y,.159))])
animate(slider,'scale',[(1,(.00001,)*3),(276,(.00001,)*3),(278,(1,)*3),
                        (379,(1,)*3),(381,(.00001,)*3),(481,(.00001,)*3)])

chapter('06   |   Western Ghats · scenery')
clumps,flowers,bark,blades = Mesh(),Mesh(),Mesh(),Mesh()
branching = []


grove = []


def tree(x,y,h,z=0):
    grove.append((x,y))
    a = U(0,tau)
    crown = (x+.062*h*cos(a),y+.062*h*sin(a),z+.75*h)
    start = x,y,z-.045
    neck = x+.04*h*cos(a),y+.04*h*sin(a),z+.43*h
    branching.append([(*start,.039*h),(*neck,.026*h),(*crown,.012*h)])
    tone = choice([0,1,1,2,3,5,6])
    ellipsoid(clumps,crown,(.267*h,.252*h,.265*h),leaf[tone],12,8)
    for j in range(6):
        v = j*1.047+U(0,.3)
        off = U(.118,.24)*h
        q = x+cos(v)*off, y+sin(v)*off, z+h*U(.51,.842)
        branching.append([(*neck,.022*h),(*q,.0085*h)])
        d = U(.146,.218)*h
        ellipsoid(clumps,q,(d,d*.92,d*U(.98,1.34)),choice([leaf[tone],leaf[choice([1,2,3,6])]]))


def palm(x,y,h,z=0,rot=0.):
    # Curved striped trunks and folded fan leaves.
    a = U(-1.,1.)
    dx = h*.135*a
    def centre(t):
        return (x+dx*(2*t-t*t), y+h*.1*t*t*cos(a*4.24), z+h*t)
    branching.append([(*centre(j/10), h*(.027-.011*j/10)) for j in range(11)])
    for j in range(1,22):
        u = .044*j
        X,Y,Z = centre(u)
        bark.block(circle(X,Y,h*(.029-.011*u),10),Z,Z+.042,wood[2])
    capital = Vector(centre(1))
    for j in range(16):
        v = rot+j*.3927+U(-.11,.11)
        l = U(.228,.382)*h
        side = Vector((-sin(v),cos(v),0))
        along = Vector((cos(v),sin(v),0))
        q = U(-.08,.09)*h
        def edge(t, sign):
            width = (.017+.145*sin(pi*t))*l
            zoff = (t*(1-t)*.85 - t*.22)*l + q*t - (abs(sign)*.045*l*sin(pi*t))
            return tuple(capital + along*t*l + side*width*sign + Vector((0,0,zoff)))
        mat = choice(leaf[0:4])
        for n in range(7):
            start,end = n/7,(n+1)/7
            for a,b in [(-1,0),(0,1)]:
                blades.face([edge(start,a),edge(end,a),edge(end,b),edge(start,b)],mat)
        # A single warm midrib catches the light.
        branching.append([(*edge(t/6,0),.027*h/10) for t in range(7)])
    for j in range(4):
        ellipsoid(clumps,(capital.x+U(-.2,.2),capital.y+U(-.2,.2),capital.z-.154),
                  (.148,.15,.175),choice([wood[0],gold,hedge[2]]),8,5)


def shrubs(x,y,span,dy,z=0,d=.57,flower=True):
    nn = 1+int(hypot(span,dy)/(.87*d))
    for j in range(nn+1):
        w = U(.57,.93)*d
        xx,yy = x+j*span/nn,y+j*dy/nn
        color = choice(hedge)
        ellipsoid(clumps,(xx,yy,z+.42*d),(w,.82*d,U(.52,1.)*d),color)
        if flower and j%2==0:
            c = choice(marigold)
            for q in range(6):
                ellipsoid(flowers,(xx+U(-.59,.59)*d,yy+U(-.53,.53)*d,z+U(.99,1.28)*d),
                          (.19*d,.21*d,.172*d),c,6,4)


for side in [-1,1]:
    for i,x in enumerate((13.1,31.9)):
        box('Planter',x*side,1.29,.251,1.77,13.22,.49,ivory,.156)
        box('Compost',x*side,1.29,.692,1.44,12.84,.11,wood[1],.036)
        shrubs(x*side,-4.7,0,11.8,.78,.774)
        palm(x*side,-3.23,8.57+i*1.82,.738,i)
        palm(x*side,5.11,10.59-i*2.61,.738,i)
    shrubs(side*10,8.92,side*21.95,0,.27,.94)
    shrubs(side*3.44,4.28,side*6.27,0,.367,.6)
    for i,x in enumerate([16,24,32,36]):
        tree(side*x,13.6+U(0,3),U(5.9,9.6))
    tree(side*38.4,2.,6.4)
    palm(side*39.5,-4.2,9.2,.03)
    for i in range(6):
        x = side*(12.84+i*3.72)
        y = -20.16
        if side<0 or i<2:
            shrubs(x,y,side*2.76,0,.049,.69)
# Circular beds framing an open space for the measure.
for x in (-7.72,7.72):
    disk('Planter pot',x,1.09,.366,1.78,.59,ivory,bevel=.112)
    disk('Loam',x,1.09,.932,1.554,.062,wood[1],bevel=.022)
    for j in range(15):
        v = tau*j/15
        ellipsoid(clumps,(x+1.11*cos(v),1.09+1.11*sin(v),1.32),(.59,.57,.59),choice(hedge))
        for k in range(4):
            ellipsoid(flowers,(x+1.24*cos(v)+U(-.27,.27),1.09+1.24*sin(v)+U(-.27,.27),1.87),
                      (.19,.21,.18),choice(marigold[2:]),7,4)
    tree(x,1.09,4.78,.954)
for y in (-5.47,4.29):
    box('Inlaid border',0,y,.368,19.82,.13,.021,cream,.008)
for x in [-11,-4,4,11]:
    for i in range(3):
        box('Bench plank',x,-4.32+i*.273,.791,2.8,.245,.116,wood[3],.035)
    for w in (-1,1):
        box('Bench post',x+.96*w,-4.11,.355,.156,.72,.45,indigo,.037)

# The highway verge, directional open corridors and rolling plateaux are illustrative.
for i in range(102):
    x = U(-112,122)
    y = U(20,81)
    tree(x,y,U(3.26,9.67))
for i in range(45):
    u = U(-76,142)
    if -25 < u < 61:
        continue
    x,y,z = here(u,U(7.16,12.76))
    if abs(x)<39 and y > -17:
        continue
    tree(x,y,U(3.16,6.22))
for i in range(32):
    u = U(-29,110)
    x,y,z = here(u,-U(18.5,22.04))
    shrubs(x,y,cos(theta)*1.92,sin(theta)*1.92,0,U(.49,.97))
houses = []
for i in range(43):
    x = U(-145,108)
    y = U(26,90)
    if i%3==0:
        if not any(hypot(x-X,y-Y)<10.8 for X,Y in houses):
            palm(x,y,U(8.6,13.11))
            grove.append((x,y))
    w = U(6.82,12.)
    storeys = choice((1,1,2,3))
    if any(hypot(x-X,y-Y)<14.7 for X,Y in houses):
        continue
    if y<31 or roadcoords(x,y)[1]<18 or any(hypot(x-X,y-Y)<8.7 for X,Y in grove):
        continue
    houses.append((x,y))
    place = placement('Hill station',x,y,0,U(-.65,.61))
    z = storeys*2.98
    box('Painted render',0,0,0,w,7.4,z,choice([ivory,wood[3],cream,peach]),.074,place)
    tile = choice(roof)
    box('Cornice',0,0,z-.35,w+.61,7.81,.37,ivory,.062,place)
    box('Clay tiles',0,0,z-.12,w+.79,8.06,.53,tile,.161,place)
    for side in (-1,1):
        ob = box('Slopes',0,side*1.937,z+.80,w+.984,4.18,.262,tile,.076,place)
        ob.rotation_euler.x = -side*.292
    box('Ridge',0,0,z+1.38,w+1.03,.314,.27,tile,.082,place)
    for floor in range(storeys):
        for j in (-.34,-.115,.115,.34):
            box('Shutters',j*w,-3.72,floor*2.98+.875,1.1,.131,1.37,choice(glas),.024,place)
# Build verdant roadside islands between the aprons, leaving both drives clear.
from_ground('Courtyard lawn · west', [(-25.2,-18.62),(14.48,-18.62),(10.32,-28.34),(-3.0,-36.19)],
            .143,plot[2],.078)
from_ground('Courtyard lawn · east', [(-40.2,-18.66),(-37.2,-18.66),(-16.2,-42.21),(-40.2,-55.86)],
            .143,plot[3],.078)
# Sandstone texture in the foreground. Small lawns give the camera a parallax cue.
for i in range(7):
    x = -32.8+i*4.32
    tx,ty,tz = here(x,8.04)
    shrubs(tx,ty,cos(theta)*3.46,sin(theta)*3.46,.061,.712)
for u in [-28,-22,-16, 7, 14, 22, 31, 56]:
    tx,ty,tz = here(u,9.63 if u < 29 else 7.72)
    if (u<0 or u>20) and u!=31:
        palm(tx,ty,6.8+U(0,1.8),.095)
    elif u in (7,14):
        tree(tx,ty,4.47,.123)
for u in [1,4,7,10,13,16,19,22,25,28,31,34,38,51,54,57]:
    # Gap around the milestone.
    if u == 28:
        continue
    x,y,z = here(u,6.37)
    shrubs(x,y,cos(theta)*2.14,sin(theta)*2.14,.031,U(.34,.73))
for x,y,r in [(-33,-36,3.62),(-37,-45,4.23),(-26,-36,2.13),(-12,-22,3.9),(-8.2,-27,2.6),
              (-1.4,-25,4.39),(7.1,-23,2.2)]:
    tree(x,y,r+.96,.145)
for i in range(15):
    x,y = U(-15,10),U(-25,-19)
    shrubs(x,y,1.22,.8,.14,.514)
for i in range(18):
    x = U(-.05,.05)+i*3.14-25
    y = -18.69
    if -26 < x < 10:
        shrubs(x,y,2.93,.0,.135,.637)
for j in (-1,1):
    shrubs(36.96*j,-7.3,0,14,.097,1.13)
    shrubs(21.16*j,17.2,12*j,0,.012,1.06)
    for k in range(26):
        tx = (12+j*2)+U(-70,62)
        ty = U(13,17.5)
        if abs(tx)<10:
            continue
        shrubs(tx,ty,3.611,0,.02,U(.87,1.4),False)
# Low wall and tracery along the garden. Raised paving gives shadows by the cafés.
for side in (-1,1):
    box('Parapet',side*24,9.49,.266,23.25,.596,1.31,terracotta,.063)
    box('Parapet coping',side*24,9.49,1.52,23.55,.671,.216,ivory,.082)
    for i in range(9):
        x = side*(12.54+i*2.864)
        box('Pier',x,9.49,.259,.34,.914,1.82,ivory,.059)
        disk('Post cap',x,9.49,2.023,.334,.119,wood[3],bevel=.04)
    for i in range(7):
        x = side*(1.37+i*1.77)
        box('Footpath',x,7.83,.265,1.731,4.35,.074,ivory if i%2==0 else terrace,.034)
        for y in (-5.05,3.88):
            box('Tile inlay',x,y,.367,1.13,.38,.028,wood[3],.011)
# Tea stands facing the two restaurants. Keep the middle free for the distance type.
for w in [-1,1]:
    hut = placement('Chai counter',10.95*w,6.46,.345,pi*.05*w)
    box('Counter',0,0,0,3.34,1.52,1.237,petrol,.082,hut)
    box('Countertop',0,0,1.16,3.59,1.67,.167,wood[3],.054,hut)
    for side in (-1,1):
        box('Stand',1.53*side,0,1.288,.127,.129,1.42,indigo,.052,hut)
    for i in range(11):
        box('Striped fabric',-1.765+.353*i,0,2.68,.354,2.04,.223,cream if i%2 else petrol,.039,hut)
    text('Chai','CHAI',(0,-.777,.68),.686,cream,depth=.02,parent=hut)
    for j in range(6):
        disk('Chai cup',-.53+j*.217,-.481,1.323,.088,.238,ivory,hut,.012,20)
    for j in [-1,1]:
        disk('Urn',1.118*j,.123,1.323,.156,.476,rim,hut,.045,20)
        disk('Cover',1.118*j,.123,1.811,.166,.08,indigo,hut,.032,20)
# Continuous rear grove makes the vans and shop windows read against the landscape.
for i in range(39):
    x,y=U(-97,66),U(18,31)
    if abs(x)<7 or any(hypot(x-X,y-Y)<10.4 for X,Y in houses):
        continue
    tree(x,y,U(5.4,8.48))
for i in range(28):
    x,y = U(-104,-45),U(-46,32)
    u,v = roadcoords(x,y)
    if v>9:
        tree(x,y,U(4.7,9.4))


clumps.make('Foliage · moulded flock',smooth=True)
flowers.make('Flower heads',smooth=True)
bark.make('Coconut trunk bands')
blades.make('Fronds')
curves('Canopies · armatures',branching,wood[1],1,resolution=1)



# Four layers of cut scenery on a curved cyclorama. The distance desaturates
# the colours, while the near layer keeps its warm shoulders and shadow edge.
for i in range(4):
    radius = 102 + 32*i
    top = []
    for j in range(123):
        a = j*tau/122
        z = (13+i*9 + 7*sin(a*5+2*i)+5*cos(a*8+i)+U(-2.3,2.8))
        top.append(((radius+U(-3,3))*cos(a),(radius+U(-3,3))*sin(a),z))
    slope = Mesh()
    for j in range(len(top)-1):
        def point(idx, t):
            x,y,z = top[idx]
            return x*(.73+.27*t),y*(.73+.27*t), max(1,z)*t-.723
        for h1,h2 in [(0,.78),(.78,1)]:
            mat = hills[min(i+int(h2==1),5)]
            slope.face([point(j+1,h1),point(j,h1),point(j,h2),point(j+1,h2)],mat)
    slope.make('Paper range %d'%i)
for a in [-.9,.7,1.9,2.5]:
    cloud = Mesh()
    for j in range(6):
        ellipsoid(cloud,(168*cos(a)+j*4,165*sin(a),49+U(-2.,2)),(U(5.5,8),7,U(2.3,6.9)),ivory,15,9)
    cloud.make('Cloud',smooth=True)

chapter('07   |   Sunlight')
def lamp(name, kind, pt, energy, color, size):
    data = bpy.data.lights.new(name,kind)
    data.energy = energy
    data.color = color
    if kind == 'SUN':
        data.angle = size
    else:
        data.shape = 'DISK'
        data.size = size
    ob = add(name,data,pt)
    ob.rotation_euler = (-Vector(pt)).to_track_quat('-Z','Y').to_euler()


lamp('Saffron sun','SUN',(-63,-16,49),5.63,(1,.799,.525),radians(5))
lamp('Front fill','AREA',(4,-36,47),14360,(1,.91,.78),44.)
lamp('Soft rim','AREA',(16,26,31),24944,(1,.77,.51),32.)
assert s.world.node_tree
world = s.world.node_tree
sky = world.nodes['Background']
sky.inputs['Color'].default_value = (.50,.68,.92,1.)
sky.inputs['Strength'].default_value = .552
lightpath = world.nodes.new('ShaderNodeLightPath')
mix = world.nodes.new('ShaderNodeMixRGB')
mix.inputs[1].default_value = (.50,.68,.92,1.)
mix.inputs[2].default_value = (.66,1.3,1.65,1.)
world.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0])
world.links.new(mix.outputs[0],sky.inputs[0])

chapter('08   |   Four shots')
camera_data = bpy.data.cameras.new('Macro lens')
camera_data.dof.use_dof = True
camera_data.dof.aperture_blades = 9
camera_data.clip_start, camera_data.clip_end = .075, 800
camera_data.sensor_width = 36
cam = add('Satara · 35 mm', camera_data)
s.camera = cam
cam.rotation_mode = 'QUATERNION'
for frame, name in [(1,'01   Satara'),(97,'02   Wade'),(169,'03   Mauje Khed'),
                    (241,'04   Measure'),(277,'Zero'),(381,'Two references'),(433,'Resolve')]:
    s.timeline_markers.new(name,frame=frame)


def smooth(t):
    t = min(1,max(0,t))
    return (3-2*t)*t*t


def lerp(t,a,b):
    return a*(1-t)+b*t


def camera(t):
    # Interpolation per integer frame keeps the speed of the articulated
    # match cut independent of the next camera's lens and orientation.
    if t<97:
        v = (t-1)/96
        time = (t-1)/24
        u = 2.5+time*9
        a = lerp(v,.71,.13)
        radius = 15.9+4.8*smooth(v)
        pos = here(u+sin(a)*radius,1.83-cos(a)*radius,4.97+4.86*smooth(v))
        aim = here(u+.38+.55*v,2.17,1.58+.82*v)
        foc = here(u+1.08,1.06,1.86)
        return pos,aim,52.-4.5*v,.41,(pos-foc).length
    if t<241:
        left = t<169
        u = (t-(97 if left else 169))/72
        a = lerp(u,.568,-.086) if left else lerp(u,-.074,-.577)
        x = x0 if left else x1
        size = lerp(u,34.76,32.24) if left else lerp(u,32.24,35.03)
        elev = .312+.119*u
        target = Vector((x,0,6.86+.61*u))
        pos = target+Vector((sin(a)*cos(elev),-cos(a)*cos(elev),sin(elev)))*size
        return pos,target,45.6,.167,size-1.99
    v = (t-241)/239
    arc = smooth((v+.071)*1.22)
    x = lerp(smooth((v+.021)*1.89),-11.04,0)
    dist = 84.+47.1*arc
    elev = lerp(arc,.486,1.014)
    a = lerp(smooth(v*1.85),.402,.02)
    aim = Vector((x,-3.84-arc,2.37))
    pos = aim+Vector((sin(a)*cos(elev),-cos(a)*cos(elev),sin(elev)))*dist
    return pos,aim,51+4.5*arc,.138,dist-2.64


for frame in range(1,481):
    pos,aim,lens,stop,focus = camera(frame)
    cam.location = pos
    cam.rotation_quaternion = (aim-pos).to_track_quat('-Z','Y')
    camera_data.lens = lens
    camera_data.dof.focus_distance = focus
    camera_data.dof.aperture_fstop = stop
    for obj,key in [(cam,'location'),(cam,'rotation_quaternion'),(camera_data,'lens'),
                    (camera_data.dof,'focus_distance'),(camera_data.dof,'aperture_fstop')]:
        obj.keyframe_insert(data_path=key,frame=frame)
        if frame in (1,97,169,241):
            obj.keyframe_insert(data_path=key,frame=frame-.33)
        if frame in (96,168,240,480):
            obj.keyframe_insert(data_path=key,frame=frame+.33)
for action in bpy.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
s.render.filepath = '//frames/nh48-'
s.frame_set(429)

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
