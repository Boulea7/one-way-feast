"""Two journeys by electric rail. Mesh tools and edible sculptures adapted from studio/mall."""
import argparse
from math import atan2, hypot, sqrt, asin, cos, pi, radians, sin, tau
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
scene.name = 'Overnight • The dining cars'
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 384
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 15
scene.render.filepath = '//frames/shot_'
scene.render.use_stamp_filename = False
scene.eevee.taa_render_samples = 16
scene.eevee.shadow_ray_count = 3
# Reserve enough shadow tiles for track-level closeups.
scene.eevee.shadow_pool_size = '1536'
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.world = bpy.data.worlds.new('Twilight')
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.009, .029, .073, 1)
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


ink = paint('Midnight blue', '0C1E2F', .29, .15)
petrol = paint('Glazed ceramic', '125560', .24, .17)
cyan = paint('Atlas green', '2A9597', .32, .08)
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
stop = paint('Brake enamel', 'FF3519', .23, .1, 2)


bun = paint('Brioche', 'FC8A19', .44, .024, .23)
cheese = paint('Queijo', 'FFD924', .36, .024, .42)
lettuce = paint('Alface', '89D63C', .51, .02, .12)
meat = paint('Beef', '592318', .52, grain=35)
crumb = paint('Crispy chicken', 'D6680C', .57, .012, .17, 21)
tomato = paint('Tomate', 'EB3315', .32, .036, .19)


def toasted(material, a, b, scale, grit):
    nt = material.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    tex = nt.nodes.new('ShaderNodeTexCoord')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    for elem, pos, color in zip(ramp.color_ramp.elements,(.298,.661),(a,b)):
        elem.position = pos
        elem.color = (*rgb(color),1)
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 4
    bsdf.inputs['Coat Weight'].default_value = .121
    bsdf.inputs['Coat Roughness'].default_value = .339
    nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],bsdf.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = grit
    bump.inputs['Distance'].default_value = .059
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])


toasted(bun,'CD550E','FFAE3B',6.52,.19)
toasted(crumb,'933410','FFAF3D',18.217,.683)
toasted(meat,'321012','B84113',12.15,.56)


def burger(parent, loc, size, detail=False):
    p = Kit()
    p.profile(bun,(0,0,0),[(-.74,.7),(-.72,.8),(-.64,.9),(-.49,.92),
                              (-.43,.89),(-.42,.79)],96)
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
                           (.53,.857),(.655,.702),(.746,.496),(.8,.229),(.81,.054)],96)
    if detail:
        for j in range(64):
            a = j*2.4+.194*sin(j*3.711)
            r = (j/66)**.5*.94+.017*sin(j*1.215)
            u = r*sin(a)
            v = r*cos(a)
            start = len(p.v)
            normal = Vector((u,v,1.73*sqrt(1-r*r))).normalized()
            c = Vector((u,v,.224+.587*(1-r*r)**.5))
            p.ball(pearl,(0,0,0),(.047,.021,.016),10)
            rotation = normal.to_track_quat('Z','Y')
            for k in range(start,len(p.v)):
                p.v[k] = c+rotation@Vector(p.v[k])
    ob = p.finish('X-búrguer',parent=parent,loc=loc)
    ob.scale = (size,)*3
    for poly in ob.data.polygons:
        poly.use_smooth = len(poly.vertices)==4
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
    p.pole(white,(0,0),-.956,-.889,.567,n=64)
    p.pole(white,(0,0),.213,.319,.849,n=64)
    p.pole(cream,(0,0),.309,.337,.834,n=64)
    p.pole(walnut,(0,0),.335,.344,.773,n=64)
    for j,(x,y,z,r) in enumerate([(-.43,.09,.595,.363),(.35,.22,.62,.342),
                                  (.09,-.362,.462,.347),(-.437,-.344,.433,.248),
                                  (.511,-.224,.419,.257)]):
        p.ball(crumb,(x,y,z),(r,r,r*1.074),24)
        if j<2:
            dx = (-1 if j==0 else 1)*.255
            end = (x+dx,y,z+.532)
            p.rod(pearl,(x,y,z),end,.079)
            for k in (-1,1):
                p.ball(pearl,(end[0]+k*.071,y,end[2]),(.089,.083,.108),14)
        if detail:
            for i in range(112):
                t,a = rng.uniform(-1,1),i*2.4
                u,v = r*(1-t*t)**.5*cos(a),r*(1-t*t)**.5*sin(a)
                p.rock(rng.choice([crumb,crumb,bun,crumb]),(x+u,y+v,z+r*t),(.043,.044,.059))
    ob = p.finish('Frango',parent=parent,loc=loc)
    ob.scale = (size,)*3
    for poly in ob.data.polygons:
        poly.use_smooth = len(poly.vertices)==4
    return ob



# Main line follows +X. Both railheads are at Z=0.
GAUGE, WHEEL, WIRE = .523, .319, 3.62
EAST, LAKE = 400, -4.88
lacquer = paint('Bleu paon • baked enamel','007C8E',.241,.31)
oxford = paint('Oxford blue • enamel','07334A',.242,.37)
metal = paint('Graphite','263141',.35,.54)
chrome = paint('Palladium','C0D9E8',.205,.81)
iron = paint('Cast iron','293951',.32,.47)
copper = paint('Old copper','CA7343',.36,.64)
umber = paint('Sleepers','553936',.53,grain=26)
window = paint('Tea lantern','FFB84A',.29,.03,1.7)
champagne = paint('Amber glass','FF8631',.27,.03,.73)
lampglass = paint('Headlight • halogen','FFF0BD',.22,.15,10)
signal = paint('Go','2AFFB3',.26,.06,5)
lightgold = paint('Yellow gold rim','ECB24D',.22,.57,.1)
garnet = paint('Vermilion stripe','DA2921',.28,.24)
locowindow = paint('Pilot window','164864',.127,.44)
bogey = paint('Forged steel','1A2130',.34,.47)


def line(name,m,points,radius,parent=None):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 2
    data.use_fill_caps = True
    poly = data.splines.new('POLY')
    poly.points.add(len(points)-1)
    poly.points.foreach_set('co',[k for xyz in points for k in (*xyz,1)])
    data.materials.append(m)
    return add(name,data,parent=parent)


def disk(p,m,x,y,z,r,d,n=32):
    p.rod(m,(x,y-d/2,z),(x,y+d/2,z),r,n=n)


def port(p,m,x,y,z,r,d,n=40):
    p.rod(m,(x-d/2,y,z),(x+d/2,y,z),r,n=n)


group = folder('01  •  Étoile de nuit   /   train')
stock = group
train = add('Midnight express')
wheels = []


