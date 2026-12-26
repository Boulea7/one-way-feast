"""One Way Feast · the 23-gap mechanical register. Build in Blender 5.3."""
import argparse
import csv
from math import cos, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector


def load_gaps():
    """Keep visiting order within the two groups, with the exception last."""
    data = Path(__file__).resolve().parents[2] / "data"

    def read(relative):
        with (data / relative).open(encoding="utf-8", newline="") as fd:
            yield from csv.DictReader(fd)

    brand = {r["id"]: r["brand"] for r in read("stores.csv")}
    extra = {r["id"] for r in read("updates/extra.csv")
             if r["country"] == "BR" and r["brand"] == "kfc"}
    route = [r["id"] for r in read("updates/both.csv")]
    result = []
    for row in read("updates/detours.csv"):
        if (row["mode"], row["country"]) != ("both", "BR"):
            continue
        index = int(row["first_seq"])
        assert index == int(row["last_seq"])
        before, new, after = route[index-2:index+1]
        assert (before, new, after) == (row["previous_id"], row["added_ids"], row["next_id"])
        assert brand[before] == "mcd" and brand[after] in {"mcd", "kfc"}
        result.append((brand[after] == "kfc", index, before, new, after))
    assert len(result) == len(extra) == 23 and {g[3] for g in result} == extra
    assert sum(g[0] for g in result) == 1
    return sorted(result)


gaps = load_gaps()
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
scene.name = "Brasil · 23 intervalos"
scene["extra_stops"] = len(gaps)
scene.frame_start, scene.frame_end = 1, 192
render = scene.render
render.engine = "BLENDER_EEVEE"
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage = 100
render.threads_mode, render.threads = "FIXED", 1
render.fps, render.fps_base = 24, 1
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.compression = 8
render.filepath = "//frames/shot_"
render.use_motion_blur = True
render.motion_blur_shutter = .34
scene.eevee.taa_render_samples = 12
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
scene.world.color = (.038, .073, .13)
rng = random.Random(1923)
front, side = (pi / 2, 0, 0), (0, pi / 2, 0)


