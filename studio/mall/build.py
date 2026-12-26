"""Rio Preto miniature. Mesh tools and compositor adapted from studio/bridges."""
import argparse
import csv
from math import atan2, hypot, cos, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
parser.add_argument('--preview', type=int, nargs='+', metavar='FRAME')
parser.add_argument('--scale', type=int, default=33, help='Preview resolution percentage')
parser.add_argument('--samples', type=int, default=6, help='Preview samples')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
work = args.directory.resolve()
if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('Use a new background Blender process with --factory-startup.')
if not args.preview and (work / 'shot.blend').exists():
    raise FileExistsError('Use a fresh output directory.')
work.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Rio Preto • Uma claraboia'
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 288
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 15
scene.render.filepath = '//frames/shot_'
scene.render.use_stamp_filename = False
scene.eevee.taa_render_samples = 16
scene.eevee.shadow_ray_count = 3
# The two exterior softboxes and four interior lights need over 3,000 shadow tiles at UHD.
scene.eevee.shadow_pool_size = '1024'
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.world = bpy.data.worlds.new('Twilight')
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.016, .044, .092, 1)
rng = random.Random(3137)


def folder(name):
    data = bpy.data.collections.new(name)
    scene.collection.children.link(data)
    return data


def add(name, data=None, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, data)
    group.objects.link(ob)
    ob.location = loc
    ob.parent = parent
    return ob


def rgb(hexcode):
    def channel(pair):
        x = int(pair, 16) / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(channel(hexcode[k:k + 2]) for k in (0, 2, 4))


