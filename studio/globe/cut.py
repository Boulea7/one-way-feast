"""Stage a four-second perspective insert using the open scene's real route."""
import argparse
from math import asin, atan, atan2, cos, hypot, radians, sin, sqrt
from pathlib import Path
import sys

import bpy
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('brand', choices=['kfc', 'mcd', 'both'])
parser.add_argument('output', type=Path)
parser.add_argument('--preview', type=int, choices=range(1, 97))
parser.add_argument('--start', type=int, default=1, choices=range(1, 97))
parser.add_argument('--end', type=int, default=96, choices=range(1, 97))
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
scene = bpy.context.scene
if not bpy.app.background or not bpy.data.filepath:
    raise RuntimeError('Open a generated scene in a background process.')
route, = [o for o in scene.objects if 'segments' in o]
if not args.preview:
    assert route.name == f'08 | {args.brand} • arcs'
else:
    # For framing tests only, the mixed scene can stand in for either brand.
    for marker in (o for o in scene.objects if 'stores' in o):
        marker.hide_render = args.brand != 'both' and marker.name.startswith('KFC') != (args.brand == 'kfc')
if args.start > args.end:
    parser.error('--start must not exceed --end')
scene.frame_start, scene.frame_end = args.start, args.end
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 25 if args.preview else 100
scene.eevee.taa_render_samples = 12 if args.preview else 32
scene.render.filepath = str(args.output.resolve() / 'shot_')
scene.render.use_stamp_filename = False
camera = scene.camera
roll, tilt, earth = (scene.objects[name] for name in ['02 | camera bank', '03 | north tilt', '04 | longitude'])
for item in [camera, camera.data, roll, tilt, earth]:
    item.animation_data_clear()
camera.data.type = 'PERSP'
camera.data.sensor_fit = 'HORIZONTAL'
camera.data.sensor_width = 36

# The atmosphere is projected onto a plane behind the globe. Its size follows
# the exact apparent radius of the unit sphere, including at a low orbit.
halo = scene.objects['06 | scatter']
halo.scale.x = halo.scale.z = 6
distance = next(n for n in halo.active_material.node_tree.nodes if n.type == 'MATH').inputs[1]
stars = scene.objects['07 | dust']
color = {'kfc': (1, .215, .11, 1), 'mcd': (1, .52, .105, 1), 'both': (1, .69, .30, 1)}
em = next(n for n in route.active_material.node_tree.nodes if n.type == 'EMISSION')
em.inputs['Color'].default_value = color[args.brand]
# Hold back the dense yellow corridor so the two-colour reveal peaks last.
em.inputs['Strength'].default_value = {'kfc': 1.63, 'mcd': .89, 'both': 1.45}[args.brand]
# At low altitude, leave space between neighbouring lights. Keep every
# octahedron centred on its store, including those sharing coordinates.
for marker in (o for o in scene.objects if 'stores' in o):
    coordinates = np.empty((marker['stores'], 6, 3), dtype=np.float32)
    marker.data.vertices.foreach_get('co', coordinates.ravel())
    centre = coordinates.mean(axis=1, keepdims=True)
    spark = next(n for n in marker.active_material.node_tree.nodes if n.type == 'EMISSION')
    spark.inputs['Strength'].default_value = {'kfc': 2.35, 'mcd': 1.04, 'both': 2.05}[args.brand]
    coordinates = centre + (coordinates - centre) * {'kfc': .74, 'mcd': .59, 'both': .83}[args.brand]
    marker.data.vertices.foreach_set('co', coordinates.ravel())
    marker.data.update()
route.data.bevel_depth *= {'kfc': .88, 'mcd': .68, 'both': .95}[args.brand]
relief = bpy.data.materials['Relief | ocean, jade, ice'].node_tree
sun = next(n for n in relief.nodes if n.type == 'VECT_MATH' and n.operation == 'DOT_PRODUCT')
sun.inputs[1].default_value = {
    'kfc': (-.66, -.29, .69),
    'mcd': (-.84, .40, -.36),
    'both': (-.48, -.26, .84),
}[args.brand]

