"""Build a self-contained globe in a fresh, isolated Blender process."""
import argparse
import csv
import hashlib
from math import ceil, cos, pi, radians, sin
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('work', type=Path)
parser.add_argument('--maps', type=Path, help='Directory containing atlas.png and shelf.raw')
parser.add_argument('--format', choices=['1080p', '4k'], default='1080p')
parser.add_argument('--data', type=Path, default=Path('data'))
parser.add_argument('--preview', action='store_true', help='Only build the physical map')
parser.add_argument('--brand', choices=('mcd','kfc','both'), default='both')
parser.add_argument('--name', default='one-way-feast.blend')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
work = args.work.resolve()
maps = args.maps.resolve() if args.maps else work
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Build only from a fresh background Blender process with --factory-startup.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'One Way Feast | orbital atlas'
scene.render.engine = 'BLENDER_EEVEE'
scene.render.compositor_device = 'GPU'
scene.render.resolution_x, scene.render.resolution_y = (3840, 2160) if args.format == '4k' else (1920, 1080)
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = 32
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 288
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = '//frames/atlas_'
scene.render.use_stamp_filename = False
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('Midnight')
scene.world.color = (.001, .002, .005)

def add(name, data=None, parent=None):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.parent = parent
    return ob

def mesh(name, verts, faces, parent, mat):
    geo = bpy.data.meshes.new(name)
    geo.from_pydata(verts, [], faces)
    geo.update()
    ob = add(name, geo, parent)
    ob.data.materials.append(mat)
    return ob

