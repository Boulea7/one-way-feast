"""Tabletop profiles shared with the railway signal box, in Blender scene units."""
from math import pi, tau, cos, sin
import bpy
from mathutils import Vector

scene = bpy.context.scene
front, side = (pi / 2, 0, 0), (0, pi / 2, 0)


def group(title):
    global layer
    col = layer = bpy.data.collections.new(title)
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
