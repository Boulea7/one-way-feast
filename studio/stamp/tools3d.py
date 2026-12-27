"""Small studio helpers for turned brass, enamel hardware and cast lettering."""
from math import cos, pi, sin, tau

import bpy
from mathutils import Euler, Vector

TOP = (0, 0, 0)
FRONT = (pi/2, 0, 0)
AXLE = (0, pi/2, 0)


def layer(name):
    global collection
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def part(name, pos=TOP, rot=TOP, parent=None, data=None):
    ob = bpy.data.objects.new(name, data)
    collection.objects.link(ob)
    ob.parent = parent
    ob.location, ob.rotation_euler = pos, rot
    if data is None:
        ob.empty_display_size = .07
    return ob


def mesh(name, mat, verts, faces, pos=TOP, rot=TOP, parent=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if mat:
        data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(faces))
    return part(name, pos, rot, parent, data)


def rgb(code):
    def linear(x):
        s = x / 255
        return s / 12.92 if s <= .04045 else ((s+.055)/1.055)**2.4
    return tuple(linear(x) for x in bytes.fromhex(code)) + (1,)


def node(nt, kind, x, y):
    item = nt.nodes.new("ShaderNode" + kind)
    item.location = x, y
    return item


def noise(nt, x, y, scale, detail, ratio=None):
    point = node(nt, "TexCoord", x-410, y)
    uv = point.outputs["Object"]
    if ratio:
        squash = node(nt, "VectorMath", x-205, y)
        squash.operation = "MULTIPLY"
        squash.inputs[1].default_value = ratio
        nt.links.new(uv, squash.inputs[0])
        uv = squash.outputs[0]
    tex = node(nt, "TexNoise", x, y)
    nt.links.new(uv, tex.inputs["Vector"])
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Roughness"].default_value = .62
    return tex.outputs[0]


def principled(mat):
    return mat.node_tree.nodes["Principled BSDF"].inputs


def material(name, base, rough=.35, metal=0, coat=0, grain=0, light=0, ratio=None):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgb(base)
    nt = mat.node_tree
    shader = principled(mat)
    for key, value in {"Base Color": mat.diffuse_color, "Metallic": metal,
                       "Roughness": rough, "Coat Weight": coat, "Coat Roughness": .155,
                       "Emission Color": mat.diffuse_color, "Emission Strength": light}.items():
        shader[key].default_value = value
    if grain:
        texture = noise(nt, -690, -410, grain, 2.2, ratio)
        bump = node(nt, "Bump", -380, -350)
        bump.inputs["Distance"].default_value = .17 / grain
        bump.inputs["Strength"].default_value = .33 if rough > .5 else .19
        nt.links.new(texture, bump.inputs["Height"])
        nt.links.new(bump.outputs[0], shader["Normal"])
    return mat


def profile(name, mat, pos, depth, bevel, contour, rot=TOP, parent=None, steps=4):
    """Flat blanks with a separately specified rim radius on both faces."""
    b = min(bevel, .495*depth)
    if not b:
        steps = 0
    vertices, faces = [], []
    for s in (-1, 1):
        for i in range(steps+1):
            a = (i if s > 0 else steps-i)*pi*.5/max(steps, 1)
            z = s*(.5*depth - b*(1-sin(a)))
            ring = contour(b*(1-cos(a)))
            n, k = len(ring), len(vertices)
            vertices.extend((x, y, z) for x, y in ring)
            if k:
                for j in range(n):
                    p, q = k+j, k+(j+1) % n
                    faces.append((p-n, q-n, q, p))
    faces.extend([tuple(reversed(range(n))), tuple(range(k, k+n))])
    ob = mesh(name, mat, vertices, faces, pos, rot, parent, True)
    ob.data.polygons[-2].use_smooth = ob.data.polygons[-1].use_smooth = False
    return ob


def rounded(w, h, radius, segments=9):
    r = min(radius, w*.499, h*.499)
    return [(sx*(w*.5-r) + r*cos(theta), sy*(h*.5-r) + r*sin(theta))
            for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for i in range(segments+1) for theta in [(j+i/segments)*pi/2]]


def plate(name, mat, pos, dims, radius=.05, bevel=.015, rot=TOP, parent=None):
    w, h, d = dims

    def contour(t):
        return rounded(w-2*t, h-2*t, max(.0003, radius-t), 10 if radius > .09 else 5)
    return profile(name, mat, pos, d, bevel, contour, rot, parent)


