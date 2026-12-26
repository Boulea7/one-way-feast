"""One Way Feast · Two isolated exchanges. Build in Blender 5.3."""
import argparse
import json
from math import cos, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parents[1]/"solver/path")]
from two_regions import check, ROOT
from motion import CUES, MAIN, LOOP, REST, LAST, PERIOD, berths, ease, pose
from clearance import review
from tracer import wire
from motion import train, beat, RADIUS, HALF

result = check(ROOT/"data")
states = result["states"]
docks = [berths(s["paths"]) for s in states]
assert not review(docks)
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--width", type=int, default=1088)
parser.add_argument("--samples", type=int, default=8)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
out = args.out.resolve()
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Start Blender in background with --factory-startup.")
if not args.preview and (out / "shot.blend").exists():
    raise FileExistsError("Choose an unused output directory.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
out.mkdir(exist_ok=True, parents=True)
scene.name = "Interlocking · OK & WI+MI"
scene["states"] = json.dumps(states, sort_keys=True)
scene["blocks"] = json.dumps(result["blocks"], sort_keys=True)
scene.frame_start, scene.frame_end = 1, LAST
render = scene.render
render.engine = "BLENDER_EEVEE"
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage = 100
render.threads_mode, render.threads = "FIXED", 3
render.fps, render.fps_base = 24, 1
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.compression = 20
render.filepath = "//frames/shot_"
render.use_motion_blur = True
render.motion_blur_shutter = .34
scene.eevee.taa_render_samples = 18
scene.eevee.shadow_pool_size = "1536"
scene.eevee.shadow_ray_count = 2
scene.eevee.shadow_step_count = 8
scene.eevee.motion_blur_steps = 1
scene.eevee.use_fast_gi = True
scene.eevee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
scene.eevee.fast_gi_distance = .45
scene.eevee.fast_gi_ray_count = 2
scene.eevee.bokeh_max_size = 240
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Blue hour")
scene.world.color = (.042, .084, .155)
rng = random.Random(1923)
front, side = (pi / 2, 0, 0), (0, pi / 2, 0)


def group(title):
    col = bpy.data.collections.new(title)
    scene.collection.children.link(col)
    return col


def obj(title, data=None, pos=(0, 0, 0), angles=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(title, data)
    layer.objects.link(ob)
    ob.parent = parent
    ob.location = pos
    ob.rotation_euler = angles
    return ob


def mesh(title, verts, faces, mat, pos=(0, 0, 0), angles=(0, 0, 0), parent=None):
    data = bpy.data.meshes.new(title)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(mat)
    return obj(title, data, pos, angles, parent)


def rgb(hexcode):
    def lin(i):
        x = int(hexcode[i:i+2], 16) / 255
        return x / 12.92 if x <= .04045 else ((x+.055) / 1.055) ** 2.4
    return tuple(lin(i) for i in (0, 2, 4)) + (1,)


def coat(title, tone, rough=.35, metal=0, glaze=0, grain=0, emission=0):
    mat = bpy.data.materials.new(title)
    mat.diffuse_color = rgb(tone)
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = mat.diffuse_color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = glaze
    p.inputs["Coat Roughness"].default_value = .18
    p.inputs["Emission Color"].default_value = mat.diffuse_color
    p.inputs["Emission Strength"].default_value = emission
    if grain:
        uv = nt.nodes.new("ShaderNodeTexCoord")
        uv.location = -1120, -60
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = -890, -60
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 2.5
        nt.links.new(uv.outputs["Object"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = -480, -100
        bump.inputs["Distance"].default_value = .13 / grain
        bump.inputs["Strength"].default_value = .21
        nt.links.new(noise.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return mat


def glow(mat, keys):
    strength = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for frame, value in keys:
        strength.default_value = value
        strength.keyframe_insert("default_value", frame=frame)


def profile(name, mat, pos, depth, bevel, ring, angles, parent):
    # Extrude a rounded profile with a second, independent radius along its rim.
    b = min(bevel, depth * .49)
    steps = 3 if b else 0
    verts, faces = [], []
    for sign in (-1, 1):
        for k in range(steps + 1):
            theta = (k if sign > 0 else steps - k) * pi / 2 / max(steps, 1)
            z = sign * (depth / 2 - b + b * sin(theta))
            poly = ring(b * (1 - cos(theta)))
            count, base = len(poly), len(verts)
            verts.extend((x, y, z) for x, y in poly)
            if base:
                for i in range(count):
                    p, q = base + i, base + (i + 1) % count
                    faces.append((p-count, q-count, q, p))
    faces.extend([tuple(reversed(range(count))), tuple(range(base, base + count))])
    ob = mesh(name, verts, faces, mat, pos, angles, parent)
    for face in ob.data.polygons[:-2]:
        face.use_smooth = True
    return ob


def plate(name, mat, pos, size, radius, bevel, angles=front, parent=None):
    w, h, d = size
    rad = min(radius, w * .499, h * .499)
    steps = 12 if rad > .12 else 6
    def ring(inset):
        r = max(.0001, rad - inset)
        a, b = w/2 - inset - r, h/2 - inset - r
        return [(sx*a + r*cos((j + i/steps) * pi/2),
                 sy*b + r*sin((j + i/steps) * pi/2))
                for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
                for i in range(steps + 1)]
    return profile(name, mat, pos, d, bevel, ring, angles, parent)


def deck(name, mat, pos, size, radius, bevel):
    return plate(name, mat, pos, size, radius, bevel, (0, 0, 0))


def disk(name, mat, pos, radius, depth, bevel=.005, angles=(0, 0, 0), parent=None, teeth=0):
    n = 4*teeth if teeth else 36
    def ring(t):
        return [((radius - t - (.018 if teeth and i % 4 < 2 else 0)) * cos(i*tau/n),
                 (radius - t - (.018 if teeth and i % 4 < 2 else 0)) * sin(i*tau/n))
                for i in range(n)]
    return profile(name, mat, pos, depth, bevel, ring, angles, parent)


def label(text, pos, width, height, mat, parent=None, angles=(0, 0, 0)):
    data = bpy.data.curves.new(text, "FONT")
    data.body = text
    data.align_x, data.align_y = "CENTER", "CENTER"
    data.extrude = .006
    data.bevel_depth = .003
    data.materials.append(mat)
    ob = obj(text, data, pos, angles, parent)
    bpy.context.view_layer.update()
    bounds = [Vector(v) for v in ob.bound_box]
    dims = max(bounds, key=lambda p: p.x).x - min(bounds, key=lambda p: p.x).x
    high = max(p.y for p in bounds) - min(p.y for p in bounds)
    center = (min(p.x for p in bounds)+dims/2, min(p.y for p in bounds)+high/2)
    m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob, do_unlink=True)
    for v in m.vertices:
        v.co.x -= center[0]
        v.co.y -= center[1]
    lettering = obj(text, m, pos, angles, parent)
    lettering.scale = (width/dims, height/high, height/high)
    return lettering


sea = coat("Petrol · stove enamel", "076267", .285, .34, .32, 86)
jade = coat("Lagoon · trim", "189694", .25, .32, .38, 80)
dark = coat("Deep sea · bakelite", "05212B", .28, .18, .3, 110)
ink = coat("Black · roller rubber", "07111B", .54, grain=100)
brass = coat("Champagne brass", "FFCB77", .225, .85, .12, 175)
bronze = coat("Patinated brass", "89552C", .32, .76, grain=110)
felt = coat("Velvet · peacock", "073139", .48, .08, .05, 98)
blue = coat("Night counter", "061326", .37, .16, .12, 106)
slot = coat("Rail · charcoal", "031016", .39, .1, grain=125)
matte = coat("Patinated rim", "BE884B", .31, .78, grain=190)
cream = coat("Enamel · print", "FFE4A2", .37, .2, emission=.23)
plaque = coat("Black enamel", "072132", .49, .1, grain=96)
plaque.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .15


def sphere(name, mat, pos, radii, segments=40, bands=20):
    verts = [(0, 0, -radii[2])]
    faces = []
    for i in range(1, bands):
        a = pi*i/bands - pi/2
        for j in range(segments):
            t = j*tau/segments
            verts.append((radii[0]*cos(a)*cos(t), radii[1]*cos(a)*sin(t), radii[2]*sin(a)))
    last = len(verts)
    verts.append((0, 0, radii[2]))
    for j in range(segments):
        u, v = 1+j, 1+(j+1)%segments
        faces.append((0, v, u))
        for i in range(bands-2):
            faces.append((u, v, v+segments, u+segments))
            u, v = u+segments, v+segments
        faces.append((u, v, last))
    ob = mesh(name, verts, faces, mat, pos)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def screw(x, y, z, r=.059):
    disk("Seat", dark, (x,y,z), r+.012, .022)
    disk("Screw", brass, (x,y,z+.01), r, .036, .015)
    plate("Slot", bronze, (x,y,z+.028), (r*1.4,r*.23,.004),
          .005,.001,(0,0,rng.uniform(-pi,pi)))


def star(x, y, z, r, mat):
    mesh("Compass", [(x+r*cos(i*pi/4)*(.382 if i%2 else 1),
                       y+r*sin(i*pi/4)*(.382 if i%2 else 1), z)
                      for i in range(8)], [tuple(range(8))], mat)


nickel = coat("Silver bearing", "CCD7E1", .211, .88, grain=160)
iron = coat("Blued steel", "213548", .29, .64, .16, 153)
wood = coat("Oiled sleepers", "6A412A", .49, .09, grain=140)
frost = coat("Aluminium", "D0D9DD", .338, .76, grain=95)
gunmetal = coat("Graphite", "121E25", .37, .13, grain=90)
navy = coat("Midnight", "082538", .395, .17, .13, 96)
paint = coat("Porcelain letterpress", "031022", .60)
paint.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .12

OFF = "17222D"
CORAL, GREEN, TUNGSTEN, ICE = "FF2014", "19FFD2", "FFB542", "35CBFF"


def filament(name, color, energy, base=OFF):
    mat = coat(name,base,.266,.16,.18)
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Emission Color"].default_value = rgb(color)
    glow(mat,energy)
    return mat


def arrow(name, pos, w, h, mat, sign=1, parent=None):
    shape = [(-.5,-.16),(.093,-.16),(.093,-.5),(.5,0),(.093,.5),(.093,.16),(-.5,.16)]
    ob = mesh(name, [(x*w,y*h,0) for x,y in shape],[tuple(range(len(shape)))],
              mat,pos,(0,0,pi if sign == -1 else 0),parent)
    ob.modifiers.new("Paint", "SOLIDIFY").thickness = .009
    return ob


def pipe(name, path, mat, r, loop=False, parent=None):
    curve = bpy.data.curves.new(name,"CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = 3
    line = curve.splines.new("POLY")
    line.points.add(len(path)-1)
    for p, co in zip(line.points,path):
        p.co = (*co,1)
    line.use_cyclic_u = loop
    curve.use_fill_caps = True
    curve.materials.append(mat)
    return obj(name,curve,parent=parent)


ring_pulses = [(1,0),(295,0),(296,4.8),(304,2.75),(395,2.75),(398,0),
               (487,0),(488,4.8),(496,2.75),(587,2.75),(590,0)]
fault = filament("Independent circuit", CORAL, ring_pulses, "351C24")
safe = filament("Through route", GREEN,
                [(1,1.25),(203,1.25),(206,0),(679,0),(680,4.4),(691,2.27)])
line = filament("Open route", TUNGSTEN,
                [(1,1.68),(203,1.68),(206,0),(287,0),(288,4),(297,1.75),(395,1.75),(398,0),
                 (479,0),(480,4),(489,1.75),(587,1.75),(590,0),(671,0),(672,3.8),(681,2.12)])
main_color = line.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
for f,color in [(1,TUNGSTEN),(590,TUNGSTEN),(665,GREEN)]:
    main_color.default_value = rgb(color)
    main_color.keyframe_insert("default_value",frame=f)


layer = group("01 · Signal box")
for name,m,z,w,h,d,r,b in [
    ("Plinth",ink,.121,11.85,5.84,.241,.63,.112),
    ("Bakelite",sea,.32,12.204,6.149,.469,.705,.208),
    ("Shadow line",dark,.433,12.236,6.181,.152,.712,.057),
    ("Piping",brass,.41,12.257,6.201,.05,.73,.021),
    ("Flanged lid",sea,.599,12.245,6.184,.46,.709,.194),
    ("Outer trim",brass,.814,11.913,5.852,.106,.607,.042),
    ("Gasket",dark,.852,11.783,5.722,.069,.532,.031),
    ("Enamel keyline",jade,.871,11.701,5.64,.067,.51,.03),
    ("Track bed",navy,.892,11.625,5.563,.052,.46,.021)]:
    deck(name,m,(0,0,z),(w,h,d),r,b)
for s in (-1,1):
    for t in (-1,1):
        screw(s*5.476,t*2.446,.919,.098)
    for j in range(4):
        plate("Cooling fins",dark,(6.109*s,-.04,.532+.057*j),(.03,3.4-.13*j,.046),.014,.009,side)
    for j in range(5):
        plate("Art deco fluting",brass if j==2 else dark,
              (s*3.343,-3.08,.46+.052*j),(3.263-.125*abs(j-2),.029,.061),.014,.009)
    deck("Divider",iron,(s*4.523,-.413,.924),(1.718,.036,.022),.017,.01)
plate("Escutcheon",brass,(0,-3.088,.552),(2.61,.367,.082),.143,.033)
plate("Enamel",dark,(0,-3.13,.552),(2.557,.31,.036),.138,.016)
label("ONE WAY FEAST",(0,-3.154,.552),1.89,.155,cream,None,front)
for s in (-1,1):
    disk("Rivet",brass,(s*1.128,-3.149,.552),.043,.024,.011,front)

# Main line. Everything outside the two terminals stays in its original order.
layer = group("02 · Through road")
deck("Track recess",ink,(0,MAIN,.925),(11.24,.92,.059),.316,.024)
for i in range(-28,29):
    x = .186*i
    deck("Tie",wood if i%3 else bronze,(x,MAIN,.957),(.093,.809,.058),.035,.013)
for s in (-1,1):
    deck("Foot",iron,(0,MAIN+s*.265,.992),(10.69,.147,.041),.065,.019)
    deck("Rail",nickel,(0,MAIN+s*.265,1.035),(10.689,.074,.072),.036,.025)
    deck("Gauge mark",bronze,(0,MAIN+s*.484,.924),(10.371,.017,.013),.008,.006)
    disk("End stop",iron,(5.425*s,MAIN,.999),.308,.14,.051)
    disk("Signal rim",brass,(5.425*s,MAIN,1.066),.25,.082,.032)
    disk("Hood",ink,(5.425*s,MAIN,1.097),.205,.038,.018)
disk("Origin",line,(-5.425,MAIN,1.124),.116,.028,.013)
arrow("Destination",(5.425,MAIN,1.129),.303,.269,line)
deck("Guide light",line,(0,MAIN,1.021),(10.59,.141,.095),.06,.04)
for j in (-1,1):
    for k in range(3):
        deck("Wing",matte,(j*(2.549-.085*k),-2.327-.081*k,.929),
             (2.366-.259*k,.032,.019),.015,.008)
    star(j*4.052,-2.417,.931,.127,matte)

# The isolated circuit is a raised capsule. Read from left to right across
# its top, then return on the lower track. No crossing with the main line.
layer = group("03 · Isolated circuit")
R, cx = RADIUS, HALF
cy = LOOP-R


def stadium(z,r):
    return [(s*cx+r*cos(pi*(j+i/48-.5)),cy+r*sin(pi*(j+i/48-.5)),z)
            for j,s in enumerate((1,-1)) for i in range(49)]


deck("Bypass recess",ink,(0,cy,.929),(2*(cx+R+.309),2*(R+.31),.038),R+.307,.013)
deck("Central fascia",navy,(0,cy,.952),(2*(cx+R-.324),2*(R-.322),.067),R-.326,.029)
for j in (-1,1):
    pipe("Shoulder",stadium(.951,R+j*.269),iron,.032,True)
    pipe("Running rail",stadium(1.024,R+j*.202),matte,.039,True)
    pipe("Edge light",stadium(1.041,R+j*.199),fault,.029,True)
    for k in range(-13,14):
        deck("Tie",bronze,(k*.2,cy+j*R,.968),(.073,.544,.037),.021,.012)
    for k in range(-6,7):
        a = k*pi/13
        plate("Tie",bronze,(j*(cx+R*cos(a)),cy+R*sin(a),.968),(.548,.082,.037),
              .021,.012,(0,0,j*a))
pipe("Scarlet line",stadium(1.004,R),fault,.083,True)
for x in (-1.79,0,1.79):
    deck("Direction recess",gunmetal,(x,LOOP-2*R,1.068),(.653,.327,.067),.123,.027)
    arrow("Return",(x,LOOP-2*R,1.111),.421,.224,fault,-1)

# Interlocked semaphore: a green through aspect, or a red stop aspect.
for sign in (-1,1):
    for j in range(3):
        deck("Signal wings",matte,(sign*(1.585-.065*j),cy+.083-.093*j,1.004),
             (1.306-.294*j,.036,.028),.018,.011)
    star(sign*2.491,cy,1.01,.127,cream)
deck("Signal housing",iron,(0,cy,1.007),(1.538,.624,.099),.312,.048)
deck("Brass",brass,(0,cy,1.055),(1.474,.556,.091),.267,.036)
deck("Signal black",ink,(0,cy,1.088),(1.412,.497,.042),.236,.017)
for x,m in [(-.368,fault),(.368,safe)]:
    disk("Reflector",bronze,(x,cy,1.124),.199,.057,.024)
    sphere("Aspect",m,(x,cy,1.154),(.164,.164,.085))

# Interlocking levers. Each handle is a physical pivot with a separate
# backlit plate. Both banks are dark in position zero, both lit in mask 3.
layer = group("04 · Switches")
lever_y = .78
for bit,(x,name,color,ball_color) in enumerate([(-4.746,"OK",TUNGSTEN,"FF990C"),
                                               (4.746,"WI + MI",ICE,"00B9E8")]):
    events = [(12+192,1),(12+384,0),(12+576,1)] if bit == 0 else [(18+384,1)]
    pulse = [(1,0)]
    for f,active in events:
        pulse += [(f-1,0 if active else 1.7),(f,3.3 if active else 0),(f+7,1.7 if active else 0)]
    live = filament("Relay "+str(bit),color,pulse)
    ball = coat("Handle "+name,ball_color,.229,.143,.51,grain=105,emission=.054)
    deck("Lever base",dark,(x,lever_y,.953),(1.429,2.211,.152),.371,.068)
    deck("Bronze surround",brass,(x,lever_y,1.012),(1.362,2.125,.13),.322,.061)
    deck("Enamel bed",iron,(x,lever_y,1.055),(1.269,2.029,.104),.259,.048)
    deck("Lever slot",ink,(x,lever_y,1.109),(.471,1.731,.066),.234,.032)
    for s in (-1,1):
        for j in range(-4,5):
            length = .206 if j in (-4,0,4) else .104
            deck("Notch",frost,(x+s*(.334+.5*length),lever_y+.173*j,1.111),
                 (length,.027,.015),.013,.006)
        disk("Hinge",brass,(x+s*.299,lever_y,1.22),.21,.141,.025,side,teeth=40)
        disk("Locknut",nickel,(x+s*.391,lever_y,1.22),.169,.064,.023,side)
    disk("Axle",iron,(x,lever_y,1.22),.172,.88,.021,side)
    pivot = obj("Handle "+str(bit),pos=(x,lever_y,1.229))
    pivot["change"] = tuple(result["changes"])[bit]
    for z,r,d,m in [(.376,.083,.624,nickel),(.221,.12,.16,brass),(.644,.131,.115,brass),
                    (.749,.176,.125,dark)]:
        disk("Lever",m,(0,0,z),r,d,.024,parent=pivot)
    top = sphere("Switch "+str(bit),ball,(0,0,.858),(.291,.291,.288))
    top.parent = pivot
    disk("Chrome",brass,(0,0,.842),.301,.046,.019,parent=pivot)
    disk("Signal",live,(0,0,.855),.307,.023,.009,parent=pivot)
    def detent(f,angle):
        pivot.rotation_euler.x = radians(angle)
        pivot.keyframe_insert("rotation_euler",frame=f)
    detent(1,54)
    for f,active in events:
        sign = -1 if active else 1
        for df,a in [(-10,-54),(-6,-41),(0,58),(3,52),(6,54)]:
            detent(f+df,sign*a)
    deck("Switch ID",matte,(x,2.297,.947),(1.253,.502,.085),.153,.036)
    deck("Inset",plaque,(x,2.297,.986),(1.203,.451,.059),.134,.027)
    label(name,(x,2.346,1.024),.49 if not bit else .939,.193,cream)
    deck("Pilot "+name,live,(x,2.159,1.023),(.856,.047,.033),.023,.014)

# Double-sided ceramic magnetic tiles. The glyph and arrow underneath are
# exposed by a half turn around the local Y axis. No texture or font file.
palette = dict(zip("ABCDEFGH", ("82E7D0","C7E772","FFE259","FF9443",
                                "FF799D","C9A2FC","64BEFF","FFDEAB")))
tiles = []
for i,(letter,color) in enumerate(palette.items()):
    layer = group(f"05.{letter} · Block {letter}")
    tile = obj("Block "+letter)
    tile["first"],tile["last"] = result["blocks"][letter]
    tile["count"] = tile["last"]-tile["first"]+1
    tiles.append(tile)
    mat = coat("Enamel "+letter,color,.318,.092,.125,grain=164)
    mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .25
    start = 16+10*i
    pulse = [(1,.044),(start-1,.044),(start,.93),(start+8,.261)]
    for stage,cues in enumerate(CUES[1:],1):
        a,b = (f+stage*PERIOD for f in cues[letter])
        pulse.extend([(a,.261),(a+4,.516),(b-2,.355),(b,.69),(b+9,.261)])
    glow(mat,pulse)
    led = coat("Rim "+letter,"FFCB77",.23,.83,grain=105)
    led_pulse = [(1,0),(start-1,0),(start,2.8),(start+6,0)]
    led_color = led.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
    for m,s in enumerate(states):
        track = next(j for j,path in enumerate(s["paths"]) if letter in path.upper())
        station = s["paths"][track].upper().index(letter)
        event = PERIOD*m + 104 + beat(m,track)*station
        led_color.default_value = rgb("FF4837" if track else ("40FFD0" if m==3 else "FFCC53"))
        led_color.keyframe_insert("default_value",frame=event-5)
        led_color.keyframe_insert("default_value",frame=event+7)
        led_pulse.extend([(event-4,0),(event,5.1),(event+6,0)])
    glow(led, led_pulse)
    for m,w,d,z,r,b in [(iron,1.051,.219,0,.184,.073),(nickel,1.058,.063,0,.19,.027),
                        (matte,1.012,.298,0,.142,.042),(ink,.96,.334,0,.129,.038)]:
        plate("Chassis",m,(0,0,z),(w,w,d),r,b,(0,0,0),tile)
    # Split the trim so the centreline of the body remains visible.
    for s in (-1,1):
        plate("Flange",led,(0,0,s*.129),(1.052,1.052,.064),.162,.022,(0,0,0),tile)
        plate("Tile "+letter,mat,(0,0,s*.159),(.973,.973,.061),.126,.026,(0,0,0),tile)
        face = obj("Recto" if s>0 else "Verso",angles=(0,0 if s>0 else pi,0),parent=tile)
        mark = letter if s>0 else letter.lower()
        label(mark,(0,.083,.194),.47 if s>0 else .424,.521,paint,face)
        arrow("Forward" if s>0 else "Reverse",(0,-.299,.199),.524,.134,paint,s,face)
    for f in range(1,LAST+1):
        local = (f-1)%PERIOD+1
        if f > 1 and (f<=PERIOD or not 19<=local<=86):
            continue
        x,y,z,angle = pose(docks,letter,f)
        tile.location = x,y,z
        tile.rotation_euler.y = angle
        tile.keyframe_insert("location",frame=f)
        tile.keyframe_insert("rotation_euler",frame=f)


layer = group("05.9 · Moving signals")
runners = []
for track,m in enumerate((line,fault)):
    title = ("Through","Loop")[track]
    source = bpy.data.lights.new("Bounce "+title,"POINT")
    source.shadow_soft_size = .31
    source.use_shadow = False
    source.specular_factor = .11
    runner = obj("Signal "+title, source)
    runners.append(runner)
    wire(m,runner,(1,.86,.49) if not track else (1,.39,.29))
    for f in range(1,LAST+1):
        stage = (f-1)//PERIOD
        local = f-stage*PERIOD
        x,y,gain = train(stage,track,states[stage]["paths"],local)
        runner.location = (x,y,1.163) if gain else (0,0,-24)
        runner.keyframe_insert("location",frame=f)
        source.energy = gain*4.21
        source.color = (1,.137,.071) if track else ((.14,1,.74) if stage==3 else (1,.63,.18))
        source.keyframe_insert("energy",frame=f)
        source.keyframe_insert("color",frame=f)

layer = group("06 · The signal cabin")
deck("Blue desk",blue,(0,0,-.32),(68,39,.64),.9,.29)
deck("Desk pad",dark,(0,0,-.086),(13.04,7.002,.26),.866,.112)
deck("Mat",ink,(0,0,.04),(12.88,6.845,.079),.799,.034)
warm = coat("Station lights","FF973D",emission=3.7)
cool = coat("Platform","31B8D4",emission=1.4)
for i in range(-10,11):
    x = 1.624*i
    z = rng.uniform(.4,2.5)
    r = rng.uniform(.07,.145)
    sphere("Lamp",warm if i%3 else cool,(x,11.35,z),(r,r,r),22,12)
plate("Copper rail",bronze,(0,9.83,.649),(48,.154,.24),.073,.052)
plate("Line",cool,(0,9.803,.379),(48,.052,.232),.025,.021)
for j in range(3):
    r = .084 if j<2 else .134
    pipe("Conduit",[(-5.82,1.144+.33*j,.374),(-7.69,1.144+.33*j,.374),
                    (-11.11,4.596+.33*j,.374)],iron if j<2 else bronze,r)
    disk("Service cover",matte,(-6.545,1.144+.33*j,.374),r+.053,.216,.036,side,teeth=28)
for j in range(3):
    deck("Bundled notes",ink,(-6.541+.074*j,8.809-.08*j,.113+.033*j),
         (2.2,3.03,.032),.039,.01)
pen = obj("Pen",pos=(-6.4,-5.43,.201),angles=(0,0,-.298))
for x,r,d,m in [(0,.186,3.268,sea),(-1.53,.194,.103,brass),(-1.721,.2,.297,dark),
                (-1.872,.135,.1,brass),(1.164,.211,.099,brass),(1.475,.189,.5,dark),
                (1.787,.115,.361,brass)]:
    disk("Barrel",m,(x,0,0),r,d,.024,side,pen)
plate("Clip",brass,(-1.1,0,.205),(.981,.068,.059),.032,.022,(0,0,.043),pen)

layer = group("07 · Dolly and softboxes")


def aim(ob,target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()


def softbox(title,pos,target,power,dims,tone,shadow=True):
    data = bpy.data.lights.new(title,"AREA")
    data.shape, data.energy, data.color = "RECTANGLE", power, tone
    data.size, data.size_y = dims
    data.use_shadow = shadow
    ob = obj(title,data,pos)
    aim(ob,target)
    return ob


softbox("Daylight",(-6,-4,11),(0,0,1),1470,(7,4.7),(1,.793,.575))
softbox("Blue hour",(7,4,7),(0,0,1),1660,(1.64,7.4),(.199,.642,1))
softbox("Honey rim",(-4.86,5.83,4.86),(0,0,1),754,(4,.928),(1,.476,.18))
softbox("Cool return",(6.27,-8.53,5.22),(0,0,1),615,(3.35,7.97),(.68,.9,1),False)
softbox("Bounce",(-.99,-8,4.34),(0,0,1),191,(8,2.37),(1,.88,.68),False)
for s in (-1,1):
    ob = softbox("Red spill",(0,cy+s*.68,1.38),(0,cy+s*1.024,.92),0,
                 (6.6,.134),(1,.031,.009),False)
    for f,power in ring_pulses:
        ob.data.energy = 2.31*power
        ob.data.keyframe_insert("energy",frame=f)

cam = obj("Camera",bpy.data.cameras.new("Tabletop · 67 mm"))
scene.camera = cam
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
cam.data.clip_start,cam.data.clip_end = .1,107
cam.data.lens = 67


def interpolate(f, controls):
    for (a,low),(b,high) in zip(controls,controls[1:]):
        if f<=b:
            t = ease(f,a,b)
            return [x+(y-x)*t for x,y in zip(low,high)]
    return controls[-1][1]


# Elevation and azimuth move continuously through the four tableaux.
moves = [(-30,(-15,38,36.71)),(154,(-6,68,33.65)),(271,(4,74,33.92)),
         (398,(8,61,34.06)),(508,(-4,73,33.79)),(569,(-8,70,33.92)),
         (652,(-2,66,33.67)),(810,(3,79,31.92))]
for f in range(1,LAST+1):
    az,el,dist = interpolate(f,moves)
    az,el = radians(az),radians(el)
    axis = Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
    target = Vector((0,0,1.168))
    cam.location = axis*dist+target
    aim(cam,target)
    cam.data.shift_x = -.133
    cam.data.shift_y = -.031
    focus = Vector((0,MAIN,REST+.186)).lerp(target,ease(f,42,170))
    cam.data.dof.focus_distance = (cam.location-focus).dot(axis)
    cam.data.dof.aperture_fstop = .064+.179*ease(f,5,162)
    for prop in ("location","rotation_euler"):
        cam.keyframe_insert(prop,frame=f)
    for prop in ("shift_y","dof.focus_distance","dof.aperture_fstop"):
        cam.data.keyframe_insert(prop,frame=f)

for event, title in [(1,"Original"),(204,"OK on"),(296,"FGH"),(396,"OK off"),
                     (402,"WI + MI on"),(488,"CDEFg"),(588,"OK on"),(680,"BAHFgCeD")]:
    scene.timeline_markers.new(title,frame=event)
for track in (cam,cam.data,*tiles,*runners):
    for channel in track.animation_data.action.layers:
        for strip in channel.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "LINEAR"

if args.preview:
    render.resolution_x, render.resolution_y = args.width, round(args.width*9/16)
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        render.filepath = str(out / f"key_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.frame_set(512)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
                if space.type == "VIEW_3D":
                    space.region_3d.view_perspective = "CAMERA"
                    space.overlay.show_overlays = False
    assert not bpy.data.libraries
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "shot.blend"), compress=True, relative_remap=False)
