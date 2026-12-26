"""Studio tabletop. Run in a clean Blender process as explained in README.md."""
import argparse
import csv
import random
import sys
from math import pi, sin, cos, radians, ceil, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("art", type=Path)
parser.add_argument("--width", type=int, default=1280)
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--metal", action="store_true")
parser.add_argument("--name", default="proof")
parser.add_argument("--save", action="store_true")
parser.add_argument("--meal", type=Path, help="Original self-contained food miniatures")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
data = Path(__file__).resolve().parents[2] / "data"
art = args.art.resolve()
out = art / "dispatch"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = "One Way Feast • The desk atlas"
s.render.engine = "CYCLES"
s.cycles.samples = args.samples
s.cycles.use_denoising = True
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = .009
s.cycles.max_bounces = 5
s.cycles.diffuse_bounces = 2
s.cycles.glossy_bounces = 3
s.cycles.sample_clamp_indirect = 4
s.render.resolution_x = args.width
s.render.resolution_y = args.width * 9 // 16
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.color_depth = "8"
s.render.film_transparent = False
s.render.fps = 24
s.render.use_stamp_filename = False
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = bpy.data.worlds.new("Neutral scrim")
s.world.color = (.33, .35, .39)
bpy.context.preferences.filepaths.save_version = 0
rng = random.Random(1959)


def collection(name):
    layer = bpy.data.collections.new(name)
    s.collection.children.link(layer)
    return layer


def obj(name, payload=None, parent=None, xyz=(0, 0, 0)):
    o = bpy.data.objects.new(name, payload)
    layer.objects.link(o)
    o.parent = parent
    o.location = xyz
    if payload is None:
        o.empty_display_type = "PLAIN_AXES"
        o.empty_display_size = .3
    return o


def mesh(name, verts, faces, finish, parent=None, xyz=(0, 0, 0), smooth=False):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    o = obj(name, d, parent, xyz)
    d.materials.append(finish)
    if smooth:
        d.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=np.bool_))
    return o