def axle(parent,x):
    p = Kit()
    disk(p,metal,0,0,0,.069,1.288)
    for s in (-1,1):
        y = s*GAUGE
        disk(p,iron,0,y-s*.079,0,WHEEL+.023,.031,48)
        disk(p,chrome,0,y,0,WHEEL,.131,56)
        disk(p,metal,0,y+s*.067,0,WHEEL-.016,.025,48)
        disk(p,lightgold,0,y+s*.081,0,WHEEL-.031,.018,48)
        disk(p,ink,0,y+s*.093,0,WHEEL-.057,.022,48)
        for j in range(12):
            a = j*tau/12
            v = (GAUGE+.114)*s
            p.rod(brass,(0,v,0),(.266*cos(a),v,.266*sin(a)),.023,.015,8)
            disk(p,gilt,.277*cos(a),v-s*.02,.277*sin(a),.009,.022,8)
        disk(p,copper,0,y+s*.127,0,.103,.057,24)
        disk(p,gilt,0,y+s*.159,0,.078,.034,24)
        disk(p,iron,0,y+s*.181,0,.044,.023,6)
        disk(p,garnet,0,y+s*.196,0,.031,.017,16)
        disk(p,brass,.169,y+s*.138,0,.056,.052,20)
        disk(p,chrome,.169,y+s*.165,0,.032,.022,8)
    wheels.append(p.finish('Wheelset',.003,parent,(x,0,WHEEL)))


def chassis(parent,length):
    p = Kit()
    p.rounded(bogey,(0,0,.665),(length,1.336,.143),.133)
    p.rounded(iron,(0,0,.71),(length+.017,1.39,.036),.136)
    for side in (-1,1):
        p.box(iron,(side*length*.5,0,.495),(.374,.193,.142))
        for k in (-1,1):
            x = side*(length*.5+.036)
            p.rod(metal,(x-.046,k*.431,.539),(x+.046,k*.431,.539),.074)
            port(p,copper,x+side*.04,k*.431,.539,.087,.047,20)
            port(p,iron,x+side*.047,k*.431,.539,.119,.038,20)
        x = side*(length/2-.777)
        for dx in (-.359,.359):
            axle(parent,x+dx)
        p.rounded(iron,(x,0,.483),(1.294,.789,.362),.122)
        for s in (-1,1):
            for h in (.41,.465,.522):
                p.pole(copper,(x,s*.656),h,h+.044,.092,n=14)
            p.rod(iron,(x-.468,s*.69,.619),(x+.468,s*.69,.619),.047)
            for dx in (-.359,.359):
                disk(p,brass,x+dx,s*.704,.619,.04,.092,12)
    for i in range(-3,4):
        p.box(copper if i%2 else iron,(i*.109,0,.427),(.096,1.026,.36))
    p.finish('Springs, buffers & suspension',.007,parent)


def streamline(p,m,levels):
    # Circular front, rounded tail. Each section has its own rake and width.
    rings = []
    for z,aft,front,w in levels:
        ring = []
        for j in range(33):
            a = -pi/2+j*pi/32
            ring.append((front-w+w*cos(a),w*sin(a),z))
        for side in (1,-1):
            for j in range(9):
                a = (pi/2 if side>0 else pi)+j*pi/16
                ring.append((aft+.168+.168*cos(a),side*(w-.168)+.168*sin(a),z))
        rings.append(ring)
    p.lathe(rings,[m]*(len(rings)-1))


def stripe(p,m,z,h,tip,w=.793):
    streamline(p,m,[(z,-2.001,tip,w),(z+h,-2.001,tip,w)])


engine = add('01 • Electric locomotive',parent=train)
chassis(engine,4)
p = Kit()
streamline(p,oxford,[(.681,-1.952,2.067,.712),(.77,-1.986,2.163,.779),
                      (1.316,-1.986,2.148,.779),(1.417,-1.986,2.128,.773)])
streamline(p,lacquer,[(1.242,-1.985,2.192,.781),(1.369,-1.985,2.162,.781),
                      (1.484,-1.985,2.081,.755),(1.551,-1.985,1.994,.693)])
for z,h,m,end in [(.719,.067,brass,2.16),(.813,.027,gilt,2.189),
                  (1.04,.054,brass,2.191),(1.103,.111,cream,2.208),
                  (1.226,.044,lightgold,2.216)]:
    stripe(p,m,z,h,end)
for z in (.886,.94,.994):
    streamline(p,metal,[(z,-1.973,2.176,.783),(z+.018,-1.973,2.178,.783)])
streamline(p,locowindow,[(1.478,-1.979,1.972,.732),(1.989,-1.979,1.597,.732)])
streamline(p,lacquer,[(1.966,-1.983,1.667,.766),(2.038,-1.976,1.633,.77),
                      (2.139,-1.961,1.564,.732),(2.218,-1.918,1.484,.579),
                      (2.254,-1.819,1.416,.331)])
stripe(p,gilt,1.985,.043,1.691,.786)
stripe(p,lightgold,1.508,.046,1.979,.762)
for j in (-2,-1,0,1,2):
    a = j*pi/4
    p.rod(brass,(1.971-.732+.743*cos(a),.743*sin(a),1.548),
          (1.607-.732+.743*cos(a),.743*sin(a),1.996),.036 if j else .044)
for s in (-1,1):
    p.box(lacquer,(-.871,s*.731,1.771),(2.187,.041,.476))
    p.box(gilt,(.212,s*.751,1.771),(.061,.061,.478))
    for u in (-1.633,-1.113,-.594):
        disk(p,brass,u,s*.761,1.771,.178,.046)
        disk(p,ink,u,s*.788,1.771,.147,.037)
        disk(p,window,u,s*.808,1.771,.112,.015)
    for j in range(14):
        p.box(brass,(-1.86+j*.142,s*.785,1.374),(.06,.039,.142))
    for j in range(3):
        p.rod(gilt,(1.58,s*.784,1.393-j*.072),(.864+j*.168,s*.786,1.403-j*.072),.019)
    for j in range(17):
        disk(p,gilt,-1.833+.189*j,s*.794,.894,.017,.019,10)
    p.box(brass,(-1.726,s*.787,1.165),(.048,.041,.644))
    p.box(chrome,(-1.6,s*.816,1.211),(.05,.041,.159))
for x,y,z,r in [(2.175,0,1.377,.232),(2.07,-.413,1.019,.103),(2.07,.413,1.019,.103)]:
    port(p,oxford,x-.079,y,z,1.115*r,.249)
    port(p,brass,x+.043,y,z,r,.068)
    port(p,iron,x+.081,y,z,.858*r,.031)
    port(p,lampglass,x+.098,y,z,.709*r,.018)
    p.ball(lampglass,(x+.115,y,z),(.174*r,.649*r,.649*r))
for i in range(11):
    p.box(brass,(2.122-.227*abs((i-5)*.114),(i-5)*.114,.632),(.109,.051,.24))
p.finish('Streamline • headlamp, shell & bands',.007,engine)


