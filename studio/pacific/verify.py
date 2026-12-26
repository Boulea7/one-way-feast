"""Reopen the saved .blend, recompute the great circle and inspect the animated projection."""
import csv
import hashlib
import json
from math import acos, cos, radians, sin
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
out = Path(bpy.data.filepath).parent
scene = bpy.context.scene
r = scene.render
assert (r.fps,r.fps_base,r.resolution_x,r.resolution_y,r.resolution_percentage) == (24,1,3840,2160,100)
assert (scene.frame_start,scene.frame_end,scene.frame_step) == (1,192,1)
assert r.filepath == '//frames/shot_' and not r.use_stamp_filename
assert not bpy.data.libraries
assert all(not path or path.startswith('//') for path in bpy.utils.blend_paths())
atlas, = [im for im in bpy.data.images if im.source == 'FILE']
assert atlas.filepath == atlas.packed_files[0].filepath == '//atlas.png'
assert hashlib.sha256(atlas.packed_file.data).hexdigest() == scene['atlas_sha256']
assert tuple(atlas.size) == (8192,4096)

with (root/'data/routes/both.csv').open(encoding='utf-8') as f:
    route = list(csv.DictReader(f))
assert max(route,key=lambda x:float(x['leg_km']))['seq'] == '88'
ids = [x['id'] for x in route[86:88]]
with (root/'data/stores.csv').open(encoding='utf-8') as f:
    stops = {x['id']:x for x in csv.DictReader(f) if x['id'] in ids}

def point(key):
    a,b = [radians(float(stops[key][k])) for k in ('lat','lon')]
    return cos(a)*sin(b), -cos(a)*cos(b), sin(a)

a,b = map(point,ids)
theta = acos(sum(x*y for x,y in zip(a,b)))
assert abs(6371.0088*theta - float(route[87]['leg_km'])) < 1e-7

def expected(t):
    return Vector([(sin(theta*(1-t))*x+sin(theta*t)*y)/sin(theta) for x,y in zip(a,b)])

trail = scene.objects['03 | Great circle, lifted'].data
v = [Vector(p.co[:3]) for p in trail.splines[0].points]
assert len(v) == 513
assert max((p.normalized()-expected(i/512)).length for i,p in enumerate(v)) < 1e-6
coords = json.loads((out/'labels.json').read_text())['xy']
assert len(coords)==192
previous = -1
for i,labels in enumerate(coords,1):
    scene.frame_set(i)
    position = scene.objects['04 | Spark'].location
    t = trail.bevel_factor_end
    assert (t<1 if i<85 else t==1) and t>=previous
    previous = t
    assert (position.normalized()-expected(t)).length<1e-6
    for p,xy in zip((v[0],v[-1],position),labels,strict=True):
        x,y,z = world_to_camera_view(scene,scene.camera,p)
        assert z>0 and (.40 if i>=97 else .25)<x<.96 and .12<y<.90
        assert abs(3840*x-xy[0])<.1 and abs(2160*(1-y)-xy[1])<.1
print('Verified shots, dynamic projections, source positions and distance',theta*6371.0088)