def paint(name, color, rough=.4, metal=0, emit=0, grain=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(color), 1)
    nt = mat.node_tree
    p = nt.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = mat.diffuse_color
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = mat.diffuse_color
        p.inputs['Emission Strength'].default_value = emit
    if grain:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        geo.location = (-970, 0)
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.location = (-720, 0)
        n.inputs['Scale'].default_value = grain
        n.inputs['Detail'].default_value = 2
        bump = nt.nodes.new('ShaderNodeBump')
        bump.location = (-430, 0)
        bump.inputs['Strength'].default_value = .19
        bump.inputs['Distance'].default_value = .14 / grain
        nt.links.new(geo.outputs['Position'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    return mat


# One mesh per editable physical assembly, with separate material slots.
class Parts:
    def __init__(self):
        self.v, self.f, self.indices, self.mats = [], [], [], []

    def face(self, ids, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        self.f.append(tuple(ids))
        self.indices.append(self.mats.index(mat))

    def lathe(self, levels, mats, caps=True):
        a = len(self.v)
        n = len(levels[0])
        if caps:
            self.face(reversed(range(a, a + n)), mats[0])
        for level, ring in enumerate(levels):
            self.v.extend(ring)
            if level:
                for i in range(n):
                    j = (i + 1) % n
                    self.face((a + i, a + j, a + n + j, a + n + i), mats[level - 1])
                a += n
        if caps:
            self.face(range(a, a + n), mats[-1])

    def box(self, mat, xyz, size, angle=0):
        x, y, z = xyz
        u, v, w = (s / 2 for s in size)
        self.lathe([[(x + a * cos(angle) - b * sin(angle),
                      y + a * sin(angle) + b * cos(angle), z + h)
                     for a, b in [(-u, -v), (u, -v), (u, v), (-u, v)]]
                    for h in (-w, w)], [mat])

    def rod(self, mat, p, q, r, r2=None, n=10):
        a, b = Vector(p), Vector(q)
        ax = (b - a).normalized()
        cross = (0, 0, 1) if abs(ax.z) < .9 else (0, 1, 0)
        u = Vector(cross).cross(ax).normalized()
        v = ax.cross(u)
        ring = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n)]
        self.lathe([[c + d * s for d in ring] for c, s in
                    [(a, r), (b, r if r2 is None else r2)]], [mat])

    def pole(self, mat, xy, z1, z2, r, r2=None, n=10):
        self.rod(mat, (*xy, z1), (*xy, z2), r, r2, n)

    def rock(self, mat, xyz, size):
        x, y, z = xyz
        rx, ry, rz = size
        levels = []
        a = rng.random() * tau
        for h, scale in [(-.65, .7), (0, 1), (.58, .77), (.89, .34)]:
            a += .24
            levels.append([(x + rx * scale * cos(a + i * tau / 7),
                            y + ry * scale * sin(a + i * tau / 7), z + rz * h)
                           for i in range(7)])
        self.lathe(levels, [mat] * 3)

    def finish(self, name, bevel=0, parent=None, loc=(0, 0, 0), segments=2):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.update()
        ob = add(name, mesh, loc, parent)
        if bevel:
            b = ob.modifiers.new('Edge glints', 'BEVEL')
            b.segments = segments
            b.width = bevel
            b.use_clamp_overlap = False
            b.harden_normals = True
            b.angle_limit = .62
            ob.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
        return ob


def lamp(name, loc, color, power, size, target=None, shadows=False, kind='AREA'):
    data = bpy.data.lights.new(name, kind if target else 'POINT')
    data.energy = power
    data.color = rgb(color)
    data.use_shadow = shadows
    if data.type == 'AREA':
        data.shape, data.size = 'DISK', size
    else:
        data.shadow_soft_size = size
    ob = add(name, data, loc)
    if target:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def keys(obj, frame, *props):
    for prop in props:
        obj.keyframe_insert(data_path=prop, frame=frame)


def interpolate(t, poses):
    for (t0, y0, v0), (t1, y1, v1) in zip(poses, poses[1:]):
        if t <= t1:
            u = max(0., (t - t0) / (t1 - t0))
            return (y0 + (y1 - y0) * u * u * (3 - 2 * u)
                    + (t1 - t0) * u * (u - 1) * ((u - 1) * v0 + u * v1))
    return poses[-1][1]


def smooth(t, a, b):
    return interpolate(t, [(a, 0, 0), (b, 1, 0)])



class Kit(Parts):
    def ball(self, mat, xyz, scale, n=16):
        x, y, z = xyz
        a, b, c = scale
        levels = []
        for i in range(9):
            angle = pi * .49 * (i / 4 - 1)
            levels.append([(x + a * cos(angle) * cos(tau*j/n),
                            y + b * cos(angle) * sin(tau*j/n), z + c*sin(angle))
                           for j in range(n)])
        self.lathe(levels, [mat]*8)

    def profile(self, mat, xyz, profile, n=32):
        x, y, z = xyz
        self.lathe([[(x+r*cos(tau*j/n), y+r*sin(tau*j/n), z+h)
                     for j in range(n)] for h, r in profile], [mat]*(len(profile)-1))

    def rounded(self, mat, xyz, size, r):
        x, y, z = xyz
        w, d, h = size
        outline = []
        for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(9):
                a = pi/2*(i+j/8)
                outline.append((x+sx*(w/2-r)+r*cos(a), y+sy*(d/2-r)+r*sin(a)))
        self.lathe([[(u,v,t) for u,v in outline] for t in (z-h/2,z+h/2)], [mat])

    def edge(self, mat, p, q, z, height, depth, offset=0):
        x, y = p
        u, v = q
        angle = atan2(v-y, u-x)
        self.box(mat, ((x+u)/2+offset*sin(angle), (y+v)/2-offset*cos(angle), z),
                 (hypot(u-x,v-y), depth, height), angle)


night = paint('Ocean • lacquer', '07172A', .39, .19, grain=6)
ink = paint('Midnight blue', '0C1E2F', .29, .15)
petrol = paint('Glazed ceramic', '125560', .24, .17)
cyan = paint('Atlas green', '2A9597', .32, .08)
glass = paint('Skylight • peacock', '1F7194', .15, .4)
aqua = paint('Skylight • celadon', '4295AC', .17, .38)
enamel = paint('Cosmic blue', '203953', .22, .35)
brass = paint('Brushed brass', 'E8A047', .28, .69)
gilt = paint('Satin gold', 'FFD47A', .24, .54)
cream = paint('Warm porcelain', 'FFEDD2', .34, .07)
white = paint('Milk', 'FFFEFA', .32, .03)
lemon = paint('Yellow cab', 'FFAD11', .32, .14)
stone = paint('Sandstone', 'D3AD85', .49, grain=40)
plank = paint('Iroko', 'C87642', .42, grain=32)
wood = paint('Oak', 'E9A465', .36, grain=35)
walnut = paint('Walnut', '6A3726', .47, grain=45)
scarlet = paint('Pimento', 'DE281B', .28, .06, .11)
wine = paint('Carmine', '8C1F24', .32, .06)
neon = paint('Flame', 'FFA233', .29, .02, 2.9)
bulb = paint('Tungsten', 'FFE3A3', .3, .02, 4.2)
pearl = paint('Lit paper', 'FFF2D0', .4, .02, .59)
sun = paint('Sunlit saffron', 'FFBE20', .32, .15, .67)
park = paint('Lawn', '3A8D72', .71)
fronds = [paint('Palm • '+str(i), c, .5) for i,c in enumerate(
    ['137156','199466','3FA562','67BA5E','18584A'])]
road = paint('Tarmac', '324554', .64, grain=24)
patio = paint('Paving stones', '86A5A3', .55, grain=27)
rubber = paint('Rubber', '121526', .66)
stop = paint('Brake enamel', 'FF3519', .23, .1, 2)


def palm(x, y, z, h, parent=None):
    p = Kit()
    for j in range(9):
        p.pole(plank if j%2 else wood, (0,0), h*j/9, h*(j+1)/9, .042*h, .036*h)
    for j in range(15):
        a = (j*2.4) % tau
        spread = (.32+j*.017)*rng.uniform(.85,1.06)
        stem = .41 - j*.045
        leaf = fronds[(j%4) if j<11 else 4]
        rings = []
        for k in range(8):
            t = k/7
            r = t*spread
            w = .085*sin(pi*(.03+.95*t))**.68
            top = .27*sin(pi*t)+t*stem
            rings.append([((r*cos(a)-u*sin(a))*h, (r*sin(a)+u*cos(a))*h,
                           (1+top+v)*h) for u,v in [(0,.021),(-w,0),(0,-.012),(w,0)]])
        p.lathe(rings,[leaf]*7)
    for j in range(3):
        p.ball(brass,(.06*h*sin(j*2),.06*h*cos(j*2),.94*h),(.05*h,)*3,8)
    return p.finish('Palmeira',parent=parent,loc=(x,y,z))


group = folder('01   •   Plinth & avenue')
p = Kit()
p.box(night, (0,0,-1.05), (210,210,.3))
p.rounded(ink, (0,0,-.55), (34.5,24.5,.68), 4.5)
p.rounded(brass, (0,0,-.29), (34.57,24.57,.07), 4.53)
p.rounded(petrol, (0,0,-.13), (34.35,24.35,.22), 4.44)
p.rounded(park, (0,0,-.03), (34,24,.12), 4.27)
p.rounded(patio, (0,0,.038), (33,23.25,.06), 3.6)
p.rounded(road, (0,0,.075), (32.8,23,.045), 3.5)
p.rounded(patio, (0,0,.132), (29.5,19.5,.11), 2)
p.rounded(park, (0,.4,.188), (28,17.5,.04), 1.6)
p.rounded(stone, (0,-7.2,.195), (11,3.4,.06), 1)
for s in (-1,1):
    for i in range(-12,13):
        p.box(cream,(i,10.65*s,.099),(.54,.048,.005))
    for i in range(-7,8):
        p.box(cream,(s*15.6,i,.099),(.047,.56,.005))
    for i in range(10):
        p.box(cream,(-.7+i*.25,10.63*s,.102),(.13,1.24,.005))
    for x in (-12,-9,-6,5,8,11):
        p.rounded(petrol, (x, 11.72*s, .11), (2,.46,.2), .2)
        for j in range(8):
            p.rock(fronds[j%4],(x-.81+.23*j,11.72*s,.25),(.19,.19,rng.uniform(.16,.36)))
    for x in (-11,-6,-3,3,7,12):
        y = 9.37*s
        p.pole(ink, (x,y), .17, 1.46, .055, .035)
        p.pole(gilt, (x,y), .18, .45, .087, .066)
        p.rod(brass,(x,y,1.46),(x,y+.46*s,1.73),.047)
        p.pole(ink, (x,y+.46*s), 1.68, 1.78, .172,.09)
        p.pole(bulb, (x,y+.46*s), 1.62, 1.69, .116)
p.finish('Avenida • ébano e ouro')
for x in (-11,-6,-3,3,7,12):
    lamp('Luz', (x,-9.86,1.57), 'FFAC4F', 26, .424)

for x,y in [(-13.8,-5),(-12,-7),(-10,-7),(-8,-7),(-5.6,-7),(-3.6,-7.6),
            (3.6,-7.6),(6,-7.5),(8.2,-7.5),(10.6,-7.5),(13,-7.5),
            (-13,-1),(-13,2),(-13,5),(-10,7),(-8,7),(13.4,-4),(13.4,0),(13.4,4)]:
    palm(x,y,.2,rng.uniform(1.02,1.63))
    p = Kit()
    for j in range(10):
        a = j*tau/10
        p.rock(fronds[j%5],(.49*cos(a),.49*sin(a),.06),(.24,.24,rng.uniform(.13,.28)))
    p.finish('Canteiro',loc=(x,y,.21))


def car(color, x0, y0, yaw, travel):
    p = Kit()
    p.rounded(color, (0,0,.205), (1.02,.47,.225), .091)
    p.rounded(ink, (-.041,0,.348), (.665,.432,.198), .102)
    p.rounded(cream, (-.041,0,.449), (.71,.462,.054), .121)
    for s in (-1,1):
        p.box(cream,(-.05,.212*s,.369),(.026,.022,.18))
        p.box(bulb, (.504,s*.144,.254), (.038,.098,.066))
        p.box(stop, (-.504,s*.144,.235), (.028,.117,.079))
        p.box(brass, (.503*s,0,.154), (.037,.383,.037))
        for x in (-.31,.31):
            p.rod(rubber,(x,s*.174,.114),(x,s*.253,.114),.114,n=16)
            p.rod(brass,(x,s*.252,.114),(x,s*.26,.114),.068,n=16)
    ob = p.finish('Carrinho',.009)
    ob.rotation_euler.z = yaw
    for frame,delta in [(1,0),(121,travel)]:
        ob.location = (x0+delta*cos(yaw), y0+delta*sin(yaw),.098)
        keys(ob, frame, 'location')


car(scarlet,-11,-11.02,0,18)
car(lemon,12,-10.21,pi,16)
car(cyan,8,-11.02,0,5)
car(white,15.98,-6,pi/2,14)
car(scarlet,-15.97,7,-pi/2,12)
car(lemon,10,11.03,pi,18)
car(cream,-11,10.21,0,16)

group = folder('02   •   Shopping Iguatemi / OSM 529263041')
source = Path(__file__).resolve().parents[2]/'sources/br/malls.csv'
url = 'https://www.openstreetmap.org/way/529263041'
with source.open(encoding='utf8') as f:
    polygon = next(row['wkt'] for row in csv.DictReader(f) if row['osm_url']==url)
lon, lat = -49.4147, -20.8667
angle = radians(-55)
foot = []
for pair in polygon.removeprefix('POLYGON((').removesuffix('))').split(',')[:-1]:
    u,v = map(float,pair.split())
    x,y = 11119.5*(u-lon)*cos(radians(lat)),11119.5*(v-lat)
    foot.append((x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle)))