p = Kit()
for s in (-1,1):
    p.rod(brass,(.521,.167*s,2.329),(1.087,.167*s,2.329),.045,.119,20)
    port(p,ink,1.088,.167*s,2.329,.104,.014)
    p.pole(brass,(.524,.167*s),2.207,2.309,.044)
    p.box(oxford,(-.767,.309*s,2.243),(1.332,.141,.142))
    for u in (-1.207,-.342):
        for j in range(4):
            p.pole(cream,(u,.308*s),2.285+.041*j,2.321+.041*j,.071,.054,12)
        y = .287*s
        knee = -.774+1.003*(-1 if u<-.8 else 1)
        p.rod(brass,(u,y,2.45),(knee,y,2.978),.028)
        p.rod(gilt,(knee,y,2.978),(-.774,y,WIRE-.063),.03)
        disk(p,copper,knee,y,2.978,.063,.078,16)
p.rod(iron,(-.774,-.572,WIRE-.045),(-.774,.572,WIRE-.045),.045)
p.finish('Twin horns & diamond pantograph',.005,engine)
lamp_head = lamp('Headlight beam',(2.367,0,1.379),'FFDF9A',331,.084,(7.27,0,-.21),kind='SPOT')
lamp_head.data.spot_size = radians(47)
lamp_head.data.spot_blend = .735
lamp_head.parent = engine
lamp('Golden bloom',(2.421,0,1.41),'FFBD52',3,.143).parent=engine
emission = lampglass.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
for f,power,strength in [(8,28,.6),(16,394,12),(23,333,9),(192,333,9),(193,69,3)]:
    lamp_head.data.energy = power
    emission.default_value = strength
    keys(lamp_head.data,f,'energy')
    keys(emission,f,'default_value')

offers = []
for i,(name,x,meal,trim,accent) in enumerate([
        ('02 • Diner',-4.004,burger,oxford,sun),
        ('03 • Buffet',-7.814,bucket,wine,garnet)]):
    car = add(name,loc=(x,0,0),parent=train)
    chassis(car,3.588)
    p = Kit()
    for m,z,h,w,d in [(gilt,.748,.073,3.62,1.482),(trim,.928,.328,3.611,1.452),
                      (brass,1.088,.076,3.631,1.499),(cream,1.15,.059,3.624,1.483),
                      (lacquer,1.413,.501,3.609,1.421),(accent,1.662,.034,3.625,1.487),
                      (brass,1.702,.064,3.669,1.521),(oxford,1.769,.096,3.667,1.547),
                      (lacquer,1.836,.082,3.482,1.379),(brass,1.893,.053,3.379,1.222)]:
        p.rounded(m,(0,0,z),(w,d,h),.193)
    for s in (-1,1):
        for j in range(7):
            u = (j-3)*.431
            p.box(brass,(u,s*.72,1.415),(.369,.052,.397))
            p.box(ink,(u,s*.754,1.415),(.331,.029,.36))
            p.box(window if j%3 else champagne,(u,s*.779,1.414),(.282,.028,.307))
            p.box(cream,(u,s*.792,1.481),(.291,.029,.017))
            p.box(brass,(u,s*.724,.932),(.364,.037,.197))
            p.box(trim,(u,s*.743,.932),(.331,.029,.163))
        for k in (-1,1):
            p.box(brass,(k*1.55,s*.701,1.287),(.032,.061,.758))
        for j in range(14):
            p.ball(bulb,(-1.416+j*.218,s*.761,1.713),(.027,)*3,8)
    p.pole(oxford,(0,0),1.909,1.979,.789,.751,48)
    p.pole(bulb,(0,0),1.975,2.003,.745,n=48)
    p.pole(gilt,(0,0),1.999,2.054,.766,.713,48)
    if i:
        for s in (-1,1):
            port(p,brass,-1.832,s*.439,1.015,.096,.083)
            port(p,stop,-1.885,s*.439,1.015,.073,.034)
        p.box(ink,(-1.814,0,1.375),(.084,.612,.506))
        p.box(window,(-1.864,0,1.401),(.036,.482,.349))
    p.finish('Brass gallery',.009,car)
    offers.append(meal(car,(0,0,2.661 if i==0 else 2.647),.823 if i==0 else .637,True))


def route(f):
    if f<=192:
        t = (f-1)/24
        return .277*t + 3.956*(t*t/6.8 if t<3.4 else t-1.7)
    return EAST+3.463*(f-193)/24


for frame in range(1,385):
    distance = route(frame)
    train.location.x = distance
    keys(train,frame,'location')
    for obj in wheels:
        obj.rotation_euler.y = distance/WHEEL
        keys(obj,frame,'rotation_euler')


group = folder('02  •  Permanent way')
ballast = paint('Crushed granite','253349',.78,grain=25)
slate = paint('Wet slate','1A2D46',.293,.33,grain=9)
rock = paint('Shale','32465C',.58)
ties = paint('Treated oak','6D4840',.56,grain=22)


def rails(lo,hi):
    p = Kit()
    for s in (-1,1):
        y = s*GAUGE
        for z,d,h,m in [(-.136,.157,.037,metal),(-.079,.056,.095,copper),
                        (-.024,.094,.048,chrome)]:
            p.box(m,((lo+hi)/2,y,z),(hi-lo,d,h))
    p.finish('Main line',.009)
    p = Kit()
    for j in range(round((hi-lo)/.44)):
        x = lo+j*.44
        p.box(ties if j%3==0 else umber,(x,0,-.22),(.222,1.793,.137))
        for s in (-1,1):
            p.box(metal,(x,s*GAUGE,-.153),(.164,.353,.026))
            for t in (-1,1):
                p.pole(brass,(x,s*GAUGE+t*.123),-.151,-.089,.031,n=6)
    p.finish('Sleepers & rail chairs',.008)
    line('Contact cable',copper,[(lo,0,WIRE+.015),(hi,0,WIRE+.015)],.015)
    p = Kit()
    for u in range(lo,hi,11):
        p.pole(iron,(u,1.14),-.324,4.472,.071,.046)
        p.pole(brass,(u,1.14),-.331,.677,.115,.101)
        for z in (3.735,4.239,4.479):
            p.pole(brass,(u,1.14),z,z+.083,.119)
        p.rod(brass,(u,1.14,3.857),(u,-.149,3.857),.029)
        p.rod(iron,(u,1.14,4.28),(u,.046,3.879),.021)
        for i in range(4):
            p.pole(cream,(u,.167),3.673+i*.049,3.713+i*.049,.066,.042)
        p.rod(brass,(u,.175,3.696),(u,0,WIRE+.023),.021)
        for k in range(11):
            h = 4.283-.424*sin(k*pi/11)
            h1 = 4.283-.424*sin((k+1)*pi/11)
            p.rod(iron,(u+k,0,h),(u+k+1,0,h1),.013,n=6)
            if k%2==0:
                p.pole(metal,(u+k,0),WIRE+.017,h,.011,n=6)
    p.finish('Catenary')


rails(-38,64)
p = Kit()
p.box(slate,(2,8,-.575),(159,130,.29))
p.box(ballast,(13,0,-.379),(102,2.01,.266))
for i in range(1620):
    x = rng.uniform(-17,44)
    y = rng.choice((-1,1))*rng.uniform(.93,1.383)
    p.rock(rng.choice([rock,iron,ballast]),(x,y,-.367),
           (rng.uniform(.057,.141),.118,rng.uniform(.049,.136)))
