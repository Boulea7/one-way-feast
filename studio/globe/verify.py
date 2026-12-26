"""Check the serialized scene, including every stop and all generated arc vertices."""
import csv
import hashlib
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

data, brand = sys.argv[sys.argv.index('--') + 1:]
scene = bpy.context.scene
assert (scene.frame_start, scene.frame_end, scene.frame_step) == (1, 288, 1)
assert (scene.render.resolution_x, scene.render.resolution_y) in {(1920, 1080), (3840, 2160)}
assert scene.render.resolution_percentage == 100
assert scene.render.fps == 24 and scene.render.fps_base == 1
assert scene.camera and scene.render.filepath == '//frames/atlas_'
atlas, = [img for img in bpy.data.images if img.source == 'FILE']
packed, = atlas.packed_files
assert atlas.filepath == packed.filepath == '//atlas.png'
assert tuple(atlas.size) == (8192, 4096)
assert hashlib.sha256(atlas.packed_file.data).hexdigest() == scene['atlas_sha256']
assert not bpy.data.libraries and not scene.render.use_stamp_filename
stores = Path(data) / 'stores.csv'
order = Path(data) / 'routes' / f'{brand}.csv'
assert hashlib.sha256(stores.read_bytes()).hexdigest() == scene['stores_sha256']
assert hashlib.sha256(order.read_bytes()).hexdigest() == scene['order_sha256']
with stores.open(encoding='utf-8-sig') as f:
    items = {r['id']: r for r in csv.DictReader(f)}
with order.open(encoding='utf-8-sig') as f:
    records = list(csv.DictReader(f))
assert all(int(row['seq']) == i for i, row in enumerate(records, 1))
ids = [r['id'] for r in records]
assert len(ids) == len(set(ids))
assert set(ids) == {k for k, v in items.items() if brand in ('both', v['brand'])}
route, = [o for o in scene.objects if 'segments' in o]
assert route['segments'] == len(ids) - 1
assert route['first'] == ids[0] and route['last'] == ids[-1]
spline, = route.data.splines
assert not spline.use_cyclic_u
markers = {o.name.split(' |')[0]: o.data.vertices for o in scene.objects if 'stores' in o}
assert all(o.parent == route.parent and o['stores'] * 6 == len(o.data.vertices)
           for o in scene.objects if 'stores' in o)
offsets = {k: 0 for k in markers}
names = {'mcd': 'McDonald’s', 'kfc': 'KFC'}
cursor = 0
prev = None
for key in ids:
    row = items[key]
    name = names[row['brand']]
    lat, lon = math.radians(float(row['lat'])), math.radians(float(row['lon']))
    expected = Vector((math.cos(lat)*math.sin(lon), -math.cos(lat)*math.cos(lon), math.sin(lat)))
    k = offsets[name]
    center = (markers[name][k].co + markers[name][k+1].co) * .5
    assert (center - expected * 1.003).length < 2e-6
    offsets[name] += 6
    if prev is not None:
        angle = prev.angle(expected, 0)
        steps = max(1, math.ceil(angle * 115))
        for j in range(1, steps):
            vertex = spline.points[cursor+j].co.xyz
            radius = 1.003 + min(.19, .22 * angle) * math.sin(math.pi * j / steps)
            assert abs(vertex.length - radius) < 2e-6
            assert (vertex.normalized() - prev.slerp(expected, j/steps).normalized()).length < 5e-6, (key, j, steps, vertex, prev.slerp(expected, j/steps))
        cursor += steps
    assert (spline.points[cursor].co.xyz - center).length < 2e-6
    prev = expected
assert cursor + 1 == len(spline.points)
assert all(offsets[k] == len(v) for k, v in markers.items())
print(f'Validated {len(ids)} markers, {len(ids)-1} legs, {cursor+1} controls and packed textures.')