def bevel(o, width, segments=3):
    b = o.modifiers.new("Machined edge", "BEVEL")
    b.width, b.segments, b.harden_normals = width, segments, True
    o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def ink(code):
    return tuple(((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(code)) + (1,)


def finish(name, color, rough=.43, metal=0, clear=0, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = ink(color)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF").inputs
    bsdf["Base Color"].default_value = ink(color)
    bsdf["Metallic"].default_value = metal
    bsdf["Roughness"].default_value = rough
    bsdf["Coat Weight"].default_value = clear
    if glow:
        bsdf["Emission Color"].default_value = ink(color)
        bsdf["Emission Strength"].default_value = glow
    return m


def tube(name, coords, radius, mat, parent=None, cyclic=False, depth=2):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth, curve.bevel_resolution = radius, depth
    curve.use_fill_caps = True
    if isinstance(coords[0][0], (float, int)):
        coords = [coords]
    for chain in coords:
        line = curve.splines.new("POLY")
        line.points.add(len(chain)-1)
        line.points.foreach_set("co", np.array([(*v, 1.) for v in chain], np.float32).ravel())
        line.use_cyclic_u = cyclic
    curve.materials.append(mat)
    return obj(name, curve, parent)


def turned(name, xyz, contour, mat, parent=None, n=96):
    verts = [(r*cos(tau*i/n), r*sin(tau*i/n), z) for r, z in contour for i in range(n)]
    faces = [(i, j, j+n, i+n) for i in range(len(verts)-n)
             for j in (i+1 if (i+1) % n else i+1-n,)]
    faces.extend([tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))])
    return mesh(name, verts, faces, mat, parent, xyz, True)


def dot(name, xyz, r, mat, parent=None):
    return turned(name, xyz, [(r*cos(j*pi/24), r*sin(j*pi/24)) for j in range(-12, 13)],
                  mat, parent, 48)


def barrel(name, xyz, r, lo, hi, mat, parent=None, b=.009):
    return turned(name, xyz, [(r-b, lo), (r-.2*b, lo+.2*b), (r, lo+b), (r, hi-b),
                              (r-.2*b, hi-.2*b), (r-b, hi)], mat, parent)


def direction(lat, lon):
    a, b = radians(lat), radians(lon)
    return Vector((cos(a)*sin(b), -cos(a)*cos(b), sin(a)))


brass = finish("Satin brass", "f8b944", .235, .87, .25)
edge = finish("Polished brass", "fcd780", .16, .93, .3)
red = finish("Signal red enamel", "df001e", .29, .12, .29)
ivory = finish("Porcelain", "fff7df", .31, 0, .21)
gold = finish("Marigold enamel", "ffb700", .25, .18, .38)
black = finish("Black oxide", "23252a", .32, .32, .19)
paper = finish("Oat paper", "fff5df", .72)
cove = finish("Vanilla seamless", "fff5e1", .78)

layer = collection("01  /  Seamless sweep and light")
verts = [(x, y, z) for y, z in ([(-30, 0), (4, 0)] +
         [(4+5*sin(i*pi/60), 5-5*cos(i*pi/60)) for i in range(1, 31)]+[(9, 24)])
         for x in (-30, 30)]
mesh("Infinity wall", verts, [(i, i+1, i+3, i+2) for i in range(0, len(verts)-2, 2)], cove,
     smooth=True)


def light(name, xyz, aim, power, sizex, sizey, rgb):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE"
    d.size, d.size_y, d.energy, d.color = sizex, sizey, power, rgb
    l = obj(name, d, xyz=xyz)
    l.rotation_euler = (Vector(aim)-l.location).to_track_quat("-Z", "Y").to_euler()


light("Key • silk", (-4.1, -5.2, 9.5), (2, 0, 2), 1220, 5.1, 5.1, (1, .87, .73))
light("Raking light • strip", (7, 3.5, 8.7), (1, 0, 3), 1650, 3.1, 4.3, (1, .9, .73))
light("Fill • cool", (8.7, -5.4, 5.4), (2, 0, 2), 565, 5.4, 6, (.78, .89, 1))
light("Backdrop • flood", (-5, 1.8, 7.5), (-4, 8, 2), 1000, 7, 5, (1, .96, .87))
target = Vector((0, 0, 2.77))
camera = obj("Studio flat • wide", bpy.data.cameras.new("Atlas camera"),
             xyz=target+Vector((0, -27, 5.3)))
camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type, camera.data.ortho_scale = "ORTHO", 13.35
s.camera = camera

layer = collection("02  /  Meridian, graduations and spindle")
R = 2.58
center = 2.53, 1.39, 3.13
stand = obj("Meridian • axle", xyz=center)
stand.rotation_euler = Euler((radians(6), radians(18), radians(4)), "XYZ")
globe = obj("World • degrees east", parent=stand)
globe.rotation_euler.z = radians(-127)
barrel("Foot • enamel", (center[0], center[1], 0), 1.11, .018, .128, black, b=.03)
barrel("Foot • gilt", (center[0], center[1], 0), 1.101, .067, .09, brass)
turned("Base", (center[0], center[1], 0),
       [(1.08,.12), (1.04,.17), (.94,.2), (.39,.235), (.21,.31), (.14,.44), (.14,.54)], brass)
for sign in [-1, 1]:
    lo, hi = sorted([sign*(R-.035), sign*(R+.31)])
    barrel("Brass axle", (0, 0, 0), .082, lo, hi, edge, stand)
    dot("Red finial", (0, 0, sign*(R+.335)), .079, red, stand)
rho = R + .19
contour = [(rho-.07, -.053), (rho+.07, -.053), (rho+.07, .053), (rho-.07, .053)]
verts = [(-r*cos(i*pi/240), y, r*sin(i*pi/240)) for i in range(-120, 121) for r, y in contour]
faces = [(i+j, i+(j+1)%4, i+(j+1)%4+4, i+j+4) for i in range(0, len(verts)-4, 4) for j in range(4)]
faces += [(3, 2, 1, 0), tuple(range(len(verts)-4,len(verts)))]
bevel(mesh("Brass meridian", verts, faces, brass, stand), .014)
ticks = [[(-r*cos(radians(i)), -.055, r*sin(radians(i))) for r in (rho-.056, rho+width)]
         for i in range(-89, 90) for width in [.046 if i%10 == 0 else .013 if i%5 == 0 else -.026]]
tube("One degree graduations", ticks, .0044, black, stand, depth=0)

layer = collection("03  /  Natural Earth • etched relief")
lacquer = finish("Graphite relief", "383944", .56, .049, .012)
tree = lacquer.node_tree
bsdf = tree.nodes.get("Principled BSDF")
bsdf.inputs["Specular IOR Level"].default_value = .16
bump = tree.nodes.new("ShaderNodeBump")
bump.location = (-315, -215)
bump.inputs["Strength"].default_value = .52
bump.inputs["Distance"].default_value = .025
tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def texture(name, socket, y, raw=False):
    tex = tree.nodes.new("ShaderNodeTexImage")
    texture_bytes = (out / name).read_bytes()
    tex.image = bpy.data.images.new(name, width=1, height=1)
    tex.image.source = "FILE"
    tex.image.filepath = "//" + name
    tex.image.pack(data=texture_bytes, data_len=len(texture_bytes))
    if raw:
        tex.image.colorspace_settings.name = "Non-Color"
    tex.location = (-720, y)
    tree.links.new(tex.outputs["Color"], socket)


texture("lacquer.png", bsdf.inputs["Base Color"], 185)
texture("emboss.png", bump.inputs["Height"], -170, True)
# Inclusive vertices at the antimeridian have different texture coordinates.
nx, ny = 512, 256
vertices = [direction(180*j/ny-90, 360*i/nx-180)*R for j in range(ny+1) for i in range(nx+1)]
quads = [(k, k+1, k+nx+2, k+nx+1) for j in range(ny) for i in range(nx) for k in (j*(nx+1)+i,)]
body = mesh("Atlas • 1:10m", vertices, quads, lacquer, globe, smooth=True)
uv = body.data.uv_layers.new()
index = np.array(quads).ravel()
uv.data.foreach_set("uv", np.column_stack([(index%(nx+1))/nx, (index//(nx+1))/ny]).astype("f").ravel())

layer = collection("04  /  Inlaid itinerary • December 2026")
def rows(name):
    with (data / name).open(encoding="utf-8-sig", newline="") as table:
        return list(csv.DictReader(table))


rows_by_id = {row["id"]: row for name in ("stores.csv", "updates/extra.csv", "records/extra.csv")
              for row in rows(name)}
path = [rows_by_id[r["id"]] for r in rows("records/both.csv")]
assert len(path) == len(rows_by_id) == len({p["id"] for p in path}) == 66203
points = [direction(float(p["lat"]), float(p["lon"])) for p in path]
coats = {"mcd": finish("Gilt path", "ffbd00", .34, .26, .2, .68),
         "kfc": finish("Vermilion path", "ff0015", .39, .16, .11, .53)}
# Split only where the arrival colour changes. Both sections retain their
# common vertex. One coincident pair has no length and casts no extra stroke.
batches = {k: [] for k in coats}
last = None
for a, b, to in zip(points, points[1:], path[1:]):
    brand = to["brand"]
    if (a-b).length < 1e-9:
        continue
    if last != brand:
        batches[brand].append([a*(R+.011)])
        last = brand
    arc = a.angle(b, 0.0)
    count = max(1, ceil(arc*96))
    for n in range(1, count+1):
        t = n/count
        h = R+.011+min(.248, arc*.34)*sin(pi*t)
        v = b if n == count else a.slerp(b, t).normalized()
        batches[brand][-1].append(v*h)
for k, lines in batches.items():
    track = tube("Arrive • " + k, lines, .0091, coats[k], globe, depth=0)
    track["edition"] = "data/records/both.csv"
    track["arrivals"] = sum(r["brand"] == k for r in path[1:])

# Brass-headed pins at actual stores, chosen nearest to each city centre.
for title, lat, lon, brand in [
    ("Tokyo", 35.68, 139.7, "mcd"), ("Shanghai", 31.2, 121.47, "kfc"),
    ("Singapore", 1.29, 103.83, "mcd"), ("Hong Kong", 22.30, 114.18, "mcd"),
    ("Bangkok", 13.75, 100.5, "kfc"), ("Manila", 14.6, 120.98, "kfc"),
    ("Sydney", -33.87, 151.21, "mcd"), ("Delhi", 28.63, 77.23, "mcd"),
    ("Busan", 35.15, 129.08, "kfc"), ("Hawaii", 21.91, -159.58, "mcd"),
]:
    axis = direction(lat, lon)
    i = max((i for i,r in enumerate(path) if r["brand"] == brand), key=lambda j: axis.dot(points[j]))
    head = obj(title, parent=globe, xyz=points[i]*R)
    head["id"], head["stop"] = path[i]["id"], i+1
    head.rotation_euler = points[i].to_track_quat("Z","Y").to_euler()
    barrel("Socket", (0,0,0), .041, .001, .033, edge, head)
    barrel("Needle", (0,0,0), .015, .03, .145, edge, head, .002)
    dot("Glass head", (0,0,.157), .066, red if brand == "kfc" else gold, head)

layer = collection("05  /  Lacquered serving tray")
tray = obj("Tray", xyz=(2.46, -2.04, 0))
tray.rotation_euler.z = radians(3.5)


def rounded(w, d, r, z):
    return [(cx+r*cos(a), cy+r*sin(a), z)
            for j,(cx,cy) in enumerate(((w-r,d-r),(-w+r,d-r),(-w+r,-d+r),(w-r,-d+r)))
            for i in range(13) for a in ((j+i/12)*pi/2,)]


def plate(name, w, d, r, height, mat):
    layers = [rounded(w+off,d+off,r+off,z) for off,z in height]
    n = len(layers[0])
    faces = [(k+i, k+(i+1)%n, k+(i+1)%n+n, k+i+n)
             for k in range(0,n*(len(layers)-1),n) for i in range(n)]
    faces.extend((tuple(reversed(range(n))), tuple(range((len(layers)-1)*n,len(layers)*n))))
    return mesh(name, sum(layers, []), faces, mat, tray)


bowl = plate("Enamel lip", 3.29, 1.39, .39,
             [(0,.005),(.05,.014),(.078,.039),(.183,.155),(.196,.184),(.186,.217),
              (.148,.226),(.116,.202),(.09,.16),(.035,.106),(0,.098)], red)
bevel(bowl,.008)
tube("Light line", rounded(3.44,1.54,.54,.225), .012, edge, tray, True)
plate("Tray liner", 3.24, 1.34, .34, [(0,.10),(0,.104)], paper)
tube("Border", rounded(3.19,1.29,.31,.107), .007, red, tray, True, 1)
with bpy.data.libraries.load(str(args.meal or art / "food/miniatures.blend"), link=False) as (src,dst):
    dst.collections = [c for c in src.collections if c.startswith(("01 ", "02 "))]
for group in dst.collections:
    s.collection.children.link(group)
    root, = [o for o in group.objects if o.parent is None]
    root.animation_data_clear()
    if "Vermilion letterpress" in bpy.data.materials:
        red_foil = bpy.data.materials["Vermilion letterpress"]
        red_foil.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = ink("db001c")
    is_burger = group.name.startswith("01 ")
    root.parent = tray
    root.location = (-1.92,-.025,.087) if is_burger else (1.94,.04,.07)
    root.rotation_euler.z = radians(4 if is_burger else -9)
    root.scale = (.91,)*3 if is_burger else (.89,)*3

# A few loosely piled golden fries and a porcelain ramekin.
potato = finish("Double cooked potatoes", "ffb725", .44, 0, .08)
skin = potato.node_tree
noise = skin.nodes.new("ShaderNodeTexNoise")
noise.location = (-845,120)
noise.inputs["Scale"].default_value = 5
shade = skin.nodes.new("ShaderNodeValToRGB")
shade.location = (-470, 180)
for point, c, f in zip(shade.color_ramp.elements, ["de7816","ffdb53"], [.24,.73]):
    point.color, point.position = ink(c), f
skin.links.new(noise.outputs["Fac"],shade.inputs["Fac"])
skin.links.new(shade.outputs[0], skin.nodes.get("Principled BSDF").inputs["Base Color"])
sauce = finish("Tomato relish", "b70b01", .24, 0, .31)
ramekin = (.23,-.63,.106)
turned("Porcelain cup", ramekin,
       [(.27,0),(.3,.02),(.36,.247),(.354,.272),(.321,.272),(.3,.18),(.25,.051)], ivory, tray)
barrel("Ketchup", ramekin,.314,.19,.238,sauce,tray)
# Settle each fry against the liner and the previous slats by intersecting
# their projected footprints. The bevel softens the tiny overlaps at corners.
from mathutils.geometry import intersect_line_line_2d

pile = []
for x, y, angle, length in [
    (-.07,.26,3,1.38),(-.08,.47,-3,1.38),(.015,.71,2,1.42),
    (-.35,.42,62,1.32),(.23,.38,39,1.59),(.035,.22,8,1.57),
    (-.24,.09,-34,1.26),(-.57,-.64,-81,1.09),(.87,-.48,77,.91),
    (-.02,.38,19,1.25),(.095,.71,-29,1.37),(.04,.37,-40,1.27)
]:
    h = rng.uniform(.052,.073)
    center_xy = Vector((x,y))
    ax = Vector((cos(radians(angle)),sin(radians(angle))))
    normal = Vector((-ax.y, ax.x))
    corners = [center_xy + ax*a + normal*b for a,b in
               [(-length/2,-h),(length/2,-h),(length/2,h),(-length/2,h)]]
    contacts = [(length/2,.104),(-length/2,.104)]
    for shape, center2, axis, slope, height in pile:
        for i in range(4):
            for j in range(4):
                p = intersect_line_line_2d(corners[i-1],corners[i],shape[j-1],shape[j])
                if p is not None:
                    contacts.append(((p-center_xy).dot(ax),height+slope*(p-center2).dot(axis)))
    def lowest(slope):
        return max(z - u*slope for u,z in contacts)
    slope=min((k*.005 for k in range(-80,81)),key=lambda k:lowest(k)+abs(k)*.01)
    z = lowest(slope)+h
    pile.append((corners,center_xy,ax,slope,z+h))
    v = []
    f = []
    for section in range(13):
        u = length*(section/12-.5)
        r = h*rng.uniform(.94,1.04)
        bow = .022*sin(pi*section/12)
        for j,(b,c) in enumerate([(-1,-1),(1,-1),(1,1),(-1,1)]):
            v.append((u,b*r+bow,c*r+u*slope))
            if section:
                k=(section-1)*4
                f.append((k+j,k+(j+1)%4,k+4+(j+1)%4,k+4+j))
    f.extend([(3,2,1,0),(48,49,50,51)])
    fry = mesh("Shoestring", v, f, potato, tray, (x,y,z))
    fry.rotation_euler.z = radians(angle)
    bevel(fry,.018)

# A folded delivery slip in flight. Its creases, stripes and paper thickness
# are real geometry, held apart from the itinerary on the globe.
layer = collection("06  /  Paper dart")
dart = obj("Flight", xyz=(5.51,.10,5.50))
dart.scale=(.9,.9,.9)
dart.rotation_euler=Euler((radians(31),radians(-24),radians(-6)))
tint=finish("Oxide paper","df001f",.55)
faces = [[(.9,0,.02),(-.47,-.058,.037),(-.82,-.67,.115)],
         [(.9,0,.02),(-.82,.67,.115),(-.47,.058,.037)],
         [(.9,0,.02),(-.47,-.058,.037),(-.48,0,-.20)],
         [(.9,0,.02),(-.48,0,-.20),(-.47,.058,.037)]]
for j, face in enumerate(faces):
    wing = mesh("Letter fold",face,[(0,1,2)],tint if j in (0,3) else paper if j==2 else gold,dart)
    wing.modifiers.new("Paper", "SOLIDIFY").thickness = .009
    if j == 0:
        tip = Vector(face[0])
        a,b = [Vector(p) for p in face[1:]]
        for t in [.79,.865,.94]:
            v = [tip.lerp(point,u)+Vector((0,0,.012)) for point,u in
                 [(a,t),(b,t),(b,t+.039),(a,t+.039)]]
            mesh("White stripe",v,[(0,1,2,3)],paper,dart)

# Short, dotted exhaust line behind the fold is separate from the globe.
for j in range(21):
    t = j / 20
    a = 1-t
    v0 = Vector((5.34,1.5,3.79))
    v1 = Vector((6.64,.95,4.94))
    v2 = Vector((4.73,.61,3.91))
    v3 = Vector((5.13,.12,5.10))
    q = a**3*v0 + 3*t*a*a*v1 + 3*a*t*t*v2 + t**3*v3
    dot("Flight dot",q,.015+.008*t,tint)

for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                space.params.directory = b"//"
            if space.type == "VIEW_3D":
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False

s.render.filepath = "//tabletop"
for lib in list(bpy.data.libraries):
    if not lib.users:
        bpy.data.libraries.remove(lib)
s.frame_set(1)
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "tabletop.blend"), compress=True)
if args.metal:
    settings = bpy.context.preferences.addons["cycles"].preferences
    settings.compute_device_type = "METAL"
    settings.refresh_devices()
    for device in settings.devices:
        device.use = device.type == "METAL"
    if any(d.type == "METAL" for d in settings.devices):
        s.cycles.device = "GPU"
s.render.filepath = str(out / (args.name + ".png"))
bpy.ops.render.render(write_still=True)