p.finish('Ballast bed')


def turnout(x):
    t = x-6.65
    return .088+.072*t+.044*t*t


p = Kit()
for j in range(34):
    x = 6.65+j*.44
    y = turnout(x)
    if y>1.68:
        p.box(umber,(x,y,-.22),(.243,2.002,.146),atan2(.072+.088*(x-6.65),1))
    elif y>.085:
        p.box(umber,(x,.888+y/2,-.221),(.221,y,.137))
for j in range(72):
    x = 6.65+j*.194
    for s in (-1,1):
        a = (x,turnout(x)+s*GAUGE)
        b = (x+.194,turnout(x+.194)+s*GAUGE)
        if j>=10:
            p.edge(chrome,a,b,-.032,.044,.068)
            p.edge(copper,a,b,-.102,.093,.049)
        else:
            p.edge(iron,a,b,-.121,.066,.049)
for y in (-.378,.379):
    p.box(chrome,(10.486,y,-.038),(1.452,.052,.054))
p.finish('Diverging line & guard rails')
for s in (-1,1):
    p = Kit()
    p.edge(chrome,(-1.94,0),(0,0),-.036,.063,.056)
    p.edge(iron,(-1.94,0),(0,0),-.108,.082,.062)
    tongue = p.finish('Point blade',.007,loc=(8.59,s*GAUGE+turnout(8.59),0))
    for f,a in [(56,.139),(62,.078)]:
        tongue.rotation_euler.z = a
        keys(tongue,f,'rotation_euler')
p = Kit()
p.box(iron,(6.72,-1.17,-.238),(.643,.541,.297))
p.pole(brass,(6.72,-1.17),-.137,.762,.061)
p.finish('Point machine',.024)
p = Kit()
p.box(oxford,(0,0,0),(.297,.287,.314))
p.box(stop,(0,-.151,0),(.247,.023,.207))
p.box(signal,(.151,0,0),(.027,.235,.202))
p.box(gilt,(0,0,.181),(.325,.324,.057))
p.pole(brass,(0,0),.194,.378,.027)
p.box(scarlet,(0,0,.357),(.465,.053,.126))
p.box(white,(0,0,.36),(.31,.072,.058))
switch = p.finish('Switch target',.006,loc=(6.72,-1.17,.786))
for f,a in [(56,0),(62,-pi/2)]:
    switch.rotation_euler.z = a
    keys(switch,f,'rotation_euler')
p=Kit()
p.box(iron,(6.65,0,-.128),(.061,2.105,.059))
p.pole(copper,(6.65,-.771),-.146,-.077,.091)
stretcher=p.finish('Point rod',.007)
for f,dy in [(56,-.073),(62,.044)]:
    stretcher.location.y=dy
    keys(stretcher,f,'location')

group = folder('03  •  Viaduct')
crossing = group
rails(EAST-48,EAST+84)
p = Kit()
p.box(oxford,(EAST+18,0,-.472),(132,2.67,.417))
p.box(copper,(EAST+18,0,-.376),(132,2.781,.089))
p.box(iron,(EAST+18,0,-.738),(132,2.546,.137))
for x in range(EAST-48,EAST+84,6):
    p.box(iron,(x,0,-2.824),(.727,2.36,4.245))
    p.box(oxford,(x,0,-4.547),(1.302,2.87,.77))
    p.box(brass,(x,0,-4.165),(1.182,2.751,.079))
    p.box(copper,(x,0,-2.842),(.931,2.482,.206))
    for side in (-1,1):
        y = side*1.259
        for k in range(12):
            u = x+k*.5
            p.pole(iron,(u,y),-.342,.034,.018,n=8)
            if k%3==0:
                p.pole(neon,(u,y),.03,.119,.047,n=8)
        p.rod(brass,(x,y,.029),(x+6,y,.029),.024)
        p.rod(iron,(x,y,-.145),(x+6,y,-.145),.014)
    for j in range(28):
        a = j*pi/28
        b = (j+1)*pi/28
        xa,za = x+3+2.659*cos(a),-3.107+2.061*sin(a)
        xb,zb = x+3+2.659*cos(b),-3.107+2.061*sin(b)
        p.lathe([[(xa,y,za),(xb,y,zb),(xb,y,-.724),(xa,y,-.724)] for y in (-1.118,1.118)],
                [petrol if j%2 else oxford])
        for side in (-1,1):
            y = side*1.149
            p.rod(brass,(xa,y,za),(xb,y,zb),.073,n=8)
            p.rod(copper,(xa,y,za+.153),(xb,y,zb+.153),.027,n=8)
p.finish('Arches • brass reveals')


group = folder('04  •  Grand Central • platform')
umberglass = paint('Windows • orange','FF8423',.31,.01,1.27)
opal = paint('Windows • opal','FFE4A1',.33,.024,2.59)
brick = paint('Kiln-fired bricks','B24934',.62,grain=11)
granite = paint('Sandstone trim','CEAD81',.52,grain=14)
p = Kit()
p.rounded(ink,(-5,3.88,-.039),(20.41,5.06,.804),.27)
p.rounded(stone,(-5,3.88,.344),(20.51,5.21,.129),.22)
for j in range(44):
    p.box(granite,(-14.84+j*.461,1.413,.41),(.432,.254,.093))
    if j%3==0:
        p.box(neon,(-14.84+j*.461,1.309,.147),(.344,.075,.045))
p.box(lemon,(-5,1.831,.42),(20.33,.092,.057))
for j in range(8):
    x = -14.04+2.049*j
    p.pole(oxford,(x,2.644),.399,4.11,.116,.073,12)
    p.pole(brass,(x,2.644),.407,1.043,.163,.148,12)
    for s in (-1,1):
        p.rod(brass,(x,2.644,3.129),(x+s*.97,2.644,4.079),.049)
        p.rod(iron,(x,2.644,3.262),(x,2.644+.77*s,4.079),.062)
    p.pole(brass,(x+.611,2.19),3.089,4.119,.029)
    p.pole(copper,(x+.611,2.19),3.11,3.337,.297,.08,18)
    p.ball(bulb,(x+.611,2.19,3.059),(.157,.157,.146))
    if j%2:
        lamp('Station lantern',(x+.611,2.19,2.95),'FF9333',57,.34)
p.rounded(petrol,(-6.809,3.164,4.144),(16.219,2.977,.159),.169)
p.box(gilt,(-6.809,1.655,4.103),(16.18,.109,.115))
p.box(neon,(-6.809,1.654,4.056),(16.18,.106,.038))
for i in range(24):
    p.box(copper,(-14.616+i*.679,3.164,4.235),(.052,2.914,.079))