# Track a geographic anchor at the given screen position, allowing the
# horizon to sweep through the shot without drifting away from the coast.
def boresight(lon, lat, bank, d, radius, left, height, x, y):
    px, py = (x-left-radius)/radius, ((.5-y)*9/16 + height)/radius
    offset = hypot(px, py)
    ray = atan(offset/sqrt(d*d-1))
    angle = asin(d*sin(ray)) - ray
    scale = sin(angle)/offset
    east = scale*(px*cos(bank) - py*sin(bank))
    north = scale*(px*sin(bank) + py*cos(bank))
    delta = asin(east/cos(lat))
    return lon-delta, atan2(sin(lat), cos(lat)*cos(delta)) - atan2(north, cos(angle))

# Target longitude and latitude, bank, distance from centre, screen radius
# (in frame widths), left limb, vertical lens shift, target x and y.
start, end = {
    'kfc': ((79, 15, 19, 2.06, .56, .425, .12, .68, .46), (108, 5, 41, 1.78, .65, .429, .048, .76, .51)),
    'mcd': ((-79, 34, -56, 1.52, .91, .427, -.15, .78, .55), (-71, 42, -27, 1.87, .66, .43, -.04, .75, .43)),
    'both': ((12, 42, 32, 1.71, .72, .425, .063, .76, .47), (6, 42, 15, 4.8, .244, .447, 0, .71, .45)),
}[args.brand]
points = route.data.splines[0].points
coords = np.empty((len(points), 4), dtype=np.float32)
points.foreach_get('co', coords.ravel())
# Check high arcs against the title area, including those grazing the limb.
# Use one fixed correction per take so the lens does not track individual arcs.
arcs = coords[np.linalg.norm(coords[:, :3], axis=1) > 1.01, :3]
padding = 0.
poses = []
for frame in range(1, 97):
    t = (frame - 1) / 95
    u = .35 * t + .65 * t*t*(3 - 2*t)
    lon, lat, bank, d, radius, left, height, x, y = (a + u*(b-a) for a, b in zip(start, end))
    lon, lat = boresight(radians(lon), radians(lat), radians(bank), d, radius, left, height, x, y)
    earth.rotation_euler.z = -lon
    tilt.rotation_euler.x = lat
    roll.rotation_euler.y = radians(bank)
    if len(arcs):
        rotation = roll.rotation_euler.to_matrix() @ tilt.rotation_euler.to_matrix() @ earth.rotation_euler.to_matrix()
        vx, vy = arcs @ np.array(rotation[0]), arcs @ np.array(rotation[1])
        projected = left + radius + radius * sqrt(d*d-1) * vx / (d+vy)
        padding = max(padding, .430 - projected.min())
    poses.append((frame, lon, lat, bank, d, radius, left, height))

for frame, lon, lat, bank, d, radius, left, height in poses:
    earth.rotation_euler.z = -lon
    tilt.rotation_euler.x = lat
    roll.rotation_euler.y = radians(bank)
    for obj in [earth, tilt, roll]:
        obj.keyframe_insert('rotation_euler', frame=frame)
    camera.location = (0, -d, 0)
    camera.keyframe_insert('location', frame=frame)
    tangent = sqrt(d*d - 1)
    focal = radius * tangent
    camera.data.lens = 36 * focal
    camera.data.shift_x = .5 - left - radius - padding
    camera.data.shift_y = height
    for key in ['lens', 'shift_x', 'shift_y']:
        camera.data.keyframe_insert(key, frame=frame)
    distance.default_value = .5 * tangent / (d + 1.9)
    distance.keyframe_insert('default_value', frame=frame)
    scale = (d + 1.5) / (4.16 * focal)
    stars.scale = (scale, 1, scale)
    stars.location = ((camera.data.shift_x * 4.16 + .70) * scale, 0, 0)
    stars.keyframe_insert('scale', frame=frame)
    stars.keyframe_insert('location', frame=frame)

if args.preview:
    scene.frame_set(args.preview)
    scene.render.filepath += f'{args.preview:04d}.png'
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
