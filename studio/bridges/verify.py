"""Reopen the miniature in Blender and inspect the actual keyframed shot."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

parser = argparse.ArgumentParser()
parser.add_argument('--labels', type=Path, help='Export 240 frames of 4K label anchors')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
s = bpy.context.scene
assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (1, 240, 24, 1)
assert (s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage) == (3840, 2160, 100)
assert s.render.engine == 'BLENDER_EEVEE' and s.render.filepath == '//frames/shot_'
assert s.render.image_settings.file_format == 'PNG'
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert s.camera.data.type == 'PERSP' and s.camera.data.dof.use_dof
assert len(bpy.data.collections) == 7

car = bpy.data.objects['Courier • ground track']
out, back, last = (bpy.data.curves[k] for k in
                   ['West to north', 'Over the same bridge', 'North junction to east'])
# The two end points of this physical road must coincide in reverse order.
out_points = [tuple(p.co) for p in out.splines[0].points]
reverse = [tuple(p.co) for p in back.splines[0].points]
assert len(reverse) == 2
idx = out_points.index(reverse[1])
assert out_points[idx:idx + 2] == reverse[::-1]
assert back.bevel_depth > out.bevel_depth
assert tuple(last.splines[0].points[0].co) == reverse[1]

def center(ob, vertices):
    return ob.matrix_world @ (sum(vertices, Vector()) / len(vertices))


# Use the two brass inlays and the top of the central traffic island, which
# is concentric with the gold turning arc. Keep out-of-frame coordinates.
rings = [center(ob, [p.co.xyz for p in ob.data.splines[0].points])
         for ob in s.objects if ob.name.startswith('Terminal • brass inlay')]
west, east = sorted(rings, key=lambda point: point.x)
road = s.objects['T junction and three lay-bys']
high = max(v.co.z for v in road.data.vertices)
north = center(road, [v.co for v in road.data.vertices if abs(v.co.z - high) < .00001])
assert west.x < north.x < east.x and north.y > 3
labels = []
previous = None
peak_speed = peak_turn = 0
for f in range(1, 241):
    s.frame_set(f)
    projected = [world_to_camera_view(s, s.camera, point) for point in (west, north, east)]
    labels.append([[round(point.x * s.render.resolution_x, 3),
                    round((1 - point.y) * s.render.resolution_y, 3)] for point in projected])
    pos = car.location.copy()
    screen = world_to_camera_view(s, s.camera, pos)
    assert .04 < screen.x < .96 and .14 < screen.y < .82 and screen.z > 0, (f, screen)
    yaw = car.rotation_euler.z
    trace = [x.bevel_factor_end for x in (out, back, last)]
    if previous:
        before, angle, old = previous
        v = (pos - before).length
        peak_speed = max(peak_speed, v)
        peak_turn = max(peak_turn, abs(yaw - angle))
        assert v < .22 and abs(yaw - angle) < math.radians(20), (f, v, yaw - angle)
        assert all(x >= y for x, y in zip(trace, old)), (f, trace, old)
    if f == 1:
        assert trace == [0, 0, 0] and pos.x < -7
    if 156 <= f <= 169:
        assert trace[0] == 1 and 0 < trace[1] < 1 and trace[2] == 0
        assert abs(pos.x) < .001 and pos.y < before.y
    if f == 240:
        assert trace == [1, 1, 1] and pos.x > 7
    previous = pos, yaw, trace
print(f'Checked {len(s.objects)} objects and 240 frames. Peak step {peak_speed:.3f}, '
      f'peak turn {math.degrees(peak_turn):.2f} degrees per frame.')

if args.labels:
    args.labels.write_text(json.dumps({'xy': labels}, allow_nan=False) + '\n', encoding='utf-8')