p.finish('Platform & canopy',.011)
p = Kit()
p.box(brick,(-4.379,6.301,2.753),(16.841,3.356,4.707))
p.box(oxford,(-4.379,6.301,5.216),(17.13,3.628,.249))
p.box(brass,(-4.379,6.301,5.351),(17.16,3.671,.106))
for j in range(15):
    x = -12.083+j*1.076
    p.box(granite,(x,4.61,2.05),(.877,.184,2.771))
    p.box(oxford,(x,4.484,2.06),(.801,.106,2.576))
    p.box(umberglass,(x,4.423,2.29),(.675,.071,1.913))
    for z in (1.941,2.639):
        p.box(iron,(x,4.379,z),(.737,.064,.064))
    p.box(ink,(x,4.371,2.29),(.058,.076,1.987))
    disk(p,brass,x,4.492,3.29,.431,.268)
    disk(p,opal,x,4.328,3.29,.329,.074)
p.finish('Station • arched windows',.017)
p = Kit()
p.box(brick,(0,0,3.6),(2.349,2.638,6.533))
for z,w,m in [(.682,2.586,granite),(4.762,2.514,brass),(6.812,2.533,granite),
              (7.011,2.686,oxford),(7.169,2.566,brass)]:
    p.box(m,(0,0,z),(w,w+.351,.178))
for s in (-1,1):
    p.box(granite,(s*1.089,-1.32,3.6),(.149,.131,6.223))
    p.pole(oxford,(s*.953,-1.131),7.167,7.869,.111,.067)
    p.ball(gilt,(s*.953,-1.131,7.927),(.12,)*3)
for y,r,m in [(-1.341,.971,ink),(-1.492,.891,brass),(-1.54,.802,opal)]:
    disk(p,m,0,y,5.823,r,.13,64)
for i in range(12):
    a=i*tau/12
    p.rod(ink,(.607*sin(a),-1.624,5.823+.607*cos(a)),(.731*sin(a),-1.624,5.823+.731*cos(a)),.036)
for a,r in [(.813,.611),(-1.121,.421)]:
    p.rod(ink,(0,-1.646,5.823),(r*sin(a),-1.646,5.823+r*cos(a)),.044)
disk(p,brass,0,-1.699,5.823,.093,.054)
p.pole(petrol,(0,0),7.253,8.376,1.489,.227,8)
p.pole(brass,(0,0),8.313,9.016,.111,.041)
p.ball(bulb,(0,0,9.061),(.133,)*3)
p.finish('Clock tower',.029,loc=(2.665,4.816,0))
for x in (-12.4,-8.415,-4.125,-.22,3.57):
    p = Kit()
    for i in range(4):
        p.box(wood,(0,.07*i,.794),(1.78,.058,.043))
        p.box(plank,(0,.201,.928+i*.106),(1.78,.078,.068))
    for s in (-1,1):
        p.pole(iron,(s*.692,.114),.411,.814,.064)
    p.finish('Bench',.01,loc=(x,3.014,0))


def streetlight(x,y,z,h):
    p = Kit()
    p.pole(iron,(0,0),0,h,.069,.036)
    p.pole(brass,(0,0),0,h*.204,.13,.098)
    p.pole(copper,(0,0),h,h+.094,.181,.216)
    p.pole(opal,(0,0),h+.09,h+.587,.153,.219,8)
    p.pole(iron,(0,0),h+.581,h+.797,.308,.08,8)
    p.ball(gilt,(0,0,h+.804),(.089,)*3)
    p.finish('Lamp post',parent=None,loc=(x,y,z))
    lamp('Amber pool',(x,y,h+z+.253),'FF9E3E',34,.268)


for i in range(11):
    streetlight(-14+i*4.52,2.132 if i<5 else 6.073,.407 if i<5 else -.42,1.591 if i<5 else 2.46)

group = folder('05  •  Night skyline')
tower_mats = [paint('Indigo • '+str(j),c,.39,.16,.083) for j,c in enumerate(
    ['112741','2B4260','1D3958','315770','233855'])]
sky_mats = [paint('Haze • '+str(j),c,.4,.16,.38) for j,c in enumerate(
    ['355176','264269','24395F'])]
sky_blue = paint('Cold lamps','7ACEDA',.33,.03,1.2)
dusk = paint('Cold lamps • lit','326889',.39,.07,.394)
lit = [window,champagne,opal,dusk,sky_blue,dusk,umberglass]
for row in range(3):
    p = Kit()
    x = -65
    while x<64:
        w = rng.uniform(1.887,5.232)
        h = rng.uniform(2.378,7.114)+row*2.736
        y = 11+row*8.591+rng.uniform(0,5)
        base = rng.choice(tower_mats if row<2 else sky_mats)
        p.box(base,(x,y,h/2-.473),(w,3.1,h))
        p.box(oxford,(x,y,h-.452),(w+.173,3.274,.153))
        p.box(base,(x,y,h-.069),(w*.682,2.399,.721))
        if rng.random()<.315:
            p.pole(iron,(x,y),h,h+1.752,.078,.028)
            p.ball(stop,(x,y,h+1.778),(.051,)*3,8)
        for j in range(int(h/.657)-1):
            for k in range(int(w/.563)):
                m = rng.choice(lit) if rng.random()<.285 else ink
                p.box(m,(x-w/2+.33+k*.562,y-1.563,.314+j*.656),(.281,.041,.327))
        x+=w+rng.uniform(.315,1.18)
    p.finish('City • tier '+str(row+1))


# The night and day sets are separated by 400 units. The river is a tinted sheet
# over a true mirrored stage, so each moving wheel has a corresponding reflection.
group = folder('06  •  The estuary')
for collection in (stock,crossing):
    mirror = add('The other shore • '+collection.name[:2],loc=(0,0,2*LAKE))
    mirror.instance_type = 'COLLECTION'
    mirror.instance_collection = collection
    mirror.scale.z = -1
water = paint('River • blue glaze','387191',.211,.27,grain=2.7)
water.surface_render_method = 'BLENDED'
water.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = .635
p = Kit()
p.v = [(EAST+x,y,LAKE) for x,y in [(-154,-121),(159,-121),(159,169),(-154,169)]]
p.face(range(4),water)
p.finish('Mirror • translucent glaze')

group = folder('07  •  Sunrise')
solar = paint('Sunrise','FFEFA9',.27,.02,6)
sun_axis = Vector((sin(radians(47)),cos(radians(47)),0))
sun_center = Vector((EAST+22,0,0))+sun_axis*154
p = Kit()
p.rod(solar,sun_center+Vector((0,0,17)),sun_center+sun_axis*.871+Vector((0,0,17)),8.91,n=96)
p.finish('Sun • brass disc')