assert len(foot)==52
p = Kit()
p.lathe([[(x,y,z) for x,y in foot] for z in (.21,.38)],[cream])
building = p.finish('OSM • 52 vertices', .028)
building['source'] = url
building['attribution'] = '© OpenStreetMap contributors • ODbL'
building['wkt'] = polygon
for i, (a,b) in enumerate(zip(foot,foot[1:]+foot[:1])):
    p = Kit()
    length = hypot(a[0]-b[0], a[1]-b[1])
    for z,h,d,m in [(.464,.19,.12,stone),(1.6,2.1,.122,petrol),(1.41,.12,.22,brass),
                    (1.54,.21,.26,cream),(2.63,.06,.24,bulb),(2.8,.28,.34,cream),
                    (2.96,.062,.28,brass)]:
        p.edge(m,a,b,z,h,d)
    n = max(1,round(length/.49))
    for j in range(n):
        def pt(t):
            return tuple(u+(v-u)*t/n for u,v in zip(a,b))
        p.edge(ink,pt(j),pt(j+.08),1.59,2.13,.21)
        if length>1:
            pane = rng.choice([glass,glass,aqua,enamel,pearl,glass])
            p.edge(pane,pt(j+.08),pt(j+1),1,.81,.031,.072)
            if j%11<4 and n>=5:
                p.edge(plank,pt(j+.08),pt(j+1),2.09,.86,.064,.09)
                for k in (.08,.4,.72):
                    p.edge(wood,pt(j+k),pt(j+k+.115),2.09,.889,.168,.1)
            else:
                p.edge(rng.choice([glass,enamel,aqua]),pt(j+.08),pt(j+1),2.09,.86,.031,.072)
    p.finish(f'Curtain wall {i+1:02}')
# Split the original polygon along two seams to preserve a true open skylight.
hx,hy = 4.45,3.63
for half in (foot[:25]+[(hx,-hy),(-hx,-hy)],
             foot[24:]+[foot[0],(-hx,-hy),(-hx,hy),(hx,hy),(hx,-hy)]):
    p = Kit()
    p.lathe([[(x,y,z) for x,y in half] for z in (2.74,2.932)], [cream])
    p.finish('Cobertura')
p = Kit()
for s in (-1,1):
    p.box(petrol,(0,s*hy,3.02),(18.44,.21,.19))
    p.box(gilt,(0,s*hy,3.124),(18.49,.136,.04))
    p.box(brass,(s*hx,0,2.98),(.124,hy*2,.13))
    for y in (-hy+.08, hy-.08):
        p.box(neon,(0,y,2.775),(hx*2,.09,.12))
    for x in (-9.81,10):
        for j in range(3 if x<0 and s>0 else 4):
            u = x+j*.39-1.2
            y = s*4.35 if x>0 or s<0 else 4.17
            p.rounded(petrol,(u,y,3.04),(.35,.972,.23),.07)
            p.box(aqua,(u,y,3.16),(.27,.913,.04))
            for t in (-.4,0,.4):
                p.box(gilt,(u,y+t,3.18),(.29,.022,.034))
for x,y,w,d,h in [(-6,-4.54,4.9,1.33,.42),(7.58,5.53,6.6,2.79,.57),
                   (-.12,6.47,6.8,2.16,.39),(-9.91,.07,1.52,6,.36)]:
    p.rounded(stone,(x,y,2.94+h/2),(w,d,h),.22)
    p.rounded(brass,(x,y,2.94+h*.78),(w+.06,d+.06,.072),.22)
    p.rounded(cream,(x,y,2.94+h),(w+.1,d+.1,.08),.22)
    for j in range(int(w)-1):
        u = x+j-(int(w)-2)/2
        p.pole(enamel,(u,y),h+2.975,h+3.036,.31,n=24)
        p.pole(cyan,(u,y),h+3.02,h+3.05,.265,n=24)
        for i in range(7):
            p.box(ink,(u,y,h+3.065),(.49,.035,.034),i*pi/7)
p.finish('Clerestories & mechanical plant',.009)
# Solar fins set into the roof on either side of the rails.
p = Kit()
for x,y,n in [(-3.68,4.607,7),(6.43,-4.512,8),(1.943,-4.656,6)]:
    p.rounded(petrol,(x,y,2.976),(n*.51+.154,1.312,.087),.066)
    for i in range(n):
        u = x+(i-(n-1)/2)*.51
        p.box(enamel,(u,y,3.039),(.481,1.163,.052))
        for j in range(4):
            p.box(aqua,(u,y-.417+j*.276,3.068),(.431,.019,.009))