def shader(name, color, power=1.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    tree = mat.node_tree
    tree.nodes.clear()
    em = tree.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = power
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    out.location = (260, 0)
    tree.links.new(em.outputs[0], out.inputs[0])
    return mat, tree, em

def node(tree, name, xy):
    n = tree.nodes.new('ShaderNode' + name)
    n.location = xy
    return n

def ramp(tree, socket, xy, keys):
    n = node(tree, 'ValToRGB', xy)
    tree.links.new(socket, n.inputs[0])
    cr = n.color_ramp
    cr.elements.remove(cr.elements[1])
    for i, (pos, rgb) in enumerate(keys):
        e = cr.elements.new(pos) if i else cr.elements[0]
        e.position = pos
        e.color = (*rgb, 1)
    return n.outputs[0]

def mix(tree, op, a, b, xy):
    n = node(tree, 'MixRGB', xy)
    n.blend_type = op
    n.inputs[0].default_value = 1
    tree.links.new(a, n.inputs[1])
    tree.links.new(b, n.inputs[2])
    return n.outputs[0]

def xyz(lat, lon):
    a, b = radians(lat), radians(lon)
    return Vector((cos(a)*sin(b), -cos(a)*cos(b), sin(a)))

camera = add('01 | portrait lens', bpy.data.cameras.new('Orbital camera'))
camera.data.type = 'ORTHO'
camera.rotation_euler.x = pi / 2
scene.camera = camera
roll = add('02 | camera bank')
tilt = add('03 | north tilt', parent=roll)
globe = add('04 | longitude', parent=tilt)
for f, lon, lat, angle, width, x, z in [
    (1, -104, 29, -14, 2.37, -.29, .19),
    (82, -59, 34, -10, 3.14, -.54, .08),
    (180, 20, 32, -5, 4.16, -.72, 0),
    (288, 117, 24, 5, 4.08, -.68, -.01),
]:
    globe.rotation_euler.z = radians(-lon)
    tilt.rotation_euler.x = radians(lat)
    roll.rotation_euler.y = radians(angle)
    for obj in [globe, tilt, roll]:
        obj.keyframe_insert('rotation_euler', frame=f)
    camera.data.ortho_scale = width
    camera.data.keyframe_insert('ortho_scale', frame=f)
    camera.location = (x, -6, z)
    camera.keyframe_insert('location', frame=f)

mat, t, em = shader('Relief | ocean, jade, ice', (.04, .15, .21))
tex = node(t, 'TexImage', (-1100, 380))
atlas = (maps / 'atlas.png').read_bytes()
tex.image = bpy.data.images.new('atlas.png', width=1, height=1)
tex.image.source = 'FILE'
tex.image.filepath = '//atlas.png'
tex.image.pack(data=atlas, data_len=len(atlas))
scene['atlas_sha256'] = hashlib.sha256(atlas).hexdigest()
normal = node(t, 'NewGeometry', (-1110, 35))
dot = node(t, 'VectorMath', (-880, 0))
dot.operation = 'DOT_PRODUCT'
dot.inputs[1].default_value = (-.58, -.47, .66)
t.links.new(normal.outputs['Normal'], dot.inputs[0])
light = node(t, 'Math', (-670, 0))
light.operation = 'MULTIPLY_ADD'
t.links.new(dot.outputs['Value'], light.inputs[0])
light.inputs[1].default_value = .89
light.inputs[2].default_value = .39
light.use_clamp = True
# Indirect skylight keeps coastlines visible along the night-side limb.
fill = node(t, 'Math', (-490, 0))
fill.operation = 'MAXIMUM'
t.links.new(light.outputs[0], fill.inputs[0])
fill.inputs[1].default_value = .085
lit = mix(t, 'MULTIPLY', tex.outputs[0], fill.outputs[0], (-425, 235))
facing = node(t, 'LayerWeight', (-850, -270))
rim = ramp(t, facing.outputs['Facing'], (-590, -245), [
    (0, (0,0,0)), (.54, (.001,.003,.006)), (.8, (.004,.026,.047)),
    (.935, (.031,.22,.35)), (.99, (.46,1.5,2)), (1, (1.75,3.3,4.1))])
t.links.new(mix(t, 'ADD', lit, rim, (-210, 100)), em.inputs[0])
nx, ny = 1024, 512
shelf = (maps / 'shelf.raw').read_bytes()
scene['shelf_sha256'] = hashlib.sha256(shelf).hexdigest()
assert len(shelf) == nx * (ny + 1)
verts = []
for j in range(ny+1):
    for i in range(nx+1):
        fraction = shelf[(ny - j) * nx + i % nx] / 255
        verts.append(xyz(j*180/ny - 90, i*360/nx - 180) * (1 + .0013 * fraction))
faces = [(k,k+1,k+nx+2,k+nx+1) for j in range(ny) for i in range(nx) for k in [j*(nx+1)+i]]
earth = mesh('05 | Natural Earth • 1:10m', verts, faces, globe, mat)
geo = earth.data
uv = geo.uv_layers.new()
for p in geo.polygons:
    p.use_smooth = True
for loop in geo.loops:
    j, i = divmod(loop.vertex_index, nx+1)
    uv.data[loop.index].uv = (i/nx, j/ny)

# The halo sits behind the sphere, away from the route geometry.
mat, t, em = shader('Sky | blue scatter', (.001, .002, .005))
pos = node(t, 'NewGeometry', (-1010, 0))
dist = node(t, 'VectorMath', (-775, 0))
dist.operation = 'DISTANCE'
dist.inputs[1].default_value = (0, 1.9, 0)
t.links.new(pos.outputs['Position'], dist.inputs[0])
scale = node(t, 'Math', (-565, 0))
scale.operation = 'MULTIPLY'
scale.inputs[1].default_value = .5
t.links.new(dist.outputs['Value'], scale.inputs[0])
halo = ramp(t, scale.outputs[0], (-335, 0), [
    (.499, (.089,.68,1.12)), (.502, (.035,.263,.43)), (.513, (.006,.05,.093)),
    (.55, (.003,.018,.039)), (.64, (.0018,.006,.014)), (.9, (.001,.002,.005))])
t.links.new(halo, em.inputs[0])
mesh('06 | scatter', [(-4,1.9,-3),(4,1.9,-3),(4,1.9,3),(-4,1.9,3)], [(0,1,2,3)], None, mat)

rng = random.Random(218)
verts, faces = [], []
for i in range(2150):
    x, z = rng.uniform(-3.2, 2.1), rng.uniform(-1.5, 1.5)
    r = rng.uniform(.00032,.00108) * (1.8 if i%27 == 0 else 1)
    k = len(verts)
    verts.extend([(x+r*cos(j*pi/3),1.5,z+r*sin(j*pi/3)) for j in range(6)])
    faces.append(tuple(range(k,k+6)))
mesh('07 | dust', verts, faces, None, shader('Silver dust', (.34, .52, .66))[0])

if not args.preview:
    with (args.data/'stores.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    points = {r['id']: xyz(float(r['lat']), float(r['lon'])) for r in rows}
    assert len(points) == len(rows)
    order = args.data / 'routes' / f'{args.brand}.csv'
    with order.open(encoding='utf-8-sig') as f:
        records = list(csv.DictReader(f))
    assert all(int(r['seq']) == i for i, r in enumerate(records, 1))
    ids = [r['id'] for r in records]
    brand_for = {r['id']: r['brand'] for r in rows}
    selected = {key for key, brand in brand_for.items() if args.brand in ('both', brand)}
    assert len(ids) == len(set(ids)) and set(ids) == selected
    assert {brand_for[k] for k in ids} <= {'mcd', 'kfc'}
    scene['order_sha256'] = hashlib.sha256(order.read_bytes()).hexdigest()
    scene['stores_sha256'] = hashlib.sha256((args.data/'stores.csv').read_bytes()).hexdigest()

    # One octahedron per ID. Collocated IDs intentionally share position.
    for brand, title, col in [('mcd', 'McDonald’s', (1, .44, .032)), ('kfc', 'KFC', (1, .04, .012))]:
        verts, faces = [], []
        for key in ids:
            if brand_for[key] != brand:
                continue
            center = points[key] * 1.003
            k = len(verts)
            for axis in [(1,0,0), (0,1,0), (0,0,1)]:
                off = Vector(axis) * .0021
                verts.extend([center+off, center-off])
            for a,b,c in [(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]:
                faces.append((a+k,b+k,c+k))
        if verts:
            ob = mesh(title + ' | locations', verts, faces, globe, shader(title + ' | sparks', col, 1.7)[0])
            ob['stores'] = len(verts)//6

    curve = bpy.data.curves.new('08 | open path', 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = .00046
    curve.bevel_resolution = 1
    coords = [(*(points[ids[0]]*1.003), 1)]
    widths = [1.]
    for a, b in zip(ids, ids[1:]):
        prev, v = points[a], points[b]
        # Arc height is an illustration. Direction follows the minor great circle.
        theta = prev.angle(v, 0.)
        count = max(1, ceil(theta * 115))
        for step in range(1, count+1):
            f = step / count
            # Blender linearly blends very close unit vectors. Restore unit length.
            direction = prev.slerp(v, f).normalized() if step != count else v
            altitude = min(.19, .22 * theta) * sin(pi*f)
            coords.append((*(direction*(1.003+altitude)),1))
            widths.append(min(1.7, 1 + theta * 4))
    spline = curve.splines.new('POLY')
    spline.points.add(len(coords)-1)
    spline.points.foreach_set('co', [v for point in coords for v in point])
    spline.points.foreach_set('radius', widths)
    route = add('08 | ' + args.brand + ' • arcs', curve, globe)
    route['segments'] = len(ids)-1
    route['first'] = ids[0]
    route['last'] = ids[-1]
    curve.materials.append(shader('Filament | pale amber', (1, .65, .32), .78)[0])

comp = bpy.data.node_groups.new('Lens | halation', 'CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-360, 0)
glare = comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value = 'Fog Glow'
glare.inputs['Size'].default_value = .42
glare.inputs['Threshold'].default_value = .67
glare.inputs['Strength'].default_value = .58
output = comp.nodes.new('NodeGroupOutput')
output.location = (300, 0)
comp.links.new(layers.outputs['Image'], glare.inputs['Image'])
comp.links.new(glare.outputs['Image'], output.inputs[0])
scene.frame_set(174)
for screen in bpy.data.screens:
    for area in screen.areas:
        # The factory Shading workspace remembers the local home directory.
        for space in area.spaces:
            if space.type == 'FILE_BROWSER' and space.params:
                space.params.directory = b' ' * 256
                space.params.directory = b'//'
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(work / args.name), compress=True)