# A wraparound painted cyclorama built from a mesh with a vertical emission gradient.
def backdrop(name,x,colors):
    mat = bpy.data.materials.new(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    coords = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'
    for i,(pos,color) in enumerate(colors):
        stop = ramp.color_ramp.elements[i] if i<2 else ramp.color_ramp.elements.new(pos)
        stop.position = pos
        stop.color = (*rgb(color),1)
    em = nodes.new('ShaderNodeEmission')
    links.new(coords.outputs['Generated'],sep.inputs['Vector'])
    links.new(sep.outputs['Z'],ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'],em.inputs['Color'])
    links.new(em.outputs[0],nodes['Material Output'].inputs['Surface'])
    p = Kit()
    p.lathe([[(x+179*cos(j*tau/96),179*sin(j*tau/96),z) for j in range(96)]
             for z in (-120,120)],[mat],False)
    p.finish(name)


backdrop('Prussian sky',4,[(0,'142552'),(.476,'385987'),(.528,'20406C'),
                           (.63,'091330'),(1,'03091F')])
backdrop('Apricot sky',EAST+18,[(0,'1D3865'),(.374,'CF7984'),(.483,'F99658'),
                               (.541,'FFCC80'),(.643,'C88187'),(.745,'324882'),(1,'12192A')])


def glow(name,color,power=1):
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    m.diffuse_color = (*rgb(color),1)
    sh = tree.nodes.new('ShaderNodeEmission')
    sh.inputs['Color'].default_value = m.diffuse_color
    sh.inputs['Strength'].default_value = power
    tree.links.new(sh.outputs[0],tree.nodes['Material Output'].inputs[0])
    return m


ridge_axis = Vector((sin(radians(32)),cos(radians(32)),0))
cross_axis = Vector((ridge_axis.y,-ridge_axis.x,0))


def valley(d,u,z):
    return Vector((EAST+15,0,z))+ridge_axis*d+cross_axis*u


# Each folded ridge changes hue and saturation with the distance.
for layer,(d,low,high,c1,c2,c3) in enumerate([
        (132,4.2,22.1,'EE9368','FFBC7B','F5A269'),
        (106,1.7,15.3,'C06769','E8916C','DA786A'),
        (79,1.1,9.8,'934C64','BE6665','AC5568'),
        (57,-1.2,5.3,'593D5C','93465B','754260'),
        (34,-3.1,1.8,'263451','5B354F','403251')]):
    shades = [glow('Ridge • '+c,c) for c in (c1,c2,c3)]
    p = Kit()
    ridge = []
    for j in range(-16,121):
        u = (j-52)*d*.021
        y = d*(1+.015*sin(j*.73+layer))
        a = .5+.24*sin(j*.289+layer*.377)+.192*sin(j*.633+layer*1.55)+.045*rng.uniform(-1,1)
        a *= 1-.57*max(0,1-abs((u/d-.23)*3.2))
        ridge.append(valley(y,u,low+(high-low)*a))
    for j,(a,b) in enumerate(zip(ridge,ridge[1:])):
        def toe(t,k):
            return t+Vector((0,0,LAKE-.44-t.z))-ridge_axis*(d*.047)+cross_axis*(d*.033*sin(k*.27))
        bot1,bot2 = toe(a,j),toe(b,j+1)
        n = len(p.v)
        p.v.extend((bot1,bot2,b,a))
        p.face(range(n,n+4),shades[0 if a.z<b.z and layer<4 else 2])
        if layer<3:
            n = len(p.v)
            p.v.extend([a-ridge_axis*.013,b-ridge_axis*.013,b.lerp(bot2,.07+.154*rng.random())-ridge_axis*.013,
                        a.lerp(bot1,.05+.11*rng.random())-ridge_axis*.013])
            p.face(range(n,n+4),shades[1])
    p.finish('Ridge '+str(layer+1))
    if layer>=3:
        p=Kit()
        for j in range(615):
            k=rng.randrange(134)
            pos=ridge[k].lerp(ridge[k+1],rng.random())
            h = rng.uniform(.138,.993)
            p.pole(shades[0],pos.xy,pos.z-.533,pos.z+h,.127+h*.142,.01,6)
        p.finish('Ridges • fir forest')

cloud_a = glow('Rose gold','F3A180')
cloud_b = glow('Honey','FFDA98',1.06)
cloud_c = glow('Ember rim','FFC677',1.24)
p = Kit()
for i in range(21):
    x = rng.uniform(-84,85)
    h = rng.uniform(12,43)
    d = rng.uniform(123,137)
    length = rng.uniform(3,16)
    for j in range(3):
        u = x+rng.uniform(-6,6)
        v = valley(d-j*.7,u,h+j*.56)
        r = length*rng.uniform(.54,1.39)
        p.rod(cloud_a if j else cloud_b,v-cross_axis*r,v,.026,.317,8)
        p.rod(cloud_a if j else cloud_b,v,v+cross_axis*r,.317,.016,8)
        if j==0:
            p.rod(cloud_c,v-cross_axis*r*.66-Vector((0,0,.274)),
                  v+cross_axis*r*.74-Vector((0,0,.274)),.045,.045,8)
p.finish('Wind swept cirrus')
p = Kit()
bird = glow('Migratory birds','513752')
migrating = add('Swifts')
for j in range(7):
    v = valley(53,-3.7+j*1.52,11.85-abs(j-3)*.573+rng.uniform(-.23,.23))
    for k in (-1,1):
        p = Kit()
        p.rod(bird,(0,0,0),(.23,0,.156),.024,.049,7)
        p.rod(bird,(.23,0,.156),(.51,0,.099),.049,.006,7)
        wing = p.finish('Wing',parent=migrating,loc=v)
        wing.rotation_euler.z = atan2(cross_axis.y,cross_axis.x)+(pi if k<0 else 0)
        for f in range(193,385,2):
            wing.rotation_euler.y = .096+.327*sin(.517*f+j)*(.5+.5*sin(.081*f+j))
            keys(wing,f,'rotation_euler')
for f,shift in [(193,-5),(384,4)]:
    migrating.location=cross_axis*shift
    keys(migrating,f,'location')


sunlit = []
wave_shades = [glow('Glint '+c,c,k) for c,k in
               [('573653',1),('8B4259',1),('BE695C',1),('FFC063',1.2),('FFE4A6',2.7)]]
for phase in range(4):
    p = Kit()
    for j in range(718):
        depth = rng.uniform(-18,33)
        u = rng.uniform(-38,44)
        mat = rng.choice(wave_shades[:3])
        c = valley(depth,u,LAKE+.017+phase*.005)
        if abs(c.y)<1.76:
            continue
        extent = rng.uniform(.081,.662)
        width = rng.uniform(.008,.042)
        idx = len(p.v)
        p.v.extend((c-cross_axis*extent,c-ridge_axis*width,
                    c+cross_axis*extent,c+ridge_axis*width))
        p.face(range(idx,idx+4),mat)
    wave = p.finish('River glitter • '+str(phase))
    for f in range(193,389,4):
        wave.location = cross_axis*.132*sin((f-193)/19+phase*1.6)
        keys(wave,f,'location')
# Reflect the actual disc below the river and centre three moving bands on the specular path.
for phase in range(3):
    p = Kit()
    for j in range(253):
        depth = rng.uniform(-13,24)
        scatter = rng.gauss(0,1.08)
        mat = wave_shades[4 if abs(scatter)<.64 and j%3 else 3 if abs(scatter)<1.61 else 2]
        extent = rng.uniform(.069,.447)
        width = rng.uniform(.014,.061)
        idx = len(p.v)
        p.v.extend([(scatter-extent,depth,0),(scatter,depth-width,0),
                    (scatter+extent,depth,0),(scatter,depth+width,0)])
        p.face(range(idx,idx+4),mat)
    sunlit.append(p.finish('Sun glitter • '+str(phase)))
p = Kit()
for x in range(EAST-18,EAST+54,6):
    for z in (-1.39,-2.321,-3.485):
        disk(p,copper,x,-1.19,z,.14,.077,16)
        disk(p,gilt,x,-1.23,z,.081,.059,16)
    for j in range(17):
        a = pi*(.09+.82*j/16)
        x0,z0 = x+3+2.659*cos(a),-2.819+2.061*sin(a)
        disk(p,neon,x0,-1.17,z0,.048,.043,12)
    p.box(brass,(x,0,-.29),(.044,2.692,.066))
p.finish('Festoon • bridge')

group = folder('08  •  Lanterns & travellers')
pine = [paint('Needles '+str(j),c,.52,.04,.06) for j,c in enumerate(
    ['082733','0E444D','146369','2A8280','336E6B'])]


def fir(x,y,z,h):
    p=Kit()
    p.pole(wood,(0,0),0,.44,.052,.031)
    for j in range(4):
        base = .151+j*.184
        p.profile(rng.choice(pine[j:j+2]),(0,0,0),[(base,.297-j*.048),
                  (base+.036,.295-j*.048),(base+.28,.065-j*.013),(base+.383,.013)],10)
    ob=p.finish('Fir',loc=(x,y,z))
    ob.scale=(h,)*3


for j in range(33):
    fir(-17+j*1.754,8.11+rng.uniform(-1,1),-.429,rng.uniform(1.84,4.412))
for x in (4.88,5.53,6.75,8.06,10.38,17.42,19.52,21.71,24.58,26.84,29.14,31.28):
    fir(x,rng.uniform(2.14,3.76),-.424,rng.uniform(1.268,2.743))
for x in (13.27,18.72,21.8,26.07,30.914,35.12):
    fir(x,-5.34,-.43,rng.uniform(1.518,2.89))
for x in (15.51,20.43,28.57,34.21):
    streetlight(x,-4.713,-.431,1.71)
p=Kit()
p.box(oxford,(12,-4.54,-.314),(68,.21,.206))
for i in range(104):
    u = -17+i*.581
    p.pole(iron,(u,-4.539),-.374,.448,.036,n=8)
    if i%4==0:
        p.pole(brass,(u,-4.539),.406,.558,.062,n=8)
        p.pole(bulb,(u,-4.539),.562,.675,.054,n=8)
for z in (.203,.454):
    p.rod(copper,(-17,-4.539,z),(43,-4.539,z),.034)
p.finish('Foreground railings')
p=Kit()
for x in range(-13,42,3):
    for j in range(7):
        p.rock(rng.choice(pine),(x+rng.uniform(-.91,.91),-4.885,-.31),
               (.429,.483,rng.uniform(.39,.755)))
p.finish('Hedgerow')

skin = [paint('Porcelain '+str(i),c,.47) for i,c in enumerate(
        ['F4BB8B','974C36','D87A4B'])]
for i,x in enumerate([-13.3,-11.4,-9.63,-8.97,-6.726,-6.18,-3.283,-2.519,-.87,.347,1.572,2.322,4.16]):
    p=Kit()
    coat = rng.choice([cyan,lacquer,wine,cream,scarlet,lemon])
    face = rng.choice(skin)
    for s in (-1,1):
        p.pole(ink,(s*.073,0),.046,.471,.055)
        p.ball(iron,(s*.073,-.029,.058),(.071,.098,.059),10)
        if s<0 or i%3:
            p.rod(coat,(s*.145,0,.846),(s*.183,-.06,.568),.064,.056)
            p.ball(face,(s*.183,-.061,.554),(.056,)*3,10)
        p.ball(ink,(s*.067,-.161,1.067),(.022,)*3,8)
    p.profile(coat,(0,0,0),[(.337,.183),(.733,.165),(.826,.187),(.905,.084)],16)
    p.ball(face,(0,0,1.056),(.163,.171,.194))
    p.ball(walnut,(0,.036,1.142),(.182,.167,.139))
    p.pole(ink,(0,0),1.183,1.232,.206,n=16)
    p.pole(coat,(0,0),1.229,1.344,.164,.132,16)
    p.pole(gilt,(0,0),1.231,1.262,.174,n=16)
    if i%2:
        p.rounded(plank,(.316,.085,.193),(.313,.203,.379),.04)
        p.box(gilt,(.316,.085,.209),(.323,.212,.055))
    ob=p.finish('Passenger',.005,loc=(x,rng.uniform(1.725,2.52),.424))
    ob.rotation_euler.z=rng.uniform(-.17,1.074)
    if i%3==0:
        p=Kit()
        p.rod(coat,(0,0,0),(.129,-.022,.212),.069,.052)
        p.rod(coat,(.129,-.022,.212),(.147,-.041,.364),.052,.044)
        p.ball(face,(.147,-.04,.388),(.06,)*3,10)
        waving=p.finish('Farewell',parent=ob,loc=(.137,0,.804))
        for frame in range(1,193,3):
            waving.rotation_euler.y = .146+.359*sin(frame*.277+i*2.7)
            keys(waving,frame,'rotation_euler')

# Beam falloff is local to the lamp and view-dependent at the silhouette.
group = stock
beam = bpy.data.materials.new('Dust in headlamp')
beam.surface_render_method = 'BLENDED'
tree = beam.node_tree
nodes,links = tree.nodes,tree.links
shader = nodes.new('ShaderNodeEmission')
shader.inputs['Color'].default_value = (*rgb('FFDD9B'),1)
transparent = nodes.new('ShaderNodeBsdfTransparent')
mix = nodes.new('ShaderNodeMixShader')
additive = nodes.new('ShaderNodeAddShader')
coords = nodes.new('ShaderNodeTexCoord')
xyz = nodes.new('ShaderNodeSeparateXYZ')
fac = nodes.new('ShaderNodeLayerWeight')
fade = nodes.new('ShaderNodeMath')
fade.operation = 'SUBTRACT'
fade.inputs[0].default_value = 1
inverse = nodes.new('ShaderNodeMath')
inverse.operation = 'SUBTRACT'
inverse.inputs[0].default_value = 1
mul = nodes.new('ShaderNodeMath')
mul.operation = 'MULTIPLY'
power = nodes.new('ShaderNodeMath')
power.operation = 'POWER'
power.inputs[1].default_value = 1.871
links.new(coords.outputs['Generated'],xyz.inputs['Vector'])
links.new(xyz.outputs['X'],fade.inputs[1])
links.new(fac.outputs['Facing'],inverse.inputs[1])
links.new(fade.outputs[0],mul.inputs[0])
links.new(inverse.outputs[0],mul.inputs[1])
links.new(mul.outputs[0],power.inputs[0])
links.new(power.outputs[0],mix.inputs[0])
links.new(transparent.outputs[0],mix.inputs[1])
links.new(transparent.outputs[0],additive.inputs[0])
links.new(shader.outputs[0],additive.inputs[1])
links.new(additive.outputs[0],mix.inputs[2])
links.new(mix.outputs[0],nodes['Material Output'].inputs[0])
p=Kit()
p.rod(beam,(2.318,0,1.376),(6.43,0,.373),.125,1.139,112)
cone = p.finish('Conical headlamp shaft',parent=engine)
for f,weight in [(8,0),(16,.267),(23,.221),(192,.221),(193,.015)]:
    shader.inputs['Strength'].default_value=weight
    keys(shader.inputs['Strength'],f,'default_value')

group = folder('09  •  Stage lighting')
lamp('Night station',(-2,1,10),'FF9044',513,5.18,(0,2,0),True)
lamp('Blue vault',(9,11,18),'5889FF',2641,12,(5,4,0),True)
lamp('Platform raking light',(21,4,7),'F19D49',652,7,(17,0,1))
lamp('Sky',(19,-7,19),'5CA3FF',1427,12,(11,3,0))
lamp('Portico',(-.946,-1.413,3.727),'FFB663',76,3.96,(-1.38,2.954,1.6))
lamp('Rail bed',(1.113,-1.536,.173),'4DB7FF',3.49,.361)
lamp('Clock uplight',(2.081,1.584,4.102),'FFB655',30,1.181,(2.115,3.82,5.131))
lamp('Gold hour',(EAST+26,13,12),'FF9145',5407,11,(EAST+9,1,0),True)
lamp('Reflection',(EAST+14,-7,-2.7),'FF904A',348,6,(EAST+16,-.6,-.812))
lamp('Lake fill',(EAST+9,-12,12),'9BC8FF',1769,12,(EAST+9,0,-1))
for name,xyz,target,color,powers,size,shadows in [
        ('Silk key',(1,-5,6),(-2,0,1),'FFDE9C',(337,425),4,True),
        ('Glint',(-6,1.7,6),(-5,0,1),'84DFFF',(273,122),3,False),
        ('Brass kicker',(4,-2,1.3),(1,0,.661),'FFB35B',(68,39),2.1,False),
        ('Softbox',(-5,-5,3.416),(-5,0,1.626),'95DAFF',(218,237),4.4,False)]:
    ob = lamp(name,xyz,color,powers[0],size,target,shadows)
    ob.parent = train
    for f,power in [(192,powers[0]),(193,powers[1])]:
        ob.data.energy = power
        keys(ob.data,f,'energy')

camera = add('Dolly',bpy.data.cameras.new('Zephyr'))
camera.rotation_mode = 'QUATERNION'
camera.data.dof.use_dof = True
camera.data.clip_start = .021
camera.data.clip_end = 303
scene.camera = camera


for f,label in [(1,'Wheels'),(8,'Ignition'),(28,'Horn'),(56,'Points'),(66,'Running clear'),
                (93,'Frog'),(167,'Farewell'),(193,'Dawn • CUT'),(246,'Bridge'),
                (276,'Waterline'),(315,'Sunlight'),(384,'End')]:
    scene.timeline_markers.new(label,frame=f)

for f in range(1,385):
    def pose(*controls):
        return interpolate(f,controls)
    if f<=192:
        az = pose((1,19,.78),(39,53,0),(87,34,-.28),(192,17,-.133))
        alt = pose((1,3.3,.09),(34,5,.067),(91,13,.14),(192,20,.036))
        width = pose((1,2.434,.029),(24,3.42,.107),(49,8,.276),
                     (81,18.2,.139),(126,20.81,.023),(192,22.19,.014))
        lens = pose((1,50,-.19),(45,38,0),(103,52,.218),(192,62,.031))
        dx = pose((1,1.262,.009),(21,1.402,0),(48,-.092,-.135),
                  (88,-3.531,-.017),(192,-3.692,0))
        z = pose((1,.233,.007),(30,1.131,.018),(79,1.763,.007),(192,1.714,0))
        shift = -.141*smooth(f,36,84)
        focus = pose((1,-.643,0),(22,-.824,-.03),(40,-1.416,0),
                     (91,-.531,0),(192,-.232,0))
        aperture = pose((1,.768,0),(25,.62,0),(72,.357,-.004),(192,.299,0))
    else:
        az = pose((193,-4,-.46),(243,-26,-.32),(302,-35,-.035),(384,-36,-.004))
        alt = pose((193,41,-.352),(245,9,-.526),(276,-2,0),(384,3.71,.057))
        width = pose((193,8.142,.072),(246,17.223,.211),(280,22.31,.084),(384,28.169,.041))
        lens = pose((193,48,-.117),(250,38,0),(384,46,.04))
        dx = pose((193,-5.843,.038),(272,-3.857,.007),(384,-3.624,.001))
        z = pose((193,1.942,-.012),(245,.864,-.029),(301,-.494,-.008),(384,-.75,0))
        shift = -.124*smooth(f,221,285)
        focus = pose((193,-.388,0),(243,0,0),(384,.138,0))
        aperture = pose((193,.583,0),(246,.568,-.005),(315,.391,-.001),(384,.356,0))
    yaw,pitch = radians(az),radians(alt)
    sight = Vector((cos(pitch)*sin(yaw),-cos(pitch)*cos(yaw),sin(pitch)))
    distance = width*lens/36
    camera.location = Vector((route(f)+dx,0,z))+distance*sight
    if f>=193:
        virtual = sun_center+Vector((0,0,2*LAKE-17))
        ray = virtual-camera.location
        reach = (LAKE-camera.location.z)/ray.z
        centre = camera.location+reach*ray
        for i,ob in enumerate(sunlit):
            ob.location = centre+Vector((.273*sin(f*.077+i*2.2),0,.047+.004*i))
            ob.rotation_euler.z = -atan2(ray.x,ray.y)
            keys(ob,f,'location','rotation_euler')
    camera.rotation_quaternion = (-sight).to_track_quat('-Z','Y')
    camera.data.lens = lens
    camera.data.shift_x = shift
    camera.data.dof.focus_distance = distance+focus
    camera.data.dof.aperture_fstop = aperture
    keys(camera,f,'location','rotation_quaternion')
    keys(camera.data,f,'lens','shift_x')
    keys(camera.data.dof,f,'focus_distance','aperture_fstop')

comp = bpy.data.node_groups.new('Optics', 'CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-330, 0)
glare = comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value = 'Fog Glow'
glare.inputs['Size'].default_value = .67
glare.inputs['Threshold'].default_value = .85
glare.inputs['Strength'].default_value = 1.01
output = comp.nodes.new('NodeGroupOutput')
output.location = (330, 0)
comp.links.new(layers.outputs['Image'], glare.inputs['Image'])
comp.links.new(glare.outputs['Image'], output.inputs[0])
scene.frame_set(101)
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