p.finish('Painéis solares')
# Roll-formed metal on both aprons, below the sliding tracks.
p = Kit()
for side in (-1,1):
    for j in range(9):
        u = side*(4.748+.512*j)
        p.box(stone,(u,0,2.952),(.036,7.11,.039))
    for j in range(4):
        u = side*(4.969+1.31*j)
        for v in (-3.623,3.623):
            p.box(brass,(u,v,3.131),(.161,.222,.074))
p.finish('Cobertura • trilhos',.01)


p = Kit()
for r,z,m in [(2.3,.23,cream),(2.06,.263,brass),(1.96,.29,petrol)]:
    p.pole(m,(-.7,-6.62),.213,z,r,n=64)
for s in (-1,1):
    for i in range(3):
        p.pole(gilt,(-.7+s*(1.18+.2*i),-7.21),.26,1.71,.065,n=16)
p.rounded(brass,(-.7,-6.86,1.68),(4.21,1.81,.1),.8)
p.rounded(cream,(-.7,-6.86,1.8),(4.25,1.84,.18),.81)
p.rounded(petrol,(-.7,-6.86,1.9),(3.9,1.59,.06),.7)
for j in range(12):
    p.box(gilt,(-2.04+j*.244,-6.87,1.937),(.052,1.56,.035))
p.finish('Entrance • marquise',.012)