def ease(x, a, b):
    u = min(1, max(0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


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
matte = coat("Patinated rim", "BE884B", .35, .78, grain=190)
cream = coat("Enamel · print", "FFE4A2", .37, .2, emission=.23)
ceramic = coat("Persimmon · marbles", "F83309", .243, .063, .398, 127, .115)
gunmetal = coat("Counter · graphite", "131D24", .44, .16, grain=140)
gold_light = "FFC000"
red_light = "FF0601"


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


# The lid has a deep perimeter bevel and a separate brass lip, with two
# knurled crowns on a transverse spindle.
layer = group("01 · Enamel and brass")
for name, mat, z, w, h, d, radius, bevel in [
    ("Foot", dark, .105, 6.15, 4.52, .209, .50, .098),
    ("Drawer", sea, .33, 6.41, 4.79, .46, .47, .18),
    ("Seam", dark, .378, 6.43, 4.81, .091, .48, .029),
    ("Piping", brass, .364, 6.448, 4.828, .037, .49, .015),
    ("Top shell", sea, .566, 6.446, 4.826, .351, .49, .16),
    ("Trim", brass, .722, 6.197, 4.577, .067, .383, .028),
    ("Seal", dark, .744, 6.105, 4.485, .061, .347, .028),
    ("Inset", jade, .769, 6.067, 4.447, .042, .334, .018),
    ("Velvet", felt, .787, 6.011, 4.391, .025, .313, .009),
]:
    deck(name, mat, (0,0,z), (w,h,d), radius, bevel)

for s in (-1, 1):
    for sy in (-1, 1):
        screw(s*2.804, sy*1.978, .801)
    for x, r, d, mat, teeth in [(3.25,.12,.24,bronze,0), (3.34,.274,.151,brass,52),
                                 (3.43,.203,.052,dark,0), (3.46,.127,.043,brass,0)]:
        disk("Winding crown", mat, (s*x,.735,.438), r,d,.013,side,teeth=teeth)
    for j in range(3):
        plate("Fluting", bronze, (3.206*s, -.64, .53+.051*j),
              (.027,1.5-.12*j,.031), .013,.009,side)
    for j in range(3):
        plate("Handle", brass if j == 1 else dark, (s*1.865,-2.405,.53+.05*j),
              (1.227-.09*j,.024,.045), .012,.009)
    for k in range(3):
        deck("Wing", matte, (s*(2.259-.036*k),-1.636-.071*k,.808),
             (.668 - .126*k,.027,.014),.013,.006)
    star(s*2.26, -1.471, .81, .106, brass)

plate("Front plate", brass, (0,-2.423,.506), (1.903,.22,.054), .091,.024)
plate("Nameplate", dark, (0,-2.457,.506), (1.847,.174,.024), .081,.011)
label("ONE WAY FEAST", (0,-2.472,.506), 1.422,.103,cream,None,front)
for s in (-1,1):
    disk("Pin", brass,(s*.833,-2.473,.506),.023,.013,.004,front)

# A raised eyebrow masks adjacent numerals on both drums.
layer = group("02 · Counter")
counter_y = 1.774
deck("Headstock", dark, (0,counter_y,.831), (5.172,.641,.095), .21,.041)
deck("Brass moulding", brass, (0,counter_y,.881), (5.069,.571,.067), .19,.031)
plaque = coat("Engraved label · satin enamel", "086265", .45, .09, grain=80)
plaque.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .21
deck("Enamel band", plaque, (0,counter_y,.917), (4.991,.49,.053), .156,.024)
label("B R A S I L", (-1.417,counter_y,.946), 1.164,.166,cream)
label("ROTA COMBINADA", (1.473,counter_y,.946), 1.369,.117,cream)
for s in (-1, 1):
    star(s*2.298,counter_y,.946,.086,brass)
deck("Counter well", dark,(0,counter_y,.935),(1.172,.901,.272),.163,.086)
deck("Bezel",brass,(0,counter_y,1.046),(1.093,.832,.127),.131,.051)
deck("Aperture",ink,(0,counter_y,1.104),(.993,.751,.078),.095,.029)

for s in (-1,1):
    deck("Hood", bronze, (0,counter_y+s*.216,1.138), (.915,.162,.113),.048,.019)
    deck("Window trim", brass, (0,counter_y+s*.238,1.174), (.911,.097,.046),.036,.019)
    disk("Side bearing", brass,(s*.422,counter_y,.81),.407,.101,.026,side,teeth=52)
    disk("Seal", dark,(s*.369,counter_y,.81),.398,.044,.011,side)
disk("Separator",matte,(0,counter_y,.81),.397,.043,.01,side)


def impact(i):
    return 8 + 4*i


for j, divisor in enumerate((10, 1)):
    drum = obj(("Tens", "Units")[j], pos=((j-.5)*.37,counter_y,.81))
    disk("Number wheel",gunmetal,(0,0,0),.399,.331,.014,side,drum)
    for i in range(10):
        a = -i*tau/10
        pos = (0,-sin(a)*.402,cos(a)*.402)
        if i == 1:
            # A foot and angled flag keep the narrow figure legible in motion.
            outline = [(-.052,-.086),(.058,-.086),(.058,-.059),(.024,-.059),
                       (.024,.086),(-.006,.086),(-.057,.053),(-.044,.026),
                       (-.012,.047),(-.012,-.059),(-.052,-.059)]
            mesh("Figure 1",[(x,y,0) for x,y in outline],[tuple(range(len(outline)))],
                 cream,pos,(a,0,0),drum)
        else:
            label(str(i),pos,.153,.172,cream,drum,(a,0,0))
    for count in range(1,24):
        if count % divisor:
            continue
        tick = count//divisor
        for df, step in [(-2,tick-1),(0,tick+.046),(1,tick)]:
            drum.rotation_euler.x = tau/10*step
            drum.keyframe_insert("rotation_euler", frame=impact(count-1)+df)

layer = group("03 · Rails")
beads = group("04 · 23 insertions")
pilots = group("05 · 46 neighbours")
rails = layer
z_bead = 1.039
for i, (exception, index, before, new, after) in enumerate(gaps):
    layer = rails
    n = i+1
    x = (i%5 - (1 if i >= 20 else 2))*1.128
    y = 1.025-(i//5)*.674
    name = f"{n:02}"
    track = deck("Rail "+name, bronze, (x,y,.819), (1.037,.462,.066),.227,.028)
    track["previous"], track["inserted"], track["next"] = before, new, after
    track["seq"] = index
    lip = matte
    if exception:
        lip = coat("Exception · glint","BE884B", .35, .78, grain=190)
        glow(lip, [(144,0),(146,2.9),(154,.31),(160,1.35),(171,.38)])
    deck("Lip", lip, (x,y,.847), (1.015,.440,.035),.218,.015)
    deck("Gasket", slot, (x,y,.866), (.978,.398,.042),.198,.017)
    deck("Connecting wire", bronze, (x,y,.886), (.697,.042,.016),.02,.006)
    disk("Socket", bronze,(x,y,.869), .222,.053,.018)
    disk("Collar", brass,(x,y,.895), .207,.029,.012)
    disk("Cradle", ink,(x,y,.906), .184,.027,.011)
    disk("Pad", gunmetal,(x,y,.919), .121,.007,.003)
    layer = beads
    marble = sphere("Marble "+name, ceramic, (x,y,z_bead), (.183,)*3)
    marble["id"] = new
    hit = impact(i)
    # Ballistic descent, then two arcs with a restitution of about 0.29.
    for df in range(-24, 11):
        if df < 0:
            h = .021*df*df
        elif df < 7:
            h = .021*df*(7-df)
        else:
            h = max(0, .021*(df-7)*(9-df))
        marble.location.z = z_bead+h
        marble.rotation_euler.y = df*.046+.643*n
        marble.keyframe_insert("location", frame=hit+df)
        marble.keyframe_insert("rotation_euler", frame=hit+df)
    layer = pilots
    on = 101+i*2
    for side_index, sign in enumerate((-1,1)):
        lx = x + sign*.347
        special = exception and sign == 1
        identifier = name + (" L", " R")[side_index]
        disk("Socket", dark,(lx,y,.885),.135,.041,.017)
        disk("Lamp bezel", matte,(lx,y,.909),.12,.033,.013)
        disk("Lamp gasket", ink,(lx,y,.927),.106,.023,.01)
        lamp = coat("Pilot "+identifier, "203532", .203, .14, .37)
        p = lamp.node_tree.nodes["Principled BSDF"]
        p.inputs["Emission Color"].default_value = rgb(red_light if special else gold_light)
        glow(lamp, [(on-1,0),(on,4.8 if special else 3.75),(on+4,2.25 if special else 1.81)])
        # A lit annulus under each glass dome reads as internal reflection.
        rim = coat("Refraction "+identifier, "291B15", .34, .52)
        rim.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = rgb(
            red_light if special else gold_light)
        glow(rim, [(on-1,0),(on,3.1 if special else 1.75),(on+4,1.6 if special else .52)])
        disk("Optical collar",rim,(lx,y,.938),.117,.017,.007)
        bulb = sphere("Pilot "+identifier, lamp, (lx,y,.936), (.099,.099,.072),32,14)
        bulb["id"] = (before, after)[side_index]
        bulb["brand"] = "kfc" if special else "mcd"

# Case accessories and defocused traces from lights in the adjoining diner.
layer = group("06 · Midnight counter")
deck("Countertop",blue,(0,0,-.15),(54,33,.3),1,.12)
deck("Desk pad",dark,(0,0,-.019),(7.612,5.84,.08),.723,.037)
deck("Edge",bronze,(0,0,.021),(7.495,5.733,.026),.666,.012)
deck("Suede",ink,(0,0,.036),(7.448,5.677,.027),.649,.012)
for s in (-1,1):
    for j in range(5):
        deck("Corner stitch",(dark,bronze)[j==3],(s*(3.509-.035*j),s*2.44,.052),
             (.022,.09,.009),.011,.004)
light = coat("Edison lamps", "FF953D", emission=2.6)
turquoise = coat("Aqua neon", "14B4C5", emission=1.18)
for i in range(-10,11):
    x = i*1.24
    h = 1.9+.497*sin(x*.76)
    sphere("Lantern", light if i%5 else turquoise, (x,7.4,h),(.113,)*3,24,12)
    if i%3:
        sphere("Lantern", light, (x-.72,9.4,h+.522),(.071,)*3,24,12)
plate("Chrome bar",bronze,(0,7.4,.485),(50,.13,.17),.061,.04)
plate("Gas tube",turquoise,(0,7.4,.318),(50,.047,.084),.023,.018)

# Dark pen and a folded check sit on opposite edges of the desk pad.
pen = obj("Fountain pen",pos=(-4.361,-3.29,.154),angles=(0,0,-.361))
for x,r,d,m in [(0,.134,2.341,sea),(-.945,.142,.048,brass),(-1.125,.147,.22,dark),
                (-1.235,.111,.081,brass),(.748,.14,.076,brass),(.971,.135,.338,dark),
                (1.232,.093,.2,brass)]:
    disk("Barrel",m,(x,0,0),r,d,.022,side,pen)
plate("Clip",brass,(-.727,0,.141),(.684,.064,.04),.031,.017,(0,0,.043),pen)
parchment = coat("Ledger paper","AA8150",.832,grain=130)
for i in range(3):
    plate("Check", parchment, (-7.06-.057*i,7.79+.037*i,.033+i*.02), (1.64,2.4,.019),
          .045,.007,(0,0,.432-.03*i))
for i in range(8):
    v = i*.147-.917
    plate("Carbon",dark,(-7.174-v*sin(.372),7.864+v*cos(.372),.087),
          (1.29 if i%3 else .96,.025 if i else .1,.009),.012,.004,(0,0,.372))

layer = group("07 · Dolly and softboxes")


def aim(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat("-Z", "Y").to_euler()


def softbox(title, pos, target, power, dims, tone, shadow=True):
    data = bpy.data.lights.new(title,"AREA")
    data.shape, data.energy, data.color = "RECTANGLE", power, tone
    data.size, data.size_y = dims
    data.use_shadow = shadow
    ob = obj(title,data,pos)
    aim(ob,target)
    return ob


softbox("Honey", (-3.2,-3.2,7.7), (0,0,1), 680,(4.2,2.9), (1,.79,.54))
softbox("Lagoon", (5.1,2.64,5.7), (0,0,1), 775,(1.43,5.2), (.19,.63,1))
softbox("Warm edge", (-2.19,4.26,3.45), (0,0,1), 610,(2.5,.608), (1,.442,.119))
softbox("Return", (3.9,-6.54,3.29), (0,0,.2), 330,(2.3,5.81), (.67,.89,1),False)
softbox("Front", (-.8,-6,2.3), (0,0,1), 72,(4,1), (1,.88,.72),False)

cam = obj("Crane", bpy.data.cameras.new("Table macro"))
scene.camera = cam
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
cam.data.clip_start, cam.data.clip_end = .1, 90
cam.data.lens = 64
for f in range(1,193):
    t = (f-1)/191
    rise = ease(f,-13,166)
    settle = ease(f,91,195)
    az = radians(-21 + 23*ease(f,-14,139)-3*settle)
    el = radians(33 + rise*38 + 8*settle)
    dist = 22.3 + .137*sin(pi*t) - 2.34*t
    axis = Vector((sin(az)*cos(el), -cos(az)*cos(el), sin(el)))
    target = Vector((0,0,.923))
    cam.location = axis*dist + target
    aim(cam,target)
    cam.data.shift_x = -.181
    cam.data.shift_y = -.026-.005*rise
    focus = Vector((0,1.08-2.17*ease(f,5,97),1.05)).lerp(target,ease(f,83,137))
    cam.data.dof.focus_distance = (cam.location-focus).dot(axis)
    cam.data.dof.aperture_fstop = .117+.18*rise
    for prop in ("location","rotation_euler"):
        cam.keyframe_insert(prop,frame=f)
    for prop in ("shift_y","dof.focus_distance","dof.aperture_fstop"):
        cam.data.keyframe_insert(prop,frame=f)

for event, title in [(8,"First impact"),(96,"23"),(101,"Both neighbours"),(145,"Different neighbour")]:
    scene.timeline_markers.new(title,frame=event)
for track in (cam,cam.data,*beads.objects):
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
    scene.frame_set(173)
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
