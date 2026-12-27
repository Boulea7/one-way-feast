"""Build the Wrocław paper theatre, its pop-up food court and a rolling road."""

import argparse
import csv
import json
import random
import sys
from math import asin, atan2, cos, exp, floor, hypot, pi, radians, sin, sqrt, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Use a new --factory-startup -b session")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
parser.add_argument("--preview", type=int, nargs="+", metavar="FRAME")
parser.add_argument("--scale", type=int, default=33)
parser.add_argument("--samples", type=int, default=6)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
work = args.directory.resolve()
work.mkdir(parents=True, exist_ok=True)
if not args.preview and (work / "shot.blend").exists():
    raise FileExistsError("Keep the existing stage. Choose a fresh build directory.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "One hole • Wrocław"
scene.frame_start, scene.frame_end = 1, 288
r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 3840, 2160, 100, 24
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.color_depth = "8"
r.image_settings.compression = 12
r.use_stamp_filename = False
r.filepath = "//frames/shot_"
r.use_motion_blur = True
r.motion_blur_shutter = .25
ee = scene.eevee
ee.taa_render_samples = 16
ee.shadow_ray_count = 3
ee.shadow_pool_size = "1024"
ee.motion_blur_steps = 1
ee.use_fast_gi = True
ee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
ee.fast_gi_distance = .46
ee.fast_gi_ray_count = 2
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .12
scene.world = bpy.data.worlds.new("Sky bounce")
scene.world.color = (.20, .28, .37)
rng = random.Random(170341503)
groups = {}
bindings = {}


def group(name, start=1, stop=288):
    global layer
    layer = bpy.data.collections.new(name)
    scene.collection.children.link(layer)
    groups[layer] = (start, stop)


def add(name, data=None, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, data)
    layer.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    if not data:
        ob.empty_display_size = .14
    return ob


def bind(label, ob, loc=(0, 0, 0)):
    bindings[label] = ob, Vector(loc), *groups[layer]


def key(ob, f, *attrs):
    for attr in attrs:
        ob.keyframe_insert(data_path=attr, frame=f)


def pose(f, *knots):
    """Piecewise Hermite, using velocities per frame."""
    for (t, a, u), (t1, b, v) in zip(knots, knots[1:]):
        if f <= t1:
            x = min(1., max(0., (f-t)/(t1-t)))
            return a+(b-a)*x*x*(3-2*x)+(t1-t)*x*(x-1)*((x-1)*u+x*v)
    return knots[-1][1]


def ease(f, start, stop):
    return pose(f, (start, 0, 0), (stop, 1, 0))


def unfold(f, t, d):
    return pose(f, (t, 0, 0), (t+d*.49, .52, 1.7/d), (t+d, 1.017, 0),
                (t+d+4, .994, 0), (t+d+8, 1., 0))


def rgb(s):
    def linear(c):
        return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
    return tuple(linear(v/255.) for v in bytes.fromhex(s))


def finish(name, hexcode, grain=0, rough=.56, metal=0, coat=0, emit=0):
    """Cotton stock takes light across the fibres. Each moving part keeps its own grain."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb(hexcode), 1)
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    p = b.inputs
    p["Base Color"].default_value = m.diffuse_color
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = metal
    p["Coat Weight"].default_value = coat
    if emit:
        p["Emission Color"].default_value = m.diffuse_color
        p["Emission Strength"].default_value = emit
    if grain:
        tc = t.nodes.new("ShaderNodeTexCoord")
        tc.location = (-1240, 10)
        stretch = t.nodes.new("ShaderNodeVectorMath")
        stretch.location = (-1010, 0)
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = (.53, 1, 1)
        n = t.nodes.new("ShaderNodeTexNoise")
        n.location = (-790, 0)
        n.inputs["Scale"].default_value = grain
        n.inputs["Detail"].default_value = 2
        n.inputs["Roughness"].default_value = .60
        tint = t.nodes.new("ShaderNodeValToRGB")
        tint.location = (-510, 130)
        for el, v, gain in zip(tint.color_ramp.elements, (.18, .83), (.77, 1.17)):
            el.position = v
            el.color = (*(gain*c for c in rgb(hexcode)), 1)
        bump = t.nodes.new("ShaderNodeBump")
        bump.location = (-390, -150)
        bump.inputs["Strength"].default_value = .24
        bump.inputs["Distance"].default_value = .24/grain
        t.links.new(tc.outputs["Object"], stretch.inputs[0])
        t.links.new(stretch.outputs[0], n.inputs["Vector"])
        t.links.new(n.outputs["Fac"], bump.inputs["Height"])
        t.links.new(n.outputs["Fac"], tint.inputs[0])
        t.links.new(tint.outputs[0], p["Base Color"])
        t.links.new(bump.outputs["Normal"], p["Normal"])
    return m


ivory = finish("Unbleached cotton", "fff7e6", 73)
linen = finish("Rag paper", "e6cfa2", 80)
kraft = finish("Cut edge", "be8450", 91)
cream = finish("Lemon vellum", "ffe7ae", 70)
red = finish("Red ink", "db0007", 104)
berry = finish("Bucket • carmine", "e4002b", 108, .46)
yellow = finish("Yellow ink", "ffbc0d", 100)
charcoal = finish("Charcoal", "202124", 90)
ink = finish("Ink wash", "103849", 80)
lake = finish("Baltic blue", "237585", 80)
jade = finish("Fold shadow", "357665", 82)
leaf = finish("Fold light", "8caf4a", 82)
verdigris = finish("Patina", "57af95", 76)
teal = finish("Emerald", "175b56", 98)
coral = finish("Paprika", "e15331", 103)
rose = finish("Strawberry", "f89a78", 91)
medlar = finish("Marigold", "f4982b", 80)
roof = finish("Terracotta", "c73220", 78)
clay = finish("Tile • light", "ec6541", 76)
oxide = finish("Tile • shadow", "942b25", 77)
brass = finish("Spun brass", "e79b3b", 0, .31, .75, .18)
gilt = finish("Gold leaf", "ffd574", 0, .22, .6, .32)
bronze = finish("Hinge", "925325", 0, .34, .61)
ruby = finish("Enamel", "e10020", 0, .18, .23, .58)
window = finish("Window reflection", "295267", 0, .26, .35, .48)
glow = finish("Candle", "ffb340", 0, .36, 0, .06, .81)
bulb = finish("Filament", "ffdc83", 0, .24, .08, .1, 3.5)


class Kit:
    """Batch glued parts in one editable mesh. Positive x is right. Front is -y."""
    def __init__(self):
        self.v, self.f, self.mi, self.mats = [], [], [], []

    def face(self, ids, m):
        if m not in self.mats:
            self.mats.append(m)
        self.f.append(tuple(ids))
        self.mi.append(self.mats.index(m))

    def sweep(self, rings, m, caps=True, edge=None):
        a, n = len(self.v), len(rings[0])
        if caps:
            self.face(reversed(range(a, a+n)), m)
        for level, data in enumerate(rings):
            self.v.extend(data)
            if level:
                for i in range(n):
                    j = (i+1) % n
                    self.face((a+i, a+j, a+j+n, a+i+n), edge or m)
                a += n
        if caps:
            self.face(range(a, a+n), m)

    def box(self, m, pos, dims, angle=0.):
        x, y, z = pos
        a, b, c = (s/2 for s in dims)
        self.sweep([[(x+u*cos(angle)-v*sin(angle), y+v*cos(angle)+u*sin(angle), z+w)
                     for u, v in ((-a,-b), (a,-b), (a,b), (-a,b))]
                    for w in (-c, c)], m)

    def rod(self, m, a, b, r1, r2=None, n=12):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = Vector((0,0,1) if abs(axis.z)<.95 else (0,1,0)).cross(axis).normalized()
        v = axis.cross(u)
        ring = [u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
        self.sweep([[p+d*q for q in ring] for p, d in ((a, r1), (b, r1 if r2 is None else r2))], m)

    def ball(self, m, pos, radii, n=16, steps=9):
        x, y, z = pos
        a, b, c = radii if isinstance(radii, tuple) else (radii,)*3
        self.sweep([[(x+a*cos(h)*cos(i*tau/n), y+b*cos(h)*sin(i*tau/n), z+c*sin(h))
                     for i in range(n)] for h in np.linspace(-1.53, 1.53, steps)], m)

    def plate(self, m, outline, z, thickness, edge=None):
        self.sweep([[(x, y, h) for x, y in outline] for h in (z-thickness/2, z+thickness/2)], m, edge=edge)

    def card(self, m, outline, y, thickness, edge=None):
        # Read the cutting path counterclockwise from the painted side.
        self.sweep([[(x, w, z) for x, z in outline] for w in (y+thickness/2, y-thickness/2)], m, edge=edge)

    def disk(self, m, xyz, rad, d=.012, n=32):
        x, y, z = xyz
        self.rod(m, (x,y-d/2,z), (x,y+d/2,z), rad, n=n)

    def path(self, m, path, rad=.01, n=8, cycle=False):
        for a, b in zip(path, path[1:]+(path[:1] if cycle else [])):
            self.rod(m, a, b, rad, n=n)

    def ring(self, m, pos, radius, gauge, axis=2, n=48):
        x, y, z = pos
        def point(a, b):
            u, v = (radius+gauge*cos(b))*cos(a), (radius+gauge*cos(b))*sin(a)
            w = gauge*sin(b)
            return [(x+w,y+u,z+v), (x+v,y+w,z+u), (x+u,y+v,z+w)][axis]
        self.sweep([[point(tau*i/n, -tau*j/8) for j in range(8)] for i in range(n+1)], m, caps=False)

    def done(self, name, parent=None, loc=(0,0,0), bevel=0, segs=2):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.mi)
        mesh.update()
        ob = add(name, mesh, loc, parent)
        if bevel:
            mod = ob.modifiers.new("Cut edge", "BEVEL")
            mod.width = bevel
            mod.segments = segs
            mod.harden_normals = True
            mod.use_clamp_overlap = False
            mod.angle_limit = .64
            ob.modifiers.new("Bookbinder normals", "WEIGHTED_NORMAL")
        return ob


def arc(x, z, w, h, a=0, b=pi, n=16):
    return [(x+w*cos(u), z+h*sin(u)) for u in np.linspace(a,b,n+1)]


def rect(x, z, w, h, radius):
    return sum([arc(x+i*(w/2-radius), z+j*(h/2-radius), radius, radius,
                    m*pi/2, (m+1)*pi/2, 6)
                for m,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))], [])


def light(name, pos, color, energy, size, target=(0,0,0), shadow=False, sun=False):
    lamp = bpy.data.lights.new(name, "SUN" if sun else "AREA")
    lamp.energy, lamp.color, lamp.use_shadow = energy, rgb(color), shadow
    if sun:
        lamp.angle = size
    else:
        lamp.shape, lamp.size = "DISK", size
    ob = add(name, lamp, pos)
    ob.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    return ob


def legend(text, pos, size, mat, parent, ratio=1, spacing=1.08, depth=.005):
    d = bpy.data.curves.new(text, "FONT")
    d.body, d.size = text, size
    d.align_x = d.align_y = "CENTER"
    d.space_character = spacing
    d.extrude, d.bevel_depth = depth, .0026
    d.materials.append(mat)
    ob = add("Letterpress • "+text, d, pos, parent)
    ob.rotation_euler.x = pi/2
    ob.scale.x = ratio
    return ob


def sky(name, y, low, high, h0, h1, intensity=1):
    m = bpy.data.materials.new(name)
    t = m.node_tree
    t.nodes.clear()
    tc = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    ramp = t.nodes.new("ShaderNodeValToRGB")
    em = t.nodes.new("ShaderNodeEmission")
    out = t.nodes.new("ShaderNodeOutputMaterial")
    for i, node in enumerate((tc,sep,ramp,em,out)):
        node.location = (i*270-850, 0)
    a, b = ramp.color_ramp.elements
    a.position, b.position = .30, .7
    a.color, b.color = (*rgb(low),1), (*rgb(high),1)
    em.inputs[1].default_value = intensity
    t.links.new(tc.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs[0])
    t.links.new(ramp.outputs["Color"], em.inputs[0])
    t.links.new(em.outputs[0], out.inputs[0])
    k = Kit()
    k.box(m, (0,y,(h0+h1)/2), (220,.03,(h1-h0)*2.5))
    return k.done(name)


def cloud(x,y,z,s):
    k = Kit()
    outline = [(-1.2,0), (1.2,0)]
    for x0, radius, height in ((.91,.29,.16), (.47,.15,.25), (.03,.29,.45), (-.54,.28,.29), (-1.01,.19,.15)):
        outline.extend(arc(x0,.045,radius,height,.05, pi-.05, 13))
    k.card(ivory, [(a*s,b*s) for a,b in outline], 0, .04*s, cream)
    k.done("Deckle • cloud", loc=(x,y,z), bevel=.008*s)


group("00  |  Key and fill",1,240)
light("Late morning", (8, 3.1, 7.6), "ffe1ac", 6., .145, shadow=True, sun=True)
light("North light", (-6,-5,7), "9dd9ff", 1.75, .4, sun=True)
group("00  |  Camera")
camera = add("Theatre seat", bpy.data.cameras.new("24 fps • two cuts"))
camera.rotation_mode = "QUATERNION"
lens = camera.data
lens.clip_start, lens.clip_end = .022, 172
lens.dof.use_dof = True
lens.dof.aperture_blades = 8
scene.camera = camera


def view(f, eye, target, mm, aperture, shift=0, focus=None):
    a, b = Vector(eye), Vector(target)
    camera.location = a
    camera.rotation_quaternion = (b-a).to_track_quat("-Z", "Y")
    lens.lens = mm
    lens.shift_x = shift
    lens.dof.focus_distance = (Vector(focus)-a).length if focus is not None else (b-a).length
    lens.dof.aperture_fstop = aperture
    key(camera, f, "location", "rotation_quaternion")
    key(lens, f, "lens", "shift_x")
    key(lens.dof, f, "focus_distance", "aperture_fstop")


def active(start, end):
    return not args.preview or any(start <= f <= end for f in args.preview)


W = 3.2
PITCH = W/16
HOLE = W*.00875
# Ribbon is meshed in unbent (across, along, height) coordinates.
# Each paper segment wraps around two genuine holes. Ink gets its own top faces.
def ribbon(y0, count, road=False):
    k = Kit()
    z0, z1 = -.016, .016
    inner = W*(.5-.027*2)
    def quad(m, a, b, c, d):
        i = len(k.v)
        k.v.extend((a,b,c,d))
        k.face(range(i,i+4),m)
    for j in range(count):
        ya = y0+j*PITCH
        yb = ya+PITCH
        lanes = [-inner, -.4436*W, -.4394*W, -.009*W, .009*W, .4394*W, .4436*W, inner]
        for i, (xa, xb) in enumerate(zip(lanes, lanes[1:])):
            color = {1:red,5:yellow}.get(i, ivory)
            runs = [(ya, yb, color)]
            if i == 3 and road:
                phase = (ya-y0) % (W*.41)
                split = min(yb, ya+(W*.24-phase if phase<W*.24 else W*.41-phase))
                runs = [(ya, split, yellow if phase < W*.24 else ivory),
                        (split, yb, ivory if phase < W*.24 else yellow)]
            for ya1, yb1, m in runs:
                if yb1-ya1 > 1e-6:
                    quad(m,(xa,ya1,z1),(xb,ya1,z1),(xb,yb1,z1),(xa,yb1,z1))
                    quad(m,(xa,yb1,z0),(xb,yb1,z0),(xb,ya1,z0),(xa,ya1,z0))
        for sign in (-1,1):
            cx = sign*W*.473
            cy = (ya+yb)/2
            def circle(i, outer):
                a = tau*i/16
                x, y = cos(a), sin(a)
                if outer:
                    s = max(abs(x),abs(y))
                    return cx+W*.027*x/s, cy+PITCH*.5*y/s
                return cx+HOLE*x, cy+HOLE*y
            for i in range(16):
                a,b = circle(i, True), circle(i+1,True)
                c,d = circle(i+1,False), circle(i,False)
                quad(ivory, (*a,z1), (*b,z1), (*c,z1), (*d,z1))
                quad(ivory, (*d,z0), (*c,z0), (*b,z0), (*a,z0))
                quad(linen, (*d,z0), (*d,z1), (*c,z1), (*c,z0))
            x = sign*W/2
            quad(linen,(x,ya,z0*sign),(x,yb,z0*sign),(x,yb,z1*sign),(x,ya,z1*sign))
    for y,t in ((y0,1),(y0+count*PITCH,-1)):
        quad(ivory,(-W/2,y,z0*t),(W/2,y,z0*t),(W/2,y,z1*t),(-W/2,y,z1*t))
    return k


def arch(k, x, y, z, w, h, trim, glass, frame, cross=True, arch=True):
    head = min(w*.5,h*.42) if arch else 0
    def pane(radius, base):
        return [(x-radius,base), (x+radius,base)] + (
            arc(x,z+h-head,radius,head+radius-w/2) if arch else
            [(x+radius,z+h+radius-w/2), (x-radius,z+h+radius-w/2)])
    k.card(frame, pane(w/2+trim,z-trim), y, .042)
    k.card(glass, pane(w/2,z), y-.025, .023)
    k.box(frame, (x,y-.026,z-.018), (w+trim*3,.103,trim))
    if cross:
        k.box(frame,(x,y-.043,z+h*.50), (trim*.57,.016,h))
        k.box(frame,(x,y-.043,z+h*.59), (w,.016,trim*.55))


def strip(k, a, b, mat, width, y, d=.014):
    x,z = a
    u,h = b
    l = hypot(u-x,h-z)
    p,q = (h-z)*width/(2*l), (x-u)*width/(2*l)
    k.card(mat, [(x+p,z+q),(u+p,h+q),(u-p,h-q),(x-p,z-q)], y, d)


def awning(k, x, y, z, w, m):
    n = 7
    for i in range(n):
        color = m if i%2==0 else ivory
        u = x+w*((i+.5)/n-.5)
        # Single folded sheet in the y,z plane.
        k.sweep([[(a,y,z),(a,y-.22,z-.101),(a,y-.22,z-.122),(a,y,z-.021)]
                 for a in (u-w/(2*n),u+w/(2*n))], color)
        tab = arc(u,z-.127,w/(2*n),.045,pi,tau,8)+[(u+w/(2*n),z-.098),(u-w/(2*n),z-.098)]
        k.card(color,tab,y-.223,.019)


def clockface(k, x, y, z, rad):
    k.disk(brass,(x,y,z),rad,.078,64)
    k.disk(ink,(x,y-.045,z),rad*.94,.05,64)
    k.ring(gilt,(x,y-.077,z),rad*.94,.016,1)
    k.ring(brass,(x,y-.075,z),rad*.69,.012,1)
    k.disk(cream,(x,y-.071,z),rad*.65,.014,48)
    for i in range(12):
        dx,dz = sin(i*pi/6)*rad,cos(i*pi/6)*rad
        strip(k,(x+dx*.74,z+dz*.74),(x+dx*.89,z+dz*.89),gilt,.028,y-.087)
    for a, l in ((-1.07,.52),(1.018,.72)):
        strip(k,(x,z),(x+sin(a)*rad*l,z+cos(a)*rad*l),ink,.032,y-.103)
    k.disk(gilt,(x,y-.127,z),rad*.074,.05)


def fold(ob, start, duration, angle=-85):
    for f in range(start,start+duration+10):
        ob.rotation_euler.x = radians(angle)*(1-unfold(f,start,duration))
        key(ob,f,"rotation_euler")


def hinge(k, width, radius=.042):
    for sign in (-1, 1):
        x = sign*width*.31
        k.rod(bronze,(x-.16,0,0),(x+.16,0,0),radius,n=18)
        for side in (-1,1):
            k.rod(gilt,(x+side*.09,0,0),(x+side*.15,0,0),radius*1.15,n=18)


def townhome(name, x, y, rot, w, h, pitch, mat, style, start, duration, floors=2, hall=False):
    root = add(name,loc=(x,y,.04))
    root.rotation_euler.z = rot
    k = Kit()
    hinge(k,w)
    k.box(kraft,(0,0,-.031),(w-.03,.10,.035))
    k.done(name+" • hinge",root)
    page = add(name+" • fold",parent=root)
    fold(page,start,duration,-84)
    k = Kit()
    a = w*.5
    # Rich crest silhouettes borrowed from paper village kits.
    if style == 1:
        contour = [(a-i*a/5, h+j*pitch/5) for i in range(5) for j in (i,i+1)]
        contour += [(-x1,z1) for x1,z1 in reversed(contour)]
    elif style == 2:
        contour = [(a*(1-u), h+pitch*(.5-.5*cos(pi*u))) for u in np.linspace(0,2,31)]
    else:
        contour = [(a,h),(0,h+pitch),(-a,h)]
    k.card(mat,[(-a,0),(a,0)]+contour,0,.089,linen)
    k.path(cream if style else clay,[(x1,-.042,z1) for x1,z1 in contour],.048,10)
    k.path(roof,[(x1,.006,z1+.032) for x1,z1 in contour],.055,10)
    k.box(cream,(0,-.045,h-.03),(w+.045,.126,.095))
    k.box(oxide,(0,-.03,h-.115),(w,.095,.042))
    k.box(linen,(0,-.045,.102),(w,.083,.158))
    for s in (-1,1):
        k.box(cream,(s*(a-.086),-.043,h/2),(.105,.058,h-.012))
        for j in range(6):
            k.box(linen,(s*(a-.086),-.067,.17+j*.117),(.15,.044,.083))
    cols = 3 if w>1.84 else 2
    sill, level = .977, (h-1.08)/floors
    dx = (w-.25)/cols
    for i in range(cols):
        u = (i-(cols-1)/2)*dx
        arch(k,u,-.063,.094,dx*.69,.69,.041,ink if i==cols//2 else window,cream,False)
        if i==cols//2:
            k.box(brass,(u,-.107,.335),(.034,.025,.487))
            k.disk(gilt,(u+.052,-.123,.365),.023)
        else:
            k.box(gilt,(u,-.11,.51),(dx*.65,.015,.022))
            for j in range(4):
                k.box(rng.choice((medlar,rose,linen,clay)),(u+dx*.143*(j-1.5),-.113,.21),
                      (dx*.136,.018,rng.uniform(.087,.188)))
        for j in range(floors):
            z = sill+level*(j+.16)
            pane = rng.choice((window,window,ink,window,glow))
            arch(k,u,-.056,z,dx*.47,level*.66,.041,pane,ivory,arch=bool(j==floors-1 or hall))
            if j==floors-1:
                k.box(cream,(u,-.083,z+level*.68),(dx*.61,.08,.036))
            if j==0 and i!=cols//2 and not hall:
                k.box(oxide,(u,-.141,z+.024),(dx*.5,.115,.075))
                for q in (-1,0,1):
                    k.ball(jade,(u+q*.076,-.128,z+.091),(.084,.05,.062),9,5)
                    k.ball(rose if q else yellow,(u+q*.085,-.167,z+.129),.034,8,4)
    k.box(cream,(0,-.046,.927),(w,.084,.065))
    if hall:
        clockface(k,0,-.077,h+pitch*.345,.517)
        for j in (-1,1):
            for i in range(1,6):
                u = j*(a-.095)*i/5
                top = h+pitch*(1.-i/5)+.185
                k.box(cream,(u,-.086,(h+top)*.5),(.065,.12,top-h+.4))
                k.rod(verdigris,(u,-.09,top),(u,-.09,top+.178),.069,.011)
                k.ball(gilt,(u,-.09,top+.187),.036)
            arch(k,j*.882,-.077,h+.107,.156,.428,.04,window,ivory)
        for j in (-1,0,1):
            k.card(oxide,[(j*.76-.37,.86),(j*.76+.37,.86),(j*.76,1.3)],-.125,.053)
            k.card(cream,[(j*.76-.3,.875),(j*.76+.3,.875),(j*.76,1.216)],-.153,.03)
    else:
        awning(k,0,-.084,.945,w-.22,rng.choice((berry,teal,roof)))
        if pitch>.65:
            arch(k,0,-.057,h+.115,.235,min(.4,pitch*.44),.042,ink,cream)
        else:
            k.disk(cream,(0,-.058,h+pitch*.37),.147,.03)
            k.disk(window,(0,-.077,h+pitch*.37),.096,.02)
        if style:
            k.ball(brass,(0,0,h+pitch+.075),.073)
    k.done(name+" • frontage",page,bevel=.005,segs=1)
    if hall:
        bind("clock",page,(0,-.22,h+pitch*.345))
    depth = .97 if not hall else 1.26
    # Two parallel accordion walls share one angle. Shape keys shear the returns
    # so their edges track both faces even at intermediate hinge positions.
    k = Kit()
    k.card(mat,[(-a,0),(a,0)]+contour,depth,.032)
    for sign in (-1,1):
        k.box(mat,(sign*(a-.035),depth/2,h/2),(.052,depth,h))
        k.box(cream,(sign*(a-.021),depth/2,h-.085),(.063,depth,.081))
    for s in (-1,1):
        for j in range(13):
            t,u = j/13, (j+1)/13
            za,zb = h+pitch*t,h+pitch*u
            xa,xb = s*(a+.053)*(1-t),s*(a+.053)*(1-u)
            k.card(clay if j%4==0 else roof, [(xa,za),(xb,zb),(xb,zb+.036),(xa,za+.057)],depth*.5,depth+.065)
            k.rod(oxide,(xa,.025,za+.046),(xa,depth+.045,za+.046),.014,n=7)
    k.rod(roof,(0,-.045,h+pitch+.06),(0,depth+.05,h+pitch+.06),.062)
    ret = k.done(name+" • folded returns",root)
    basis = ret.shape_key_add(name="Upright")
    across = ret.shape_key_add(name="Fold away")
    down = ret.shape_key_add(name="Lower")
    for base, u, v in zip(basis.data,across.data,down.data):
        u.co.y += base.co.z
        v.co.z = 0
    across.slider_min = -.1
    for f in range(start,start+duration+10):
        t = radians(84)*(1-unfold(f,start,duration))
        across.value, down.value = sin(t),1-cos(t)
        key(across,f,"value")
        key(down,f,"value")
    return page


def campanile():
    k = Kit()
    w,h = 1.21,4.45
    k.box(medlar,(0,0,h/2),(w,.128,h))
    for j in (-1,1):
        k.box(cream,(j*.542,-.075,h/2),(.115,.071,h))
        arch(k,j*.235,-.095,h-1.05,.239,.814,.063,ink,ivory)
        for q in range(5):
            k.box(brass,(j*.235,-.149,h-.92+q*.12),(.238,.04,.054))
    for z in (h-1.243,h-1.176,h-.056,h+.05):
        k.box(cream,(0,-.035,z),(1.36,.217,.057))
    for i in range(11):
        k.box(brass,((i-5)*.113,-.178,h+.122),(.024,.034,.18))
    k.box(gilt,(0,-.177,h+.214),(1.29,.057,.034))
    contour = [(.716,0),(.68,.15),(.466,.27),(.357,.49),(.292,.80),(.26,1.05),
               (.26,1.32),(.39,1.42),(.32,1.57),(.18,1.74),(.081,1.98),(.014,2.34)]
    cap = [(x,h+z) for x,z in contour]+[(-x,h+z) for x,z in reversed(contour)]
    k.card(teal,cap,0,.148)
    k.card(verdigris,[(x,h+z) for x,z in contour]+[(0,h+2.34),(0,h)],-.08,.018)
    for z,w in ((1.015,.654),(1.315,.64),(1.419,.771)):
        k.box(gilt,(0,-.085,h+z),(w,.137,.042))
    for x in (-.14,0,.14):
        arch(k,x,-.103,h+1.065,.083,.195,.017,ink,cream,False)
    k.ball(gilt,(0,0,h+2.32),.089)
    k.rod(brass,(0,0,h+2.32),(0,0,h+2.75),.016)
    k.card(ruby,[(0,h+2.51),(.53,h+2.61),(0,h+2.72)],0,.022)
    ob = k.done("Belfry • copper crown",loc=(2.76,10.69,.047),bevel=.006)
    fold(ob,29,28)
    bind("spire",ob,(0,0,h+2.32))


def tree(x,y,z,s,start=None,shade=False):
    k = Kit()
    k.box(kraft,(0,0,.36),(.063,.058,.72))
    for side in (-1,1):
        strip(k,(0,.395),(side*.19,.685),kraft,.043,0,.057)
    for i,(a,b,r0,h0) in enumerate(((-.17,.85,.18,.292),(.17,.778,.19,.279),(0,1.096,.28,.479))):
        contour = [(a-r0,.0+b),(a-.79*r0,b-h0*.59),(a,b-h0),(a+.9*r0,b-h0*.4),
                   (a+r0,b+h0*.22),(a+r0*.62,b+h0*.598),(a,b+h0),(a-.657*r0,b+.748*h0)]
        k.card(teal if shade else jade,contour,-.065*i,.051)
        k.card(verdigris if shade else leaf,[(a,b-h0)]+contour[3:7],-.065*i-.035,.025)
        strip(k,(a,b-h0+.015),(a,b+h0-.085),linen,.012,-.065*i-.056)
    ob = k.done("Linden • folded leaf",loc=(x,y,z),bevel=.006,segs=1)
    ob.scale = (s,s,s)
    if start is not None:
        fold(ob,start,14,-82)
    return ob


def tram():
    blue = finish("Wrocław tram • enamel", "147ab9", 50, .29, .15,.23)
    k = Kit()
    k.plate(ink,rect(0,0,2.73,.68,.135),.21,.178)
    k.plate(blue,rect(0,0,2.82,.754,.141),.375,.286)
    k.plate(cream,rect(0,0,2.81,.738,.14),.74,.497)
    k.plate(blue,rect(0,0,2.83,.744,.14),1.013,.114)
    k.plate(linen,rect(0,0,2.78,.717,.143),1.084,.056)
    k.plate(ink,rect(0,0,1.12,.53,.076),1.139,.106)
    for j in (-1,1):
        k.box(brass,(0,j*.375,.477),(2.604,.031,.031))
        k.box(brass,(0,j*.369,.968),(2.615,.024,.043))
        for i in range(8):
            x = (i-3.5)*.313
            door = i in (0,7)
            if door:
                k.box(cream,(x,j*.381,.558),(.28,.035,.741))
            k.card(window if i%3 else ink,rect(x,.731,.247,.343,.051),j*(.409 if door else .378),.028)
            k.box(linen,(x,j*(.429 if door else .4),.842),(.246,.014,.019))
            if not door:
                k.ball(rng.choice((medlar,rose,linen)),(x,j*.402,.627),(.059,.023,.067),10,6)
                k.box(oxide if i%2 else lake,(x,j*.4,.57),(.13,.024,.037))
        for q in (-1,1):
            k.rod(gilt,(j*1.397,q*.171,.417),(j*1.436,q*.171,.417),.071)
            k.ball(bulb,(j*1.441,q*.171,.417),(.026,.046,.046))
            k.box(window,(j*1.411,q*.129,.73),(.026,.24,.371))
            k.rod(ink,(j*.836,q*.213,.142),(j*.836,q*.303,.142),.133,n=24)
            k.rod(brass,(j*.836,q*.299,.142),(j*.836,q*.314,.142),.07,n=20)
        for q in (-1,1):
            k.path(bronze,[(0,q*.107,1.181),(j*.339,q*.107,1.456),(0,q*.107,1.747)],.022)
    k.rod(charcoal,(0,-.28,1.747),(0,.28,1.747),.026)
    ob = k.done("Blue streetcar",bevel=.007)
    bind("tram",ob,(0,0,.601))
    for f in (1,35,49,65,80,96):
        ob.location = ((f-71)*.148,7.37,.045)
        key(ob,f,"location")
    k = Kit()
    for sign in (-1,1):
        k.box(brass,(0,7.37+.253*sign,.03),(32,.037,.023))
        x = sign*7.57
        k.rod(teal,(x,7.76,0),(x,7.76,2.16),.063,.038)
        k.rod(ink,(x,7.76,2.021),(x,7.37,1.851),.03)
    k.rod(bronze,(-7.59,7.37,1.81),(7.59,7.37,1.81),.011)
    k.done("Track • polished rails")


def town():
    group("01  |  Paper avenue",1,96)
    sky("Dawn",24,"fff4d2","62bbd1",1.4,9.6,1.38)
    light("Table bounce", (-3,-6,9),"ffe2b7",1850,9,(0,5,1),True)
    light("Street glint", (5.4,6.31,6),"ffd190",390,3,(0,9,2))
    cloud(-6,19,5.19,1.24)
    cloud(7.5,19,5.26,1.68)
    cloud(.53,18,6.88,.78)
    k = Kit()
    k.box(kraft,(0,-2,-.391),(45,36,.6))
    oak = finish("Morning oak","b26d3c",5.1,.414,0,.175)
    for node in oak.node_tree.nodes:
        if node.type == "VECT_MATH":
            node.inputs[1].default_value = (.106,1.73,.87)
        if node.type == "TEX_NOISE":
            node.inputs["Detail"].default_value = 4.2
        if node.type == "VALTORGB":
            a,b = node.color_ramp.elements
            a.position,b.position = .25,.73
            a.color,b.color = (*rgb("794225"),1),(*rgb("db985d"),1)
        if node.type == "BUMP":
            node.inputs["Strength"].default_value = .082
    k.box(oak,(0,-2,-.091),(36,34,.121))
    for sign in (-1,1):
        k.box(kraft,(sign*6.07,6.28,-.02),(8.86,13.79,.021))
        k.box(cream,(sign*6.215,6.28,-.002),(8.576,13.57,.027))
        k.box(gilt,(sign*1.813,6.28,-.002),(.035,13.64,.02))
        k.box(linen,(sign*2.366,2.991,.017),(.956,6.787,.04))
        for i in range(-1,22):
            k.box(kraft,(sign*2.153,.29*i,.039),(.381,.017,.009))
        for i in range(8):
            k.box(ivory,(sign*1.172,5.669+i*.125,.022),(.438,.069,.014))
    k.done("Leather backing • cast shadows",bevel=.003,segs=1)
    ribbon(-12,94).done("Perforated receipt")
    group("02  |  Red roofs",1,96)
    for side in (-1,1):
        for i,(y,w,h) in enumerate(((.53,1.748,2.32),(2.29,1.715,2.57),(4.06,1.762,2.755),(5.78,1.55,2.13))):
            townhome("East gate" if side>0 else "West gate", side*2.942, y, -side*pi/2,
                     w,h,.88,[medlar,rose,verdigris,coral,cream][(i+side*2)%5],
                     i%3,3+4*i+side,19)
        for i,y in enumerate((1.689,3.319,5.397)):
            tree(side*2.139,y,.051,1.08+.13*i,13+4*i+side,i==2)
    base = [(-6.42,2.08,2.882,1.11,coral,1),
            (-4.413,1.855,2.528,.96,medlar,0),
            (-2.513,1.858,2.721,1.32,rose,2),
            (-.808,1.488,3.008,.991,verdigris,1),
            (1.55,3.147,3.184,1.945,roof,0),
            (4.102,1.873,2.93,1.12,cream,2),
            (6.081,2.036,2.51,1.35,coral,1),
            (8.192,2.11,3.191,1.251,leaf,0)]
    for i,(x,w,h,p,m,style) in enumerate(base):
        townhome("Old Town Hall" if i==4 else "Market Square",x,9.24,0,w,h,p,m,style,
                 22+2*abs(i-4),26,2,i==4)
    campanile()
    for i,x in enumerate((-6.29,-4.837,-.424,3.55,5.844,7.366)):
        tree(x,8.379,.038,rng.uniform(.7,1.223),37+i,i%2)
    group("03  |  Streetcar",1,96)
    tram()
    for f in range(1,97):
        x = pose(f,(1,.468,.009),(31,-.31,-.025),(66,-1.23,-.007),(96,-.47,.049))
        y = pose(f,(1,-7.35,.157),(35,-2.74,.104),(68,-.084,.055),(96,1.419,.049))
        z = pose(f,(1,2.519,-.02),(33,1.773,0),(72,2.95,.029),(96,3.64,.019))
        aim_y = pose(f,(1,-1.998,.14),(45,6.787,.102),(73,8.459,.012),(96,8.66,0))
        aim_z = pose(f,(1,0,0),(14,.145,.026),(43,1.986,.047),(71,2.621,.009),(96,2.88,.009))
        aim_x = pose(f,(1,0,0),(35,.126,.011),(69,.398,.013),(96,.91,.017))
        mm = pose(f,(1,42,-.21),(47,23.8,-.247),(74,20.085,-.049),(96,18.95,-.071))
        shift = pose(f,(1,0,0),(46,-.085,-.0015),(96,-.115,0))
        ap = pose(f,(1,.338,.001),(42,.193,-.004),(96,.14,0))
        view(f,(x,y,z),(aim_x,aim_y,aim_z),mm,ap,shift)



def ticket(k, is_burger):
    """Laminated die-cut ticket. Outline and the actual bore share a closed band."""
    m = yellow if is_burger else berry
    y0 = -.838
    line = arc(0,0,.998,.998,0,tau,100)[:-1] if is_burger else rect(0,0,2.082,2.056,.108)
    if not is_burger:
        # Extra points on the long edges keep the bore circular opposite a straight cut.
        line = [(x+(u-x)*t,y+(v-y)*t) for (x,y),(u,v) in zip(line,line[1:]+line[:1])
                for t in np.linspace(0,1,int(hypot(u-x,v-y)*23)+1,endpoint=False)]
    def band(path):
        rim, bore = [], []
        for x,y in path:
            length = hypot(x,y-y0)
            rim.append((x,y))
            bore.append((.072*x/length,y0+.072*(y-y0)/length))
        return rim,bore
    rim, bore = band(line)
    count = len(rim)
    for path,z in ((rim,-.049),(rim,.026),(bore,.026),(bore,-.049)):
        k.v.extend((x,y,z) for x,y in path)
    for i in range(count):
        j=(i+1)%count
        for level,material in enumerate((m,m,brass,m)):
            a,b = level*count, ((level+1)%4)*count
            k.face((a+i,a+j,b+j,b+i), material)
    for scale, col in ((.926,gilt),(.952,ivory)):
        path = [(x*scale,y*scale,.031) for x,y in line]
        for a,b in zip(path,path[1:]+path[:1]):
            if min(hypot(a[0],a[1]-y0),hypot(b[0],b[1]-y0))>.132:
                k.rod(col,a,b,.0068,n=7)
    k.ring(brass,(0,y0,.031),.086,.016)
    k.ring(gilt,(0,y0,.038),.101,.008)
    # The trolley is supported from behind. It never runs through the other card.
    k.box(bronze,(0,1.167,-.009),(.32,.435,.067))
    k.box(brass,(0,1.335,-.007),(.52,.166,.18))
    k.rod(gilt,(0,1.22,-.007),(0,1.25,-.007),.038,n=16)
    for sign in (-1,1):
        k.rod(brass,(sign*.208,-.64,.079),(sign*.411,-.64,.079),.042)
        k.rod(gilt,(sign*.241,-.64,.079),(sign*.304,-.64,.079),.051)


def folded_bucket(k):
    honey = finish("Chicken • deep ridges","b34b12",119)
    batter = finish("Chicken • fried card","ec8420",148)
    crisp = finish("Chicken • high points","ffc452",113)
    def drumstick(x,z,w,h,rot,base):
        def p(u,v):
            return x+w*u*cos(rot)-h*v*sin(rot), z+w*u*sin(rot)+h*v*cos(rot)
        outside = []
        for j in range(66):
            a = tau*j/66
            s = rng.uniform(.91,1.06)
            outside.append(p((1-.182*sin(a))*s*cos(a), s*sin(a)))
        a,b = p(0,.51),p(0,1.303)
        strip(k,a,b,ivory,.068,base-.002,.037)
        for side in (-1,1):
            u,v = p(side*.101,1.286)
            k.disk(ivory,(u,base-.022,v),.058,.033,18)
        k.card(honey,outside,base-.024,.033,cream)
        k.card(batter,[(x+(u-x)*.93,z+(v-z)*.93+.013) for u,v in outside],base-.043,.02)
        for _ in range(77):
            a, d = rng.random()*tau, sqrt(rng.random())*.866
            u,v = p(d*cos(a)*(1-.16*sin(a)),d*sin(a))
            radius = rng.uniform(.013,.038)
            polygon = [(u+radius*cos(a+i*tau/5),v+radius*sin(a+i*tau/5)) for i in range(5)]
            k.card(rng.choice((batter,honey,crisp,crisp)),polygon,base-rng.uniform(.055,.069),.012)
    k.card(ivory,[(-.464,.02),(.464,.02),(.662,.821),(-.662,.821)],.0,.04,linen)
    drumstick(-.319,1.038,.241,.297,.52,.017)
    drumstick(.329,1.062,.232,.318,-.477,.006)
    drumstick(-.075,.965,.256,.284,.156,-.017)
    for i in range(7):
        a, b = 2*i/7-1,2*(i+1)/7-1
        xmid = (a+b)/2
        k.card(berry if i%2==0 else ivory,[(.463*a,.035),(.463*b,.035),(.654*b,.802),(.654*a,.802)],
               -.067-.026*(1-xmid*xmid),.021)
    for z,w in ((.033,.953),(.807,1.39)):
        k.card(ivory,rect(0,z,w,.067,.031),-.099,.041,linen)
        k.box(cream,(0,-.124,z-.021),(w-.077,.007,.009))
    k.card(ruby,rect(0,.407,.601,.302,.092),-.125,.027,cream)


def folded_burger(k):
    bun = finish("Toasted bun","e68b22",124)
    toast = finish("Caramel crust","ac4715",110)
    seed = finish("Sesame","fff2b7",137)
    steak = finish("Patty","602919",119)
    grilled = finish("Char","8c4123",130)
    lettuce = finish("Lettuce","90c52f",133)
    curl = finish("Lettuce • cut edge","c7e65b",113)
    cheese = finish("Cheddar","ffb500",103)
    # Profile of the lower roll and alternating paper cuts.
    k.card(toast,rect(0,.152,1.44,.273,.125),-.017,.047,cream)
    k.card(bun,rect(0,.17,1.42,.204,.091),-.044,.028)
    def patty(z):
        contour = rect(0,z,1.55,.241,.106)
        contour = [(x,y+rng.uniform(-.019,.019)) for x,y in contour]
        k.card(steak,contour,-.043,.078,linen)
        for _ in range(98):
            x,h = rng.uniform(-.695,.695),z+rng.uniform(-.081,.077)
            k.ball(rng.choice((grilled,steak,steak,toast)),(x,-.081,h),
                   (rng.uniform(.016,.067),.012,rng.uniform(.013,.034)),7,5)
    def salad(z, phase):
        lower, upper = [], []
        for i in range(62):
            x = -1+2*i/61
            h = z+.034*sin(27*x+phase)+.027*cos(14*x)
            lower.append((x*.826,h-.029))
            upper.append((x*.79,h+.058))
        k.card(leaf,lower+list(reversed(upper)),-.074,.064)
        k.card(lettuce,[(x,z1+.025) for x,z1 in lower]+list(reversed(upper)),-.112,.024)
        k.path(curl,[(x,-.124,z1+.046) for x,z1 in lower],.009)
    patty(.39)
    patty(.691)
    salad(.23,.17)
    salad(.864,2.18)
    k.card(red,rect(0,.801,1.482,.113,.052),-.082,.047)
    k.card(cheese,[(-.806,.529),(-.635,.477),(-.356,.494),(.108,.353),
                   (.408,.49),(.775,.521),(.677,.617),(-.656,.61)],-.109,.033,cream)
    k.path(seed,[(-.567,-.135,.535),(-.31,-.135,.528),(.109,-.135,.391),(.444,-.135,.526)],.008)
    lower = [(-.771,.973),(-.737,.914),(-.535,.899),(.587,.897),(.749,.914)]
    k.card(toast,lower+arc(0,.968,.771,.447),-.068,.053,cream)
    k.card(bun,[(-.758,.977),(-.523,.953),(.609,.953)]+arc(0,.966,.763,.456,0,pi-.033,32),-.105,.036)
    k.card(medlar,[(-.681,1.093),(-.381,1.135),(.033,1.157),(.369,1.149)]+
           arc(0,.97,.746,.451,.39,pi-.41,24),-.131,.013)
    for j in range(4):
        for i in range(10-j*2):
            x = .144*(i-(9-j*2)/2)+rng.uniform(-.019,.019)
            z = 1.06+j*.087+rng.uniform(-.031,.029)
            if (x/.702)**2+((z-.973)/.4)**2 > .99:
                continue
            a = rng.uniform(-.83,.71)
            u = [(x+.039*cos(b)*cos(a)-.015*sin(b)*sin(a),z+.039*cos(b)*sin(a)+.015*sin(b)*cos(a))
                 for b in np.linspace(0,tau,12,endpoint=False)]
            k.card(seed,u,-.145,.019,linen)


def meal(side):
    burger = side>0
    name = "Burger" if burger else "Bucket"
    z = 2.32+(.316 if burger else 0.)
    k = Kit()
    ticket(k,burger)
    tray = k.done(name+" • ticket",bevel=.003,segs=2)
    y = .108
    x = side*1.932
    for f in range(176,224):
        end = 216 if burger else 210
        p = ease(f,183 if burger else 179,end)
        tray.location = (x*(1-p),y,z)
        key(tray,f,"location")
    bind(name.lower()+"Eye",tray,(0,-.838,.031))
    k = Kit()
    if burger:
        folded_burger(k)
    else:
        folded_bucket(k)
    page = k.done(name+" • folded menu",tray,(0,-.64,.079),bevel=.0024,segs=1)
    if not burger:
        legend("KFC",(0,-.152,.411),.264,ivory,page,.91,1.055).name = "Bucket • lettering"
    bind(name.lower(),page,(0,-.16,.729))
    t = 129 if burger else 120
    for f in range(t,195):
        a = unfold(f,t,12)-ease(f,168+(4 if burger else 0),188+(4 if burger else 0))
        page.rotation_euler.x = (a-1)*pi/2
        key(page,f,"rotation_euler")


def rivet():
    k = Kit()
    # Turned head with a raised contour, enamel centre and a narrow polished band.
    k.rod(brass,(0,0,0),(0,0,.146),.006,.047,n=28)
    k.rod(gilt,(0,0,.146),(0,0,.934),.047,n=28)
    k.rod(brass,(0,0,.9),(0,0,.946),.114,.131,n=56)
    k.rod(ink,(0,0,.945),(0,0,1.151),.098,.105,n=42)
    k.rod(gilt,(0,0,1.141),(0,0,1.215),.135,.209,n=56)
    k.ball(ruby,(0,0,1.53),(.472,.472,.45),56,30)
    k.ring(gilt,(0,0,1.53),.47,.014)
    k.ring(brass,(0,0,1.924),.224,.028)
    k.rod(gilt,(0,0,1.917),(0,0,1.976),.21,.169,n=46)
    k.rod(ink,(0,0,1.974),(0,0,1.982),.132,n=46)
    k.ring(gilt,(0,0,1.983),.102,.008)
    k.ball(gilt,(0,0,1.98),(.044,.044,.023))
    ob = k.done("One shared pin",bevel=.004)
    with (Path(__file__).resolve().parents[2]/"data/stores.csv").open(encoding="utf-8-sig") as f:
        records = [row for row in csv.DictReader(f)
                   if row["id"] in ("k-cbf7063415c64","m-ab687618473bc")]
    points = set((row["lat"],row["lon"]) for row in records)
    assert len(records)==2 and points=={("51.0967152","17.0341503")}
    ob["location_records"] = ", ".join(row["id"] for row in records)
    ob["latitude"], ob["longitude"] = map(float, next(iter(points)))
    ob["credit"] = "© OpenStreetMap contributors · ODbL 1.0 · see NOTICE.txt"
    ob["model"] = "A pop-up stage. Counter positions and dimensions are illustrative."
    bind("pin",ob,(0,0,1.53))
    for f in range(210,241):
        z = pose(f,(210,8.03,0),(219,4.97,-.441),(225,2.24,-.455),(227,1.792,0),
                 (230,1.834,0),(233,1.793,0))
        ob.location = (0,-.73,z)
        key(ob,f,"location")



def gallery_walls():
    # A half-ellipse in plan. Open cutaway at the front reveals the floor below.
    k = Kit()
    outline = [(x,-.983-.071*x*x) for x in np.linspace(-6.3,6.3,72)]+[(6.3,5.7),(-6.3,5.7)]
    k.plate(teal,outline,1.412,.31)
    k.plate(brass,outline,1.264,.064)
    k.plate(ivory,outline,1.591,.093)
    k.plate(cream,outline,.006,.128)
    k.box(teal,(0,1.29,.664),(12.64,.183,1.161))
    k.box(lake,(0,2.06,.045),(40,40,.047))
    for j in range(-6,7):
        x = j*.838
        y = -.61-.071*x*x
        k.box(ink,(x,y,.639),(.851,.155,1.175))
        arch(k,x,y-.089,.16,.618,.976,.052,window if j%3 else glow,linen,False)
        for d in (-.193,.193):
            k.box(brass,(x+d,y-.152,.605),(.024,.02,.85))
        k.box(gilt,(x,y-.159,.885),(.6,.02,.025))
        k.rod(brass,(x,y-.439,1.237),(x,y-.439,1.039),.012)
        k.ball(bulb,(x,y-.439,1.01),(.061,.061,.096))
    for j in (-1,1):
        for i in range(8,15):
            x,y = i*j*.38,-.955-.071*(i*.38)**2
            k.rod(gilt,(x,y,1.638),(x,y,2.06),.017,n=10)
        for z in (1.858,2.06):
            k.path(brass,[(x*j,-.955-.071*x*x,z) for x in np.linspace(3.028,6.28,30)],.027)
        for i in range(5):
            x,y = (3.751+.504*i)*j,.392-.508*i
            k.rod(cream,(x,y,1.627),(x,y,3.03),.121,.083,n=21)
            k.rod(gilt,(x,y,1.627),(x,y,1.737),.15,n=21)
            for b in (-1,1):
                strip(k,(x,2.82),(x+.223*b,3.351),cream,.117,y,.15)
            k.box(teal,(x,y,3.52),(.56,.684,.455))
            k.box(gilt,(x,y,3.31),(.57,.71,.037))
            k.box(ivory,(x,y,3.73),(.58,.695,.066))
            k.rod(brass,(x,y-.311,3.303),(x,y-.311,3.041),.016)
            k.ball(bulb,(x,y-.311,3.001),.086)
    # Sliding rails and slender uprights below the counter.
    for x in (-3.166,-1.951,1.951,3.166):
        k.rod(teal,(x,1.438,1.636),(x,1.438,2.653),.066,n=19)
        for z in (1.714,2.152,2.629):
            k.rod(brass,(x,1.438,z-.041),(x,1.438,z+.041),.078,n=19)
    for z in (2.313,2.629):
        k.rod(gilt,(-3.181,1.443,z),(3.181,1.443,z),.038,n=16)
    k.done("Gallery • upper and lower shop fronts",bevel=.006,segs=1)
    for side in (-1,1):
        x=1.932*side
        mat = berry if side<0 else yellow
        k = Kit()
        k.box(ink,(0,.291,1.884),(2.64,1.221,.516))
        k.box(teal,(0,1.712,2.041),(3.117,.139,.823))
        k.box(brass,(0,1.685,2.435),(3.139,.189,.058))
        k.box(brass,(0,.263,2.146),(2.74,1.253,.068))
        k.box(cream,(0,.28,2.211),(2.742,1.215,.072))
        k.box(teal,(0,-.327,1.92),(2.57,.066,.446))
        for i in range(23):
            k.box(mat if i%3 else gilt,((i-11)*.108,-.376,1.917),(.081,.054,.359))
        for sign in (-1,1):
            k.box(brass,(1.284*sign,-.36,1.899),(.064,.089,.439))
        k.done("Fluted counter",loc=(x,0,0),bevel=.012)
        tree(3.65*side,-1.113,1.632,.831,None,True)
        tree(4.361*side,-.713,1.628,1.56)
    k = Kit()
    for i in range(2):
        k.rod(gilt,(0,-.73,1.636+i*.071),(0,-.73,1.701+i*.071),.189-.061*i,n=46)
    k.ring(brass,(0,-.73,1.789),.092,.026)
    k.done("Pivot socket",bevel=.006)


def fan():
    """Paper fan built from individual rigid leaves, each on the same transverse pin."""
    k = Kit()
    for i in range(3):
        w = 5.69-i*.183
        path = [(x,4.515,z) for x,z in arc(0,1.55,w,w*.794,0,pi,102)]
        k.path(cream if i!=1 else brass,path,.066 if i!=1 else .037,12)
    k.done("Vault • curved beam")
    for j in range(-8,9):
        k = Kit()
        span = pi/17
        def pt(radius,a):
            return radius*sin(a),radius*cos(a)
        outer = 4.56
        for lo,hi,m in ((.152,2.663,teal),(2.663,3.845,verdigris if j%2 else lake),
                        (3.845,4.42,cream if j%2 else linen),(4.42,outer,gilt)):
            outline = [pt(lo,-span*.52),pt(lo,span*.52)]
            outline += [pt(hi,a) for a in np.linspace(span*.52,-span*.52,9)]
            k.card(m,outline,0,.027)
        strip(k,pt(.089,span*.481),pt(4.52,span*.481),gilt,.035,-.025,.022)
        strip(k,pt(2.891,0),pt(4.17,0),cream,.028,-.024,.017)
        for z,d,m in ((3.918,.124,teal),(3.918,.079,bulb),(4.233,.034,brass),(3.501,.066,gilt)):
            k.disk(m,(0,-.046,z),d,.026,24)
        panel = k.done("Sunburst • fan leaf",loc=(0,5.172-abs(j)*.058,1.55),bevel=.003,segs=1)
        for f in range(97,135):
            panel.rotation_euler.y = j*span*(.116+.884*unfold(f,96,27))
            key(panel,f,"rotation_euler")
    k = Kit()
    for i in range(17):
        x = (i-8)*.464
        z = 1.97+.071*x*x
        k.rod(brass,(x,4.478,z),(x,4.478,4.33),.012)
        k.ball(bulb,(x,4.478,z),.079)
    k.done("Gallery • pendant lights")


def storefront(side):
    left = side<0
    m = berry if left else yellow
    stripe = ivory if left else ink
    x = 1.932*side
    page = add("KFC • frontage" if left else "McDonald's • frontage",loc=(x,1.683,2.443))
    fold(page,97 if left else 103,20,-86)
    k = Kit()
    k.card(ink,rect(0,1.322,3.164,2.671,.148),0,.089,linen)
    k.card(teal,rect(0,1.281,3.039,2.568,.125),-.066,.061)
    k.card(cream,rect(0,1.558,2.829,.879,.083),-.114,.048)
    # Printed menus and little brass pendant lamps.
    for i in range(5):
        q = (i-2)*.536
        k.card(m if i in (0,4) else ivory,rect(q,1.538,.493,.641,.033),-.143,.036)
        k.disk(cream if i in (0,4) else m,(q,-.176,1.649),.159,.045,21)
        for j in range(3):
            k.box(stripe if i in (0,4) else ink,(q,-.173,1.439-.067*j),(.311-j*.055,.025,.024))
    for sign in (-1,1):
        k.box(brass,(sign*1.439,-.13,1.313),(.094,.114,2.31))
        k.box(gilt,(sign*1.384,-.19,1.128),(.021,.051,1.848))
        k.rod(gilt,(sign*1.227,-.22,1.938),(sign*1.227,-.22,1.613),.012)
        k.rod(m,(sign*1.227,-.22,1.5),(sign*1.227,-.22,1.628),.131,.066,n=24)
        k.ball(bulb,(sign*1.227,-.22,1.503),.087)
    k.card(gilt,rect(0,2.346,3.103,.687,.126),-.147,.098)
    k.card(m,rect(0,2.346,3.025,.614,.101),-.201,.072)
    k.box(cream,(0,-.263,1.96),(3.045,.242,.072))
    k.box(gilt,(0,-.353,1.91),(3.042,.054,.035))
    for i in range(11):
        k.ball(bulb,((i-5)*.253,-.366,1.926),.033,10)
    if left:
        for s in (-1,1):
            for i in range(3):
                k.box(ivory,(s*(.811+.188*i),-.248,2.346),(.082,.027,.609))
        legend("KFC",(0,-.264,2.343),.63,ivory,page,.97,1.13,.012)
    else:
        legend("McDonald's",(0,-.266,2.356),.445,ink,page,.92,1.071,.013)
        for s in (-1,1):
            k.disk(gilt,(s*1.306,-.259,2.346),.103,.037)
            k.disk(cream,(s*1.306,-.29,2.346),.071,.021)
    k.done("Trim • fascia and menu cards",page,bevel=.006)
    bind("KFC" if left else "McDonalds",page,(0,-.307,2.346))


def gallery():
    group("04  |  Wroclavia • paper theatre",97,240)
    sky("Skylight",13,"ffdf98","88beba",1.3,7.1,1.63)
    light("Skylight • pearl", (-2,-2,7.6),"fff3d7",408,4.8,(0,.5,2.7),True)
    light("Footlights", (-1,-4,2.2),"ffe8ba",103,6.2,(0,1,2.5))
    light("Vault • edge", (1.1,3.459,5.3),"ffcc75",445,4.1,(0,.3,2.7),True)
    light("Card glint",(-4.2,-.01,4),"b2e3ff",96,1.2,(0,-.26,2.1))
    gallery_walls()
    fan()
    storefront(-1)
    storefront(1)
    group("05  |  Trolley • two meals and one pin",97,240)
    meal(-1)
    meal(1)
    rivet()
    for f in range(97,241):
        x = pose(f,(97,-4.874,.041),(135,-1.61,.121),(164,1.436,.082),
                 (195,2.283,-.014),(216,1.491,-.074),(240,.246,-.023))
        y = pose(f,(97,-10.47,.024),(134,-8.728,.032),(169,-7.99,.023),
                 (196,-5.23,.177),(218,-3.335,.07),(240,-1.27,.069))
        z = pose(f,(97,5.017,-.037),(135,3.56,-.019),(161,3.75,.041),
                 (197,7.512,.067),(218,7.348,-.068),(240,5.538,-.037))
        aim_y = pose(f,(97,.884,-.009),(138,.187,-.015),(173,-.104,-.01),
                     (208,-.251,-.011),(223,-.577,-.019),(240,-.73,0))
        aim_z = pose(f,(97,2.656,.007),(127,3.182,.011),(152,3.278,.003),
                     (168,3.445,.01),(176,3.391,-.042),
                     (191,2.588,-.012),(215,2.563,.01),(226,2.916,.031),(240,3.571,.019))
        aim_x = pose(f,(97,.094,0),(151,.029,-.003),(197,-.124,.0025),(240,0,0))
        mm = pose(f,(97,42,.104),(137,40.1,-.019),(166,40,0),(195,51,.69),
                  (218,58,.22),(240,63,.17))
        aperture = pose(f,(97,.826,0),(152,.57,0),(193,.912,.018),
                        (224,1.81,.045),(240,2.751,.039))
        focus_y = pose(f,(97,.223,-.02),(137,-.485,-.011),(171,-.62,0),
                       (195,-.026,.008),(213,-.16,-.018),(234,-.73,0))
        view(f,(x,y,z),(aim_x,aim_y,aim_z),mm,aperture,0,(0,focus_y,aim_z))



# The winding axis follows a horizontal run into a circular crest. All distances
# along the hill are arc lengths. The end of the tape remains fixed to the core.
CORE, GAUGE, END = .287, .052, 26.
HILL, BEND = 16.75, 14.2


def landscape(s):
    v = np.maximum(s-BEND,0.)/HILL
    return np.minimum(s,BEND)+HILL*np.sin(v), HILL*(np.cos(v)-1.), -v


def paid_out(f):
    return pose(f,(241,0,.236),(258,6.516,.522),(274,15.574,.654),(288,25.755,.742))


def spool_radius(length):
    # Area of the remaining strip = annulus area.
    return np.sqrt(CORE**2 + GAUGE*np.maximum(END-length,0.)/pi)


def road_keys():
    k = ribbon(-6,160,True)
    # Weld the cut stock and split the widest strips across the bend.
    verts, faces, index, mats = [],[],{},[]
    def get(p):
        h = tuple(round(v,7) for v in p)
        if h not in index:
            index[h] = len(verts)
            verts.append(p)
        return index[h]
    for face, mi in zip(k.f,k.mi):
        q = [np.array(k.v[j]) for j in face]
        delta = max(p[1] for p in q)-min(p[1] for p in q)
        if delta > .082:
            if abs(q[1][1]-q[0][1]) < .001:
                q = q[1:]+q[:1]
            steps = int(delta/.065)+1
            for i in range(steps):
                u, v = i/steps,(i+1)/steps
                pts = [(1-u)*q[0]+u*q[1],(1-v)*q[0]+v*q[1],
                       (1-v)*q[3]+v*q[2],(1-u)*q[3]+u*q[2]]
                faces.append(tuple(get(p) for p in pts))
                mats.append(mi)
        else:
            faces.append(tuple(get(p) for p in q))
            mats.append(mi)
    k.v,k.f,k.mi = verts,faces,mats
    coords = np.asarray(verts)
    x,s,h = coords.T
    def bend(p):
        cy,cz,a = landscape(np.minimum(p,s))
        phi = tau*(spool_radius(p)-spool_radius(np.maximum(s,p)))/GAUGE
        radius = spool_radius(np.maximum(s,p))
        u = (radius-h)*np.sin(phi)
        v = .023+spool_radius(p)-(radius-h)*np.cos(phi)
        return np.stack((x,cy+u*np.cos(a)-v*np.sin(a),cz+u*np.sin(a)+v*np.cos(a)),axis=-1)
    k.v = bend(0)
    stock = k.done("Ribbon • curved road")
    stock["width"] = W
    stock["pitch"] = PITCH
    stock["core"] = CORE
    stock["effective_thickness"] = GAUGE
    stock.shape_key_add(name="Wound")
    k = Kit()
    k.rod(kraft,(-1.606,0,0),(1.606,0,0),CORE-.017,n=80)
    for sign in (-1,1):
        def disk(m, start, stop, rad):
            k.rod(m,(sign*start,0,0),(sign*stop,0,0),rad,n=68)
        disk(ruby,1.6,1.638,.272)
        disk(brass,1.637,1.652,.198)
        disk(gilt,1.651,1.667,.157)
        disk(ink,1.666,1.671,.133)
        disk(brass,1.669,1.713,.057)
        k.ring(gilt,(sign*1.673,0,0),.106,.009,axis=0,n=56)
        k.ball(gilt,(sign*1.713,0,0),(.018,.054,.054))
        for j in range(8):
            a = tau*j/8
            k.ball(gilt,(sign*1.638,.233*cos(a),.233*sin(a)),.013,n=9,steps=5)
    axle = k.done("Rolling brass spindle",bevel=.004)
    bind("axle",axle,(-1.714,0,0))
    for f in range(241,289):
        p = paid_out(f)
        cy,cz,ang = landscape(p)
        height = .023+spool_radius(p)
        axle.location = (0,cy-height*sin(ang),cz+height*cos(ang))
        axle.rotation_euler.x = ang+tau*(spool_radius(p)-CORE)/GAUGE
        key(axle,f,"location","rotation_euler")
        if f>241:
            shape = stock.shape_key_add(name=f"Arc length {p:.3f}",from_mix=False)
            shape.data.foreach_set("co",bend(p).astype("f").ravel())
            for ff in (f-1,f,f+1):
                shape.value = float(f==ff)
                key(shape,ff,"value")


def palm(x,y,z,size,yaw):
    k = Kit()
    nodes = [(x1,0,h) for x1,h in ((0,0),(.105,.44),(.111,.78),(.067,1.16),(-.084,1.51))]
    for i,(a,b) in enumerate(zip(nodes,nodes[1:])):
        k.rod(kraft,a,b,.081-.008*i,.078-.008*i,8)
        k.rod(oxide,a,Vector(a).lerp(Vector(b),.11),.088-.008*i,.082-.008*i,8)
    for i in range(9):
        a = i*tau/9
        r = rng.uniform(.655,1.16)
        b = .33 if i%2 else .56
        def point(t,width):
            return (-.084+t*r*cos(a)-width*sin(a),t*r*sin(a)+width*cos(a),
                    1.51+1.732*t*b-t*t*(2.16*b+.088)-abs(width)*.69)
        for j in range(10):
            t,u = j*.1,(j+1)*.1
            strip_end = u-.032 if j%3==1 else u
            for sign in (-1,1):
                w = .133*sign*sin(t*pi)**.64
                v = .133*sign*sin(u*pi)**.64
                if j%3==2:
                    w *= .51
                corners = [point(t,0),point(u,0),point(strip_end,v),point(t,w)]
                if j==0:
                    corners.pop()
                if j==9:
                    corners.pop(2)
                k.sweep([[(x1,y1,z1+h) for x1,y1,z1 in corners] for h in (-.008,.008)],
                        leaf if sign>0 else jade)
    for i in range(3):
        k.ball(medlar,(-.121+.079*i,-.076,1.46+.017*(i%2)),.075,11)
    ob = k.done("Palm • folded fronds",loc=(x,y,z))
    ob.scale = (size,)*3
    ob.rotation_euler.z = yaw


def shore():
    horizon = sky("Pacific haze",103,"ffd2a2","50b1d2",0,32,1.07)
    ramp = next(node for node in horizon.data.materials[0].node_tree.nodes
                if node.type == "VALTORGB").color_ramp
    for height, color in ((7,"ffdfb5"),(15,"9dd9df")):
        ramp.elements.new(.30+height*.4/32).color = (*rgb(color),1)
    light("Trades • sunset", (3.84,9.238,1.835),"ffdb9e",6.2,radians(3.55),sun=True,shadow=True)
    light("Trades • fill", (-2,-5,7),"bde3ff",1.43,.35,sun=True)
    k = Kit()
    k.disk(finish("Apricot sun","ffcc86",emit=19),(38.188,100,18.886),3.79,.09,84)
    k.done("Sun above the headland")
    ocean = finish("Foil • ocean","19c1b8",18,.29,.12,.17)
    foam = finish("Foil • foam","bce5dc",32,.31,.24,.14)
    hill = finish("Sea cliffs","617832",68)
    shadow = finish("Sea cliffs • shade","386835",68)
    sand = finish("Sugar sand","ecc57e",76)
    k = Kit()
    k.box(ocean,(0,45,-6.819),(187,115,.22))
    for _ in range(334):
        x,y = rng.uniform(-22,32),rng.uniform(24,79)
        k.box(foam,(x,y,-6.681),(rng.uniform(.154,1.85),rng.uniform(.066,.25),.012),rng.uniform(-.069,.069))
    k.done("Far water")
    for sign in (-1,1):
        k = Kit()
        for i in range(4):
            span = (7.5+3*i) if sign<0 else (10.+i*2)
            points = [(-span,-7.), (span,-7.)]
            for j in range(18):
                u = 1-2*j/17
                points.append((u*span,-6.8+(.4+i*.23+rng.uniform(-.19,.2))*(1-abs(u)**1.24)*6.4))
            k.card([shadow,jade,lake,verdigris][i],[(u+sign*(18+i*9),z) for u,z in points],38+i*9,.19)
        k.done("Distant capes")
    k = Kit()
    for j in range(-40,145):
        ya,za,_ = landscape(j*.2)
        yb,zb,_ = landscape((j+1)*.2)
        for i,(a,b,m) in enumerate(((-15,-2.096,hill),(-2.096,-1.867,sand),
                       (-1.867,1.867,kraft),(1.867,2.096,sand),(2.096,15,hill))):
            k.sweep([[(x,ya,za-.341),(x,yb,zb-.341),(x,yb,zb),(x,ya,za)] for x in (a,b)],m)
    k.done("Hill • roadbed")
    for sign in (-1,1):
        for j in range(8):
            y = -1.79+j*2.76+sign*.581
            yn,zn,_ = landscape(y)
            x = sign*rng.uniform(2.744,4.434)
            palm(x,yn,zn-.025,rng.uniform(1.068,2.165),rng.random()*tau)
            k = Kit()
            for i in range(16):
                rad = rng.uniform(.117,.336)
                x = rng.uniform(2.25,5.82)*sign
                k.ball(rng.choice((jade,hill,leaf,shadow)),(x,yn+rng.uniform(-.84,.84),zn+.081),
                       (rad,rad,.46*rad),9,6)
            k.done("Shrubs")
    for x,y,z,s in ((-11,42,4,3.15),(13,53,6,2.86),(19,61,4.45,1.44),(-7,62,8.95,2.85)):
        cloud(x,y,z,s)


def road():
    group("06  |  The rolling road",241,288)
    light("Spindle • window",(-4,-4,4),"ffeabd",261.,3.3,(0,2,.42))
    light("Spindle • stripe light", (-2,4,5),"fff4d5",154.,2.1,(0,2,1))
    shore()
    road_keys()
    for f in range(241,289):
        p = paid_out(f)
        cy,cz,ang = landscape(p)
        cz += .023+spool_radius(p)
        x = pose(f,(241,-2.739,-.146),(251,-3.719,0),(268,-.376,.123),(288,.001,-.002))
        y = pose(f,(241,-.08,-.047),(251,-.986,0),(267,3.66,.309),(288,8.455,.152))
        z = pose(f,(241,.814,.017),(254,2.851,.174),(262,3.569,0),(288,.51,-.006))
        aim_x = pose(f,(241,-1.645,.028),(255,-.32,.094),(268,.053,0),(288,.001,0))
        aim_y = pose(f,(241,0,.236),(254,4.439,.453),(271,13.484,.504),(288,19.5,.195))
        aim_z = pose(f,(241,spool_radius(0)+.022,-.004),(257,.564,-.006),
                     (270,.287,0),(288,.063,-.001))
        mm = pose(f,(241,53,-.688),(259,33.2,-.22),(288,35,.012))
        ap = pose(f,(241,1.418,-.018),(257,.461,-.014),(268,.637,.032),(288,2.375,.071))
        focus = Vector((aim_x,aim_y,aim_z))
        eye = Vector((x,y,z))
        focus = focus.lerp(eye+(focus-eye).normalized()*4.84,ease(f,271,288))
        view(f,(x,y,z),(aim_x,aim_y,aim_z),mm,ap,0,focus)


def finish_shot():
    for c, (start, stop) in groups.items():
        for ob in c.objects:
            if ob.type == "EMPTY":
                continue
            for attr in ("hide_render", "hide_viewport"):
                if start != 1:
                    setattr(ob,attr,True)
                    key(ob,start-1,attr)
                    setattr(ob,attr,False)
                    key(ob,start,attr)
                if stop != 288:
                    setattr(ob,attr,False)
                    key(ob,stop,attr)
                    setattr(ob,attr,True)
                    key(ob,stop+1,attr)
    for f in (96,97,240,241):
        for t, v in ((f-1,.25),(f,0.),(f+1,.25)):
            if t not in (96,97,240,241) or t==f:
                r.motion_blur_shutter = v
                key(r,t,"motion_blur_shutter")
    for f, name in ((1,"Receipt"),(25,"The square"),(49,"Belfry"),(71,"Streetcar"),
                    (97,"Gallery"),(121,"Meals"),(174,"Fold"),(207,"Align"),
                    (228,"One pin"),(241,"Roll"),(280,"Pacific")):
        scene.timeline_markers.new(name,frame=f)
    if args.preview:
        r.resolution_percentage = args.scale
        ee.taa_render_samples = args.samples
        for f in args.preview:
            assert 1 <= f <= 288
            scene.frame_set(f)
            r.filepath = str(work/f"preview_{f:03}.png")
            bpy.ops.render.render(write_still=True)
    else:
        labels = []
        for f in range(1,289):
            scene.frame_set(f)
            coordinates = {}
            for name,(ob,p,a,b) in bindings.items():
                if a<=f<=b:
                    x,y,z = world_to_camera_view(scene,camera,ob.matrix_world@p)
                    if z>0:
                        coordinates[name] = [round(x*3840,2),round((1-y)*2160,2)]
            labels.append(coordinates)
        (work/"labels.json").write_text(json.dumps(labels,ensure_ascii=False),encoding="utf-8")
        scene.frame_set(1)
        for screen in bpy.data.screens:
            for area in screen.areas:
                for space in area.spaces:
                    if space.type == "FILE_BROWSER" and space.params:
                        space.params.directory = b" "*256
                        space.params.directory = b"//"
                    if space.type == "VIEW_3D":
                        space.region_3d.view_perspective = "CAMERA"
                        space.overlay.show_overlays = False
                        space.shading.color_type = "MATERIAL"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(work/"shot.blend"),compress=True)


if active(1,96):
    town()
if active(97,240):
    gallery()
if active(241,288):
    road()
finish_shot()