group = folder('03   •   Claraboia / opening mechanism')
for s in (-1,1):
    p = Kit()
    for i in range(8):
        for j in range(16):
            def point(k, l):
                phi = (l/16-.5)*1.32
                return (s*hx*k/8, hy*sin(phi)/sin(.66), 3.19+hy*(cos(phi)-cos(.66))/sin(.66))
            a,b,c,d = point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)
            idx = len(p.v)
            p.v.extend([a,b,c,d] if s>0 else [a,d,c,b])
            p.face(range(idx,idx+4), aqua if (i+j//4)%3==0 else glass)
            p.rod(gilt if i in (0,4) else petrol,a,d,.078 if i in (0,4) else .048)
            if i==7:
                p.rod(brass,b,c,.096)
            if j%4==0:
                p.rod(gilt if j==8 else petrol,a,b,.039)
    # Semicircular end panes travel with each half of the barrel vault.
    for i in range(16):
        u,v = point(8,i),point(8,i+1)
        index = len(p.v)
        p.v.extend([u,(u[0],u[1],3.148),(v[0],v[1],3.148),v])
        p.face(range(index,index+4),glass if i%2 else aqua)
        p.rod(brass,u,(u[0],u[1],3.148),.023)
    ob = p.finish('Skylight • '+('East' if s>0 else 'West'))
    for frame in range(73,121):
        ob.location.x = s*(.015+4.64*smooth(frame,73,120))
        keys(ob,frame,'location')


# Interior dimensions are scenic, intentionally oversized for the miniature.
group = folder('04   •   Praça de alimentação')
scale = .39
court = add('Stage',loc=(0,0,.38))
court.scale = (scale,)*3


def world(x,y,z):
    return (x*scale,y*scale,z*scale+.38)



# The food sculptures recur on the sign, the lightbox and the trays.
bun = paint('Brioche', 'FC8A19', .44, .024, .23)
cheese = paint('Queijo', 'FFD924', .36, .024, .42)
lettuce = paint('Alface', '89D63C', .51, .02, .12)
meat = paint('Beef', '592318', .52, grain=35)
crumb = paint('Crispy chicken', 'D6680C', .57, .012, .17, 21)
tomato = paint('Tomate', 'EB3315', .32, .036, .19)
tile = paint('Mint • terrazzo', 'A5BEAD', .26, .1, grain=42)
floor = paint('Honey • terrazzo', 'D0B692', .31, .056, grain=50)


def burger(parent, loc, size, detail=False):
    p = Kit()
    p.profile(bun,(0,0,0),[(-.74,.7),(-.72,.8),(-.64,.9),(-.49,.92),
                              (-.43,.89),(-.42,.79)])
    p.pole(tomato,(0,0),-.43,-.31,.88,n=32)
    for i in range(16):
        a = tau*i/16
        p.ball(lettuce,(.807*sin(a),.807*cos(a),-.272+.04*sin(3*a)),(.196,.196,.1),10)
    p.profile(meat,(0,0,0),[(-.21,.75),(-.182,.925),(-.091,.956),(.012,.923),(.03,.8)])
    p.pole(cheese,(0,0),0,.097,.944,n=32)
    for a in (.27,2,3.8,5.15):
        k = len(p.v)
        p.v.extend([(.993*sin(a+.31),-.993*cos(a+.31),.085),(.994*sin(a),
                    -.994*cos(a),-.147),(.993*sin(a-.31),-.993*cos(a-.31),.085)])
        p.face([k+2,k+1,k],cheese)
    p.profile(bun,(0,0,0),[(.087,.884),(.104,.973),(.17,1),(.289,.989),(.42,.942),
                           (.53,.857),(.655,.702),(.746,.496),(.8,.229),(.81,.054)])
    if detail:
        for j in range(42):
            a = j*2.4
            r = (j/44)**.5*.95
            u = r*sin(a)
            v = r*cos(a)
            p.ball(pearl,(u,v,.226+.595*(1-r*r)**.5),(.048,.026,.026),8)
    ob = p.finish('X-búrguer',parent=parent,loc=loc)
    ob.scale = (size,)*3
    ob.rotation_euler.x = .205
    return ob


def bucket(parent,loc,size,detail=False):
    p = Kit()
    p.pole(pearl,(0,0),-.921,.255,.532,.795,64)
    for j in range(10):
        rings = []
        for z,r in ((-.91,.54),(.26,.805)):
            points = []
            for i in range(6):
                a = tau*(j+i*.011)/10 + .055*i
                points.append((r*cos(a),r*sin(a),z))
            rings.append(points)
        for i in range(5):
            n = len(p.v)
            p.v.extend([rings[0][i],rings[0][i+1],rings[1][i+1],rings[1][i]])
            p.face(range(n,n+4),scarlet)
    p.pole(white,(0,0),-.956,-.889,.567,n=48)
    p.pole(white,(0,0),.213,.319,.849,n=48)
    p.pole(gilt,(0,0),.309,.337,.834,n=48)
    for j,(x,y,z,r) in enumerate([(-.43,.09,.595,.363),(.35,.22,.62,.342),
                                  (.09,-.27,.445,.311),(-.47,-.22,.395,.204),
                                  (.531,-.185,.392,.223)]):
        p.ball(crumb,(x,y,z),(r,r,r*1.074),12)
        if j<2:
            dx = (-1 if j==0 else 1)*.255
            end = (x+dx,y,z+.532)
            p.rod(pearl,(x,y,z),end,.102)
            for k in (-1,1):
                p.ball(pearl,(end[0]+k*.071,y,end[2]),(.097,.092,.116),8)
        if detail:
            for i in range(47):
                t,a = rng.uniform(-1,1),i*2.4
                u,v = r*(1-t*t)**.5*cos(a),r*(1-t*t)**.5*sin(a)
                p.rock(rng.choice([bun,crumb,crumb]),(x+u,y+v,z+r*t),(.073,.069,.076))
    ob = p.finish('Frango',parent=parent,loc=loc)
    ob.scale = (size,)*3
    ob.rotation_euler.x = .095
    return ob


def serve(parent,x,y,z,food,color):
    p = Kit()
    p.rounded(color,(0,0,.021),(.68,.433,.042),.068)
    p.rounded(cream,(0,0,.045),(.623,.382,.011),.053)
    p.pole(color,(.18,.023),.053,.332,.067,.096,20)
    p.pole(pearl,(.18,.023),.168,.214,.083,.091,20)
    p.pole(white,(.18,.023),.329,.368,.102,n=20)
    p.rod(scarlet,(.18,.023,.357),(.214,.023,.49),.011)
    tray = p.finish('Bandeja',.004,parent,(x,y,z))
    food(tray,(-.106,-.024,.184),.149)
    return tray


p = Kit()
p.box(ink,(0,0,.012),(41,25,.024))
for i in range(-16,17):
    for j in range(-9,11):
        mat = floor if abs(i)<=5 else (petrol if abs(i)>7 else tile)
        p.box(mat,(1.19*i,1.19*j,.037),(1.178,1.178,.044))
for s in (-1,1):
    for x in (6.561,8.936):
        p.box(brass,(s*x,.33,.06),(.069,21,.015))
    for j in range(17):
        p.box(petrol,(s*7.73,(j-8)*1.19,.061),(.43,.43,.012),pi/4)
p.finish('Terrazzo • two aisles',.005,parent=court)

p = Kit()
p.box(ink,(0,7.6,3.17),(40,.39,6.26))
for i in range(-16,17):
    x = i*1.15
    p.box(petrol,(x,7.29,3.23),(1.057,.195,6.28))
    p.box(brass,(x+.55,7.1,3.15),(.04,.09,6.29))
    if abs(i)>6:
        p.box(ink,(x,7.01,2.6),(1.1,.09,4))
        p.box(glass,(x,6.95,2.67),(.976,.07,3.63))
        p.box(brass,(x,6.89,3.13),(1.1,.069,.07))
for z,m in ((5.66,brass),(5.78,neon),(5.98,wood)):
    p.box(m,(0,7.02,z),(40,.23,.09))
p.finish('Galeria • concourse',.014,parent=court)


def booth(s, paint1, paint2, food):
    x = s*3.21
    base = add('Chicken' if s<0 else 'Hambúrguer',loc=(x,2.6,0),parent=court)
    p = Kit()
    # Open kitchen with tile, pass, heat lamps and a row of packages.
    p.box(paint2,(0,3.53,2.45),(6.35,.24,4.8))
    for i in range(-7,8):
        for j in range(7):
            p.box(cream if j%4 else stone,(i*.411,3.355,.58+j*.268),(.392,.117,.254))
    p.rounded(ink,(0,2.86,.57),(6,.897,1.04),.14)
    p.rounded(wood,(0,2.78,1.09),(6,.964,.139),.116)
    p.box(ink,(0,2.86,1.83),(5.89,.855,.106))
    p.box(neon,(0,2.58,1.742),(5.69,.196,.063))
    for i in range(16):
        p.box(paint1 if i%3 else cream,(-2.52+i*.337,2.68,1.283),(.274,.293,.246))
    # Fluted rounded kiosk pillars, floating soffit and cornice.
    for side in (-1,1):
        u = 2.99*side
        p.rounded(paint2,(u,1.77,2.31),(.38,3.563,4.56),.176)
        p.pole(brass,(u,.016),.089,3.21,.203,n=28)
        p.pole(paint1,(u,.016),.258,3.04,.209,n=28)
        for k in range(7):
            p.pole(wood,(u+.202*cos(k*pi/6),.016-.202*sin(k*pi/6)),.28,3.024,.023)
    p.rounded(paint2,(0,1.45,3.973),(6.39,4.171,1.657),.42)
    for i in range(-17,18):
        p.box(wood if i%2 else plank,(i*.162,-.661,4.025),(.102,.129,1.342))
    for z,h,m in [(3.12,.131,gilt),(3.214,.063,bulb),(3.34,.201,paint1),
                  (4.757,.174,paint1),(4.88,.087,brass),(4.962,.069,neon),
                  (5.067,.143,cream),(5.175,.097,paint2)]:
        p.rounded(m,(0,1.46,z),(6.398,4.472,h),.492)
    for i in range(-8,9):
        p.box(wood,(i*.329,1.479,5.24),(.146,3.544,.071))
    p.finish('Pórtico • madeira',.022,base)
    p = Kit()
    p.rounded(paint2,(0,-.11,.54),(5.61,1.08,.949),.2)
    p.rounded(paint1,(0,-.12,.553),(5.56,1.11,.709),.161)
    for j in range(30):
        p.box(wood if j%2 else plank,(-2.502+j*.173,-.699,.563),(.115,.09,.669))
    for z,h,m in [(.144,.076,neon),(.214,.053,brass),(.906,.044,brass),
                  (.974,.078,paint2),(1.068,.109,cream)]:
        p.rounded(m,(0,-.16,z),(5.69,1.178,h),.205)
    # Stacked cups and POS terminals on a marble countertop.
    for i in (-1,1):
        x0 = 1.57*i
        p.rounded(ink,(x0,-.28,1.17),(.49,.37,.085),.079)
        p.box(brass,(x0,-.24,1.264),(.113,.093,.182))
        p.box(ink,(x0,-.263,1.425),(.52,.099,.339))
        p.box(cyan,(x0,-.322,1.44),(.426,.044,.216))
        for k in range(5):
            p.pole(paint1,(i*2.269,-.254),1.13+.053*k,1.313+.053*k,.074,.108,n=18)
            p.pole(cream,(i*2.269,-.254),1.292+.053*k,1.324+.053*k,.111,n=18)
    p.finish('Balcão',.012,base)
    serve(base,0,-.49,1.126,food,paint1)
    # Menu lightboxes with dimensional food studies and price strokes.
    p = Kit()
    for i in range(-2,3):
        x0 = i*1.077
        p.box(brass,(x0,.35,2.591),(1.054,.161,.863))
        p.box(pearl if i%2 else ink,(x0,.246,2.591),(.994,.092,.802))
        for j in range(3):
            p.box([paint1,brass,wood][j],(x0+.244,.182,2.799-.108*j),
                  (.358-j*.054,.026,.054))
        p.box(paint1,(x0+.21,.187,2.385),(.318,.04,.138))
        if i==1:
            p.pole(paint1,(x0-.217,.044),2.334,2.757,.11,.166,n=20)
            p.pole(white,(x0-.217,.044),2.506,2.583,.151,.156,n=20)
            p.pole(cream,(x0-.217,.044),2.751,2.787,.174,n=20)
            p.rod(scarlet,(x0-.217,.044,2.78),(x0-.153,.044,2.91),.025)
        elif i==-1:
            for j in range(6):
                u = x0-.339+.051*j
                p.box(sun,(u,.061,2.665+.047*sin(j)),(.042,.049,.317))
            p.box(scarlet,(x0-.218,.038,2.491),(.332,.107,.272))
            p.box(cream,(x0-.218,-.02,2.491),(.208,.021,.055))
        else:
            food(base,(x0-.207,.12,2.579),.242 if s<0 else .254)
    p.finish('Menu board',.012,base)
    # Porthole of warm bulbs and a tangible illuminated sculpture.
    p = Kit()
    for y,r,m in [(-.68,1.348,paint2),(-.801,1.29,gilt),(-.891,1.228,paint1),
                  (-.946,1.107,paint2),(-.999,1.07,ink)]:
        p.rod(m,(0,y+.15,4.39),(0,y,4.39),r,n=72)
    for i in range(36):
        a = tau*i/36
        p.ball(bulb,(1.164*sin(a),-.932,4.39+1.164*cos(a)),(.048,)*3,10)
    for side in (-1,1):
        for j,w in enumerate((.91,1.23,.91)):
            p.box(gilt,(side*2.114,-.746,4.024+j*.19),(w,.096,.085))
            p.box(neon,(side*2.114,-.806,4.024+j*.19),(w-.056,.044,.051))
    p.finish('Letreiro • luzes',.012,base)
    food(base,(0,-1.289,4.351 if s<0 else 4.396),.796 if s<0 else .937,True)


group = folder('05   •   Independently editable food stalls')
booth(-1,scarlet,wine,bucket)
booth(1,lemon,petrol,burger)


group = folder('06   •   Mezzanine & lighting')
p = Kit()
# Recessed gallery ceiling extends across the top of the backdrop, clear of the camera.
p.box(ink,(0,7.6,6.238),(40,4.7,.097))
for i in range(-35,36):
    p.box(wood if i%3==0 else walnut,(i*.511,7.59,6.141),(.19,4.69,.151))
for y in (5.22,6.55):
    p.box(brass,(0,y,6.079),(40,.202,.24))
    p.box(neon,(0,y,5.934),(40,.12,.067))
for s in (-1,1):
    p.box(petrol,(s*9.34,0,6.231),(5.62,10.46,.092))
    p.box(brass,(s*6.54,0,6.094),(.133,10.46,.213))
    for i in range(11):
        p.box(plank,(s*6.74+s*.49*i,0,6.085),(.14,10.46,.19))
p.finish('Forro de madeira',.023,court)


def pendant(x,y,z,r):
    p = Kit()
    p.pole(ink,(0,0),z+.42,6.19,.017)
    p.pole(brass,(0,0),z+.342,z+.519,.081,n=16)
    p.profile(plank,(0,0,z),[(0,r),(.091,.95*r),(.29,.62*r),(.38,.293*r)],40)
    for k in range(22):
        angle = k*tau/22
        p.rod(wood,(r*cos(angle),r*sin(angle),.023+z),
              (.31*r*cos(angle),.31*r*sin(angle),.371+z),.018)
    p.pole(gilt,(0,0),z-.03,z+.056,1.027*r,n=40)
    p.pole(neon,(0,0),z-.063,z-.03,.965*r,n=40)
    p.ball(bulb,(0,0,z-.079),(.143,.143,.153),16)
    p.finish('Luminária',parent=court,loc=(x,y,0))
    lamp('Lamplight',world(x,y,z-.21),'FF8E29',5*r,.28)


for side in (-1,1):
    for k,(x,y,h) in enumerate([(7.14,2,4.77),(8.39,3.4,3.93),(9.62,1,4.82),
                               (7.17,-1.6,5.26),(10.89,4,3.73)]):
        pendant(side*x,y,h,.34 if k%2 else .442)
    for x,y,h in [(7.36,3.8,2.61),(9.71,4.6,3.07),(9.26,.26,1.92),
                  (6.58,-3.72,1.88),(7.67,-3.72,1.48),(10.8,-2.75,2.25)]:
        p = Kit()
        p.profile(petrol,(0,0,0),[(.064,.411),(.163,.46),(.79,.557),(.861,.49)],24)
        p.pole(brass,(0,0),.761,.846,.552,n=24)
        p.pole(walnut,(0,0),.841,.867,.441,n=24)
        p.finish('Vaso',parent=court,loc=(side*x,y,0))
        palm(side*x,y,.83,h,court)

group = folder('07   •   Tables, trays and seating')


def seat(x,y,angle,color):
    p = Kit()
    for s in (-1,1):
        for t in (-1,1):
            p.rod(brass,(s*.233,t*.212,.067),(s*.176,t*.169,.491),.028,.042)
        p.rod(wood,(s*.184,.221,.497),(s*.197,.264,.94),.034)
    p.rounded(color,(0,0,.548),(.593,.541,.147),.172)
    p.rounded(color,(0,.246,.879),(.615,.147,.278),.069)
    p.rounded(brass,(0,.255,1.021),(.611,.141,.039),.067)
    ob = p.finish('Cadeira',.018,court,(x,y,0))
    ob.rotation_euler.z = angle


def table(x,y,food,color,angle):
    p = Kit()
    p.pole(ink,(0,0),.062,.125,.367,.341,32)
    p.pole(brass,(0,0),.121,.81,.083,n=20)
    p.pole(petrol,(0,0),.76,.837,.26,.39,32)
    p.pole(gilt,(0,0),.824,.872,.78,n=48)
    p.pole(wood,(0,0),.879,.952,.792,n=48)
    ob = p.finish('Mesa',.014,court,(x,y,0))
    ob.rotation_euler.z = angle
    serve(ob,-.02,.214,.959,food,color)
    p = Kit()
    p.pole(cream,(0,0),.96,1.16,.089,.116,16)
    for i in range(5):
        a = i*tau/5
        p.rod(fronds[i],(0,0,1.146),(.107*sin(a),.104*cos(a),1.362),.05,.015)
    p.finish('Suculenta',parent=ob,loc=(.26,-.327,0))
    for s in (-1,1):
        seat(x+1.068*s*cos(angle),y+1.068*s*sin(angle),angle-s*pi/2,color)


for s in (-1,1):
    table(s*3.74,-3.62,burger if s>0 else bucket,cyan if s>0 else scarlet,s*.186)
    table(s*6.95,.081,bucket if s>0 else burger,lemon,s*1.14)
    table(s*3.27,-7.38,bucket if s>0 else burger,petrol,-.38*s)
    table(s*8.13,-7.18,burger if s>0 else bucket,scarlet,.73*s)
    table(s*10.77,2.42,burger,cyan,-.32)
table(0,-5.39,burger,lemon,.273)

group = folder('08   •   People')
clay = paint('Clay','DA8C5A',.54)
cacao = paint('Cocoa','915439',.48)
almond = paint('Almond','F2AF79',.51)
hair = paint('Espresso','28191A',.49)
ginger = paint('Chestnut','773E24',.55)
denim = paint('Denim','274774',.58)
papaya = paint('Papaya','FF6540',.4)
mint = paint('Mint','3CCFA2',.46)
indigo = paint('Blueberry','3953A7',.37)


def actor(x,y,angle,shirt,skin,style,*,uniform=False,seated=False,trip=0):
    root = add('Equipe' if uniform else 'Visitante',loc=(x,y,.064),parent=court)
    root.rotation_euler.z = angle
    waist = .596 if seated else .673
    torso = add('Torso',loc=(0,0,waist),parent=root)
    p = Kit()
    p.profile(shirt,(0,0,0),[(-.026,.158),(.012,.211),(.139,.207),
                            (.472,.222),(.557,.187),(.603,.105)],20)
    p.pole(cream,(0,0),.522,.568,.163,n=18)
    p.pole(skin,(0,0),.538,.697,.116,n=16)
    if uniform:
        p.box(cream,(0,-.204,.229),(.248,.034,.338))
        p.box(shirt,(0,-.229,.277),(.159,.026,.084))
        p.box(gilt,(.105,-.185,.474),(.098,.022,.069))
    p.finish('Camisa',.009,torso)
    p = Kit()
    p.ball(skin,(0,-.017,.185),(.226,.238,.253),18)
    hair_mat = ginger if style==1 else hair
    p.ball(hair_mat,(0,.023,.316),(.239,.248,.174),18)
    p.ball(hair_mat,(0,.104,.183),(.229,.135,.211),16)
    for side in (-1,1):
        p.ball(hair,(side*.089,-.237,.19),(.024,.021,.037),10)
        p.ball(skin,(side*.213,-.017,.157),(.05,.047,.059),10)
    p.ball(skin,(0,-.246,.128),(.034,.039,.031),10)
    if uniform:
        p.ball(shirt,(0,.012,.389),(.264,.263,.163),20)
        p.ball(shirt,(0,-.184,.363),(.256,.2,.044),20)
        p.ball(cream,(0,-.219,.435),(.057,.032,.058),12)
    elif style==0:
        p.ball(hair,(0,.131,.49),(.141,.144,.138),12)
        p.pole(lemon,(0,.116),.44,.487,.129,n=16)
    elif style==1:
        p.ball(ginger,(-.103,-.171,.336),(.156,.097,.112),16)
    elif style==2:
        for i in range(10):
            a = i*tau/10
            p.ball(hair,(.184*sin(a),.184*cos(a),.36),(.105,.106,.107),10)
    head = p.finish('Olhar',parent=torso,loc=(0,0,.599))
    arms, legs = [], []
    for s in (-1,1):
        p = Kit()
        knee = (0,-.324,-.057) if seated else (0,0,-.311)
        foot = (0,-.326 if seated else 0, .067-waist)
        p.rod(denim,(0,0,0),knee,.091,.084,12)
        p.rod(denim,knee,foot,.085,.069,12)
        p.ball(denim,knee,(.085,)*3,10)
        p.ball(cream,(0,foot[1]-.048,foot[2]+.006),(.092,.151,.073),12)
        leg = p.finish('Passo',parent=root,loc=(s*.104,0,waist))
        legs.append(leg)
        p = Kit()
        elbow = (s*.073,-.076,-.233)
        hand = (s*.038,-.372,-.163) if seated or uniform or trip else (s*.074,-.167,-.484)
        p.rod(shirt,(0,0,0),elbow,.098,.079,14)
        p.ball(shirt,(0,0,0),(.099,)*3,12)
        p.ball(shirt,elbow,(.078,)*3,12)
        p.rod(skin,elbow,hand,.062,.055,14)
        p.ball(skin,hand,(.076,)*3,12)
        arms.append(p.finish('Mão',parent=torso,loc=(s*.187,0,.467)))
    if trip:
        serve(torso,0,-.417,.351,burger if trip>0 else bucket,scarlet if trip>0 else petrol)
    phase = rng.random()*tau
    for frame in range(76,291,2):
        t = (frame-76)/24
        nod = sin(t*1.86+phase)
        head.rotation_euler.z = .374*nod
        head.rotation_euler.x = .097*sin(3*t+phase)
        keys(head,frame,'rotation_euler')
        if trip:
            root.location.x = x+trip*t
            keys(root,frame,'location')
            # Keep each planted foot still on the tiles as the body moves past it.
            cycle = t*abs(trip)/1.124
            for i,leg in enumerate(legs):
                phase_in_step = (cycle + i*.5) % 1
                swing = max(0,2*phase_in_step-1)
                dy = 1.124*(.25-phase_in_step+smooth(swing,0,1))
                dz = waist-.067-.099*sin(pi*swing)+.048*dy/(waist-.067)
                leg.rotation_euler.x = -atan2(dy,dz)
                leg.scale.z = hypot(dy,dz)/(waist-.067)
                keys(leg,frame,'rotation_euler','scale')
            torso.location.z = waist+.031*sin(cycle*tau)**2
            keys(torso,frame,'location')
        else:
            torso.rotation_euler.z = .193*nod
            keys(torso,frame,'rotation_euler')
            arms[1].rotation_euler.x = -.424*(1+sin(t*2.731+phase))
            keys(arms[1],frame,'rotation_euler')
    return root


for s in (-1,1):
    actor(s*2.12,3.34,0,scarlet if s<0 else lemon,clay,1,uniform=True)
    actor(s*4.67,3.39,0,scarlet if s<0 else lemon,cacao,2,uniform=True)
    actor(s*4.544,1.385,pi+.167*s,mint if s<0 else indigo,almond,0 if s<0 else 2)
    actor(s*4.789,-3.422,-s*pi/2+s*.186,lemon if s<0 else papaya,clay,1,seated=True)
    actor(s*7.399,1.05,-s*pi/2+s*1.14,scarlet if s>0 else cream,cacao,2,seated=True)
actor(1.824,1.348,pi-.293,cyan,cacao,1)
actor(-1.028,-5.678,pi/2+.273,indigo,almond,0,seated=True)
actor(-5.27,-1.323,pi/2,mint,clay,2,trip=1.143)
actor(5.102,-.375,-pi/2,papaya,cacao,0,trip=-1.043)


# Directional accents model the dollhouse under a studio softbox.
group = folder('09   •   Clerestory')
# Latticework beneath the skylight. The camera enters from the clear south side.
p = Kit()
for y in (1.44,3.55):
    p.box(petrol,(0,y,6.326),(13.431,.157,.213))
    p.box(gilt,(0,y,6.221),(13.431,.166,.082))
    for i in range(-12,13):
        p.ball(bulb,(i*.519,y,6.162),(.043,)*3,8)
for j in range(-8,9):
    p.box(brass,(j*.75,3.436,6.391),(.049,3.977,.118))
for side in (-1,1):
    for x in (6.04,6.39):
        p.box(brass,(side*x,3.31,6.345),(.104,3.911,.182))
p.finish('Trellis',.011,court)

group = folder('10   •   Lights & optics')
lamp('Sunset', (-9,-13,24),'FFDFAC',5860,9,(0,0,0),True)
lamp('Soft sky', (14,4,16),'B3E9FF',4850,12,(0,0,0),True)
lamp('Light pool', (4,13,13),'63C9FF',2890,9,(4,4,0))
lamp('Lobby', (-1,-8,1.3),'FFB55A',92,.95)
lamp('Pavement', (7,-11,2.7),'FFC476',95,1)

for ob in group.objects:
    power = ob.data.energy
    for frame, fac in [(77,1),(115,.137)]:
        ob.data.energy = power*fac
        keys(ob.data,frame,'energy')
lamp('Diffuser', world(-1,-4,5.83),'FFE6C6',31,1.37,world(0,2,1),True)
lamp('Rim from gallery', world(5,4,6.07),'92DCFF',33,1.28,world(3,1,1),True)
for side in (-1,1):
    lamp('Sign bounce', world(3.21*side,-.21,4.71),'FFDE9F',2.2,.81,
         world(3.21*side,1.6,4.36))
    lamp('Pass', world(3.21*side,2.69,2.27),'FFCF86',15,.49)
    lamp('Reflector', world(side*4.87,1.836,1.926),'FFD293',1.85,.481)
    lamp('Garden bounce',world(side*7.32,5.89,2.78),'43CEFF',9,.76)
lamp('Warm accent',world(-4.49,-1.14,4.928),'FFA02A',9,.61,world(-2,-1,0),True)
lamp('Cool fill',world(5.66,-2.114,4.865),'95D7FF',18,1.24,world(3,0,.4),True)
camera = add('Crane', bpy.data.cameras.new('Zoom'))
camera.rotation_mode = 'QUATERNION'
camera.data.dof.use_dof = True
camera.data.clip_start = .017
scene.camera = camera

for f in range(1,289):
    # Cubic Hermite curves, slopes in units per frame.
    def pose(*controls):
        return interpolate(f,controls)
    az = radians(pose((1,26,-.35),(74,4,-.26),(116,-7,-.22),
                      (145,-13,0),(235,3,.18),(288,9,.06)))
    alt = radians(pose((1,35,.16),(78,58,.41),(100,64,0),
                       (120,44,-1.05),(131,27,-1.06),(154,13,-.23),
                       (225,7,-.02),(288,8,.024)))
    width = pose((1,54,-.18),(63,41,-.23),(88,28,-.78),(116,10,-.38),
                 (132,7.65,0),(164,8.2,0),(230,7.58,-.011),(288,7.37,-.002))
    lens = pose((1,58,.08),(67,66,0),(95,51,-1),(120,23,-.44),
                (131,21.5,0),(163,24,.056),(288,27,.012))
    y = pose((1,0,0),(94,0,0),(123,.54,.018),(160,.85,.005),(288,1.02,0))
    # Move clear of the south rail while passing beneath the aperture.
    y += .246 * (smooth(f,107,138) - smooth(f,141,174))
    z = pose((1,1.32,.003),(89,3.54,0),(111,1.88,-.076),(129,1.23,0),(288,1.32,0))
    distance = width*lens/36
    sight = Vector((cos(alt)*sin(az),-cos(alt)*cos(az),sin(alt)))
    camera.location = Vector((0,y,z))+distance*sight
    camera.rotation_quaternion = (-sight).to_track_quat('-Z','Y')
    camera.data.lens = lens
    camera.data.shift_x = pose((1,-.114,0),(65,-.111,.00085),(111,0,0),
                               (153,-.105,-.001),(184,-.125,0),(288,-.108,.0001))
    camera.data.dof.focus_distance = distance - .243*smooth(f,120,162)
    camera.data.dof.aperture_fstop = pose((1,.6,.002),(83,.88,.01),
                                        (120,.4,0),(158,.452,0),(288,.484,0))
    keys(camera,f,'location','rotation_quaternion')
    keys(camera.data,f,'lens','shift_x')
    keys(camera.data.dof,f,'focus_distance','aperture_fstop')

for frame, name in [(1,'Avenida'),(73,'Abre'),(120,'Praça'),(158,'Balcões'),
                    (190,'Bandejas'),(288,'Fim')]:
    scene.timeline_markers.new(name, frame=frame)

comp = bpy.data.node_groups.new('Optics', 'CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-330, 0)
glare = comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value = 'Fog Glow'
glare.inputs['Size'].default_value = .48
glare.inputs['Threshold'].default_value = .85
glare.inputs['Strength'].default_value = .77
output = comp.nodes.new('NodeGroupOutput')
output.location = (330, 0)
comp.links.new(layers.outputs['Image'], glare.inputs['Image'])
comp.links.new(glare.outputs['Image'], output.inputs[0])
scene.frame_set(211)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == 'FILE_BROWSER' and space.params:
                space.params.directory = b' ' * 256
                space.params.directory = b'//'
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
if args.preview:
    scene.render.resolution_percentage = args.scale
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        scene.render.filepath = str(work / f'preview_{frame:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(work / 'shot.blend'), compress=True)