def disc(name, mat, pos, radius, d, bevel=.012, rot=TOP, parent=None, segments=0, teeth=0):
    n = 4*teeth if teeth else segments or (96 if radius > .5 else 48 if radius > .085 else 28)

    def contour(t):
        return [(r*cos(i*tau/n), r*sin(i*tau/n)) for i in range(n)
                for r in [radius-t-(min(.03, radius*.045) if teeth and i % 4 < 2 else 0)]]
    return profile(name, mat, pos, d, bevel, contour, rot, parent, steps=3 if radius < .2 else 5)


def turned(name, mat, pos, points, rot=TOP, parent=None, segments=80):
    """Turn an outline (radius, axial offset) around a shaft."""
    verts = [(r*cos(i*tau/segments), r*sin(i*tau/segments), z)
             for r, z in points for i in range(segments)]
    faces = [(j+i, j+(i+1) % segments, j+(i+1) % segments+segments, j+i+segments)
             for j in range(0, len(verts)-segments, segments) for i in range(segments)]
    return mesh(name, mat, verts, faces, pos, rot, parent, smooth=True)


def torus(name, mat, pos, radius, tube, rot=TOP, parent=None, segments=80):
    shape = [(radius+tube*cos(i*tau/10), tube*sin(i*tau/10)) for i in range(11)]
    return turned(name, mat, pos, shape, rot, parent, segments)


def wire(name, mat, points, size, parent=None, closed=False, pos=TOP, rot=TOP, sides=3):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth, data.bevel_resolution = size, sides
    data.use_fill_caps = True
    line = data.splines.new("POLY")
    line.points.add(len(points)-1)
    line.points.foreach_set("co", [a for point in points for a in (*point, 1)])
    line.use_cyclic_u = closed
    data.materials.append(mat)
    return part(name, pos, rot, parent, data)


def ball(name, mat, pos, dims, parent=None, rot=TOP, segments=22):
    coords = [(dims[0]*sin(j*pi/12)*cos(k*tau/segments),
               dims[1]*sin(j*pi/12)*sin(k*tau/segments), -dims[2]*cos(j*pi/12))
              for j in range(13) for k in range(segments)]
    faces = [(k+j, n+j, n+j+segments, k+j+segments)
             for j in range(0, 12*segments, segments)
             for k in range(segments) for n in [(k+1)%segments]]
    return mesh(name, mat, coords, faces, pos, rot, parent, True)


def text(body, mat, font, pos, w, h, parent=None, rot=FRONT, relief=.008, bevel=.004):
    """Use the open typeface to make one piece of solid cast type, then discard font data."""
    curve = bpy.data.curves.new(body, "FONT")
    curve.font = font
    curve.body = body
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.resolution_u = 12
    curve.extrude = .7*relief/h
    curve.bevel_depth = .7*bevel/h
    curve.bevel_resolution = 2
    curve.materials.append(mat)
    temp = part("Outline", data=curve)
    evaluated = temp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = bpy.data.meshes.new_from_object(evaluated)
    bpy.data.objects.remove(temp, do_unlink=True)
    lo = Vector([min(v.co[i] for v in data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in data.vertices) for i in range(3)])
    centre = .5*(hi+lo)
    for v in data.vertices:
        v.co -= centre
    result = part(body, pos, rot, parent, data)
    result.scale = (w/(hi.x-lo.x), h/(hi.y-lo.y), h/(hi.y-lo.y))
    return result


def screw(mat, shade, pos, size, angle=0, parent=None, rot=TOP):
    a = Euler(rot).to_matrix()
    for r, z, d, finish in ((1.155, 0, .29, shade), (1, .15, .41, mat)):
        disc("Countersunk screw", finish, Vector(pos)+a@Vector((0, 0, size*z)),
             size*r, size*d, size*.185, rot, parent)
    slot = (a @ Euler((0, 0, angle)).to_matrix()).to_euler()
    plate("Screw slot", shade, Vector(pos)+a@Vector((0, 0, size*.36)),
          (size*1.38, size*.22, size*.046), .11*size, .015*size, slot, parent)


def area(name, pos, target, power, dims, color, shadow=True):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.energy, data.size, data.size_y = power, *dims
    data.color, data.use_shadow = color, shadow
    rot = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return part(name, pos, rot, data=data)
