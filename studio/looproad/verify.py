"""Cold-open check of the packed blend, source geometry and every animation cue."""
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
import numpy as np

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parents[1]/'solver/iceland')]
from labels import KEYS, project
from roads import mm, stores

scene=bpy.context.scene
folder=Path(bpy.data.filepath).parent
labels=json.loads((folder/'labels.json').read_text())
assert labels['keys']==KEYS and len(labels['frames'])==768
r=scene.render
assert (scene.frame_start,scene.frame_end,r.fps,r.fps_base)==(1,768,24,1)
assert r.engine=='BLENDER_EEVEE' and r.filepath=='//frames/shot_'
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,100)
assert (r.image_settings.file_format,r.image_settings.color_mode,r.image_settings.color_depth)==('PNG','RGB','8')
assert not bpy.data.libraries and not bpy.data.texts
assert not bpy.utils.blend_paths(packed=False),bpy.utils.blend_paths(packed=False)
assert not any(o.type=='FONT' for o in scene.objects)
assert not any(o.animation_data and o.animation_data.drivers for o in scene.objects)
images=[image for image in bpy.data.images if image.source=='FILE']
assert len(images)==1 and images[0].filepath=='//relief.png' and images[0].packed_file
assert images[0].packed_file.data==(folder/'relief.png').read_bytes()
source=here.parents[1]/'data/iceland-roads/routes.json'
assert scene['routes_sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
data=json.loads(source.read_bytes())
for k,v in stores().items():
    assert math.dist(v,data['stops'][k]['store'])<1.e-6
focus=data['focus']
assert focus['way']==178722655
for name,amount in [('repeated',17676),('original',12994024),('bypass',13100059)]:
    record=focus[name]
    xy=record['xy']
    assert sum(mm(u,v) for u,v in zip(xy,xy[1:]))==amount==record['mm']
b,d=[data['routes'][k] for k in ('baseline','detour')]
assert b['order']==d['order']=='FCEHGBDA'
assert b['legs'][:-1]==d['legs'][:-1]
assert d['mm']-b['mm']==106035 and not d['repeat_nodes']
for route in b['legs'][-2:]:
    start=route['xy'].index(focus['repeated']['xy'][0])
    assert route['xy'][start:start+4]==focus['repeated']['xy']

g=dict(np.load(folder/'town.npz'))
cam=dict(np.load(folder/'frames.npz'))
height=dict(np.load(folder/'relief.npz'))
cut=int(cam['cut'])
o=scene.objects
car=o['Frost · 4×4']
wheels=[ob for ob in car.children if ob.name.startswith('Frost · Tyre')]
assert len(wheels)==4
for name,points in [('Three shared road segments',g['arc']),('B → D → A',g['route']),
                    ('East',height['original']),('West',height['west'])]:
    poly=o[name].data.splines[0]
    assert len(poly.points)==len(points)
    assert all(math.dist(v.co.xy,p[:2])<.00061 for v,p in zip(poly.points,points))
for name in ('west','original'):
    # Densification kept every road vertex, including the small loop on the
    # western interchange. No straight-line substitutes between junctions.
    idx=0
    for xy in height[name][:,:2]:
        if idx<len(g[name]) and math.dist(xy,g[name][idx])<1.e-6:
            idx+=1
    assert idx==len(g[name])
previous=None
for f,row in enumerate(labels['frames'],1):
    scene.frame_set(f)
    uv=dict(zip(KEYS,row))
    scale=o['Local scale'].scale.x if f<cut else o['Regional scale'].scale.x
    assert math.dist(scene.camera.location,cam['cam'][f-1,:3]*scale)<.0003
    assert abs(scene.camera.data.lens-cam['cam'][f-1,6])<.0003
    q=scene.camera.rotation_quaternion.copy()
    if previous is not None and f!=481:
        assert previous.rotation_difference(q).angle<math.radians(3),f
    previous=q
    assert o['Paved OSM ways'].hide_render==(f>=cut)
    assert o['Capital Region'].hide_render==(f<cut)
    assert o['B → D → A'].hide_render==(f>480)
    assert o['Three shared road segments'].hide_render==(not 337<=f<=480)
    if f<cut:
        assert math.dist(car.location.xy,cam['car'][f-1])<.00015
        assert not car.hide_render
        for wheel in wheels:
            assert abs(wheel.rotation_euler.y*.4-g['drive'][f-1])<.0001
        xyz=np.array([*car.location.xy,1.99])*scale
        assert math.dist(uv['car'][:2],project(scene,xyz)[:2])<.1
        if f in (205,505):
            assert math.dist(car.location.xy,g['stop' if f==205 else 'split'])<.00001
        for i,p in enumerate(g['arc']):
            first=97+12*i
            again=first+240
            if f in (first,again):
                assert math.dist(p,car.location.xy)<.00001
            if f<=480:
                assert o['Once %i'%(i+1)].hide_render==(not first<=f<again)
                assert o['Twice %i'%(i+1)].hide_render==(f<again)
            if 139<=f<=182:
                assert uv['r'+str(i)][1]<1795
            if 404<=f<=480:
                x,y,on=uv['r'+str(i)]
                assert on and 375<x<3750 and 510<y<1620,(f,i,x,y)
    else:
        assert car.hide_render
        for k,name in [('split','Divide • 13 km'),('join','Reunion'),
                       ('old','East • advance'),('via','West • advance')]:
            q=project(scene,o[name].matrix_world.translation)
            assert math.dist(q[:2],uv[k][:2])<.032
        if f<=721:
            for k in ('old','via'):
                x,y,on=uv[k]
                assert on and 200<x<3690 and 80<y<1815,(f,k,x,y)
            for k in ('East','West'):
                assert abs(o[k].data.bevel_factor_end-g['alt'][f-481])<1.e-6
        if f==721:
            for k in ('East • advance','West • advance'):
                assert math.dist(o[k].location.xy,g['merge'])<.0005
        if f>=721: assert uv['join'][2]
print('PASS · 768 frames, two directed passes, branch and merge, source lengths, pack and 4K anchors')
if '--' in sys.argv:
    for f in map(int,sys.argv[sys.argv.index('--')+1:]):
        scene.frame_set(f)
        r.filepath=str(folder/f'uhd_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
