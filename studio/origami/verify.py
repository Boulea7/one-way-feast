"""Cold-open audit for the self-contained Blender shot. No source imports."""
from argparse import ArgumentParser
from math import degrees
from pathlib import Path
import subprocess
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

parser = ArgumentParser(description=__doc__)
parser.add_argument('--preview',nargs='+',type=int)
parser.add_argument('--scale',type=int,default=100)
parser.add_argument('--samples',type=int)
parser.add_argument('--tag',default='uhd')
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
args = parser.parse_args(argv)

s = bpy.context.scene
r = s.render
cam = s.camera
assert (s.frame_start,s.frame_end,r.fps,r.fps_base)==(1,288,24,1)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,100)
assert r.filepath=='//frames/shot_' and r.engine=='BLENDER_EEVEE'
assert (r.image_settings.file_format,r.image_settings.color_mode,r.image_settings.color_depth)==('PNG','RGB','8')
assert not r.film_transparent and not r.use_stamp_filename
assert r.use_motion_blur and cam.data.dof.use_dof and cam.data.type=='PERSP'
assert s.eevee.use_fast_gi and 16<=s.eevee.taa_render_samples<=24
assert not bpy.data.libraries and not bpy.data.texts and not bpy.utils.blend_paths(packed=False)
assert not any(o.type=='FONT' or o.animation_data and o.animation_data.drivers for o in s.objects)
pics = [i for i in bpy.data.images if i.source=='FILE']
assert len(pics)==1 and pics[0].packed_file and pics[0].filepath=='//letterpress.png'
assert pics[0].size[0]==4096
assert 'Turntable • brioche' in s.objects and 'Turntable • chicken' in s.objects
assert 'Meridian · hub' in s.objects
root = s.objects['Boarding pass']
shell = s.objects['Boarding pass · one sheet']
me = shell.data
keys = me.shape_keys
assert shell.parent==root and not shell.modifiers
assert keys and len(keys.key_blocks)==157 and not keys.animation_data.drivers
assert len(me.vertices)-len(me.edges)+len(me.polygons)==2
# Both sides of every mesh edge occur exactly once in opposite directions.
loops = {}
faces = []
for face in me.polygons:
    verts = list(face.vertices)
    faces.append(verts)
    for a,b in zip(verts,verts[1:]+verts[:1]):
        assert (a,b) not in loops
        loops[a,b] = face.index
assert all((b,a) in loops for a,b in loops)
assert len(loops)==2*len(me.edges)
assert len(me.uv_layers)==1 and me.uv_layers[0].name=='Unfolded'
assert len(me.materials)>=8
buffer = np.empty(3*len(me.vertices),dtype='f')
markers = {m.frame for m in s.timeline_markers}
cuts = {1,49,97,169,241}
assert cuts.issubset(markers)

floor = float('inf')
gate = 0.
closest = float('inf')
angular_step = 0.
travel = 0.
footage = []
graphs = bpy.context.evaluated_depsgraph_get()
for f in range(1,289):
    s.frame_set(f)
    animated = shell.evaluated_get(graphs)
    animated.data.vertices.foreach_get('co', buffer)
    local = buffer.reshape(-1,3)
    world = local@np.array(animated.matrix_world.to_3x3()).T + np.array(animated.matrix_world.translation)
    assert np.isfinite(world).all()
    low = world[:,2].min()
    floor = min(floor,low)
    if f==1:
        assert np.ptp(local[:,2])<.001 and np.ptp(local[:,1])>.79
    if f==168:
        at_rest = local.copy()
        assert abs(np.ptp(local[:,0])-1)<1.e-5
        assert .6 < np.ptp(local[:,1]) < .63
        assert abs(np.min(local[:,2])+.062)<1.e-5
        assert abs(np.max(local[:,0])-.5)<1.e-5
    if f>168:
        assert np.allclose(local,at_rest)
        if f>=190:
            assert low>.01,(f,low)
        near_gate = world[np.abs(world[:,0]-4.45)<.065]
        if len(near_gate):
            rho = np.linalg.norm(near_gate[:,1:]-[-.112,.041],axis=1)
            gate = max(gate,rho.max())
        near_meal = world[(world[:,0]>.66)&(world[:,0]<3.35)]
        if len(near_meal):
            assert near_meal[:,1].max()<.535,(f,near_meal[:,1].max())
    if f>1 and f not in cuts:
        angular_step = max(angular_step,degrees(last_q.rotation_difference(cam.rotation_quaternion).angle))
        travel += (root.location-last_pos).length
    if f in cuts or f+1 in cuts:
        assert r.motion_blur_shutter==0,(f,r.motion_blur_shutter)
    last_q,last_pos = cam.rotation_quaternion.copy(),root.location.copy()
    if 49<=f<97 or f>=278:
        bvh = BVHTree.FromPolygons(world.tolist(),faces)
        point, normal, index, distance = bvh.find_nearest(cam.location)
        assert point and distance>cam.data.clip_start,(f,distance)
        closest = min(closest,distance)
    proj = cam.calc_matrix_camera(graphs,x=3840,y=2160) @ cam.matrix_world.inverted()
    clip = world@np.array(proj)[:,:3].T + np.array(proj)[:,3]
    clip = clip[clip[:,3]>cam.data.clip_start]
    assert len(clip),(f,'Behind camera')
    uv = .5+.5*clip[:,:2]/clip[:,3:4]
    lo,hi = uv.min(axis=0),uv.max(axis=0)
    assert all(lo<1) and all(hi>0),(f,lo,hi)
    if f in markers or f in [23,70,119,183,214,252,272,281,288]:
        footage.append((f,*[round(float(x),3) for x in [lo[0],hi[0],1-hi[1],1-lo[1],low]]))

# The pass comes close enough that a single frame check is insufficient.
# Sample eight times per frame, including the interval swept by the shutter.
# Each stored vertex pair represents one point on opposite sides of the stock.
thickness = np.linalg.norm(at_rest[0::2]-at_rest[1::2],axis=1)
assert np.min(thickness)>1.e-6
assert np.min(thickness[at_rest[0::2,0]<0])>.00021
body = BVHTree.FromPolygons(at_rest.tolist(),faces)
coverage = {}
for i in range(8*278,8*288+1):
    f,part = divmod(i,8)
    s.frame_set(f,subframe=part/8)
    to_sheet = root.matrix_world.inverted() @ cam.matrix_world
    eye = to_sheet.translation
    nearest = body.find_nearest(eye)[3]
    closest = min(closest,nearest)
    assert nearest > 2*cam.data.clip_start,(i/8,nearest)
    if part:
        continue
    a,b,c,d = cam.data.view_frame(scene=s)
    hits = 0
    for x in range(15):
        for y in range(9):
            v = (y+.5)/9
            target = a.lerp(b,v).lerp(d.lerp(c,v),(x+.5)/15)
            ray = (to_sheet.to_3x3() @ target).normalized()
            point,n,face,dist = body.ray_cast(eye,ray)
            if point is not None:
                hits += 1
                assert n.dot(ray)<.02,(f,x,y,face,'Inside-out surface')
    coverage[f] = round(hits/(15*9),3)
assert max(coverage.values())>.5,coverage
print('Wing coverage',coverage)
print('Frame, left, right, top, bottom, paper height',*footage,sep='\n')
print('Worst camera rotation',angular_step,'minimum height',floor,'camera clearance',closest,
      'gate extent',gate,'flight distance',travel,flush=True)
assert floor > -.0001
assert .25 < gate < .896
assert angular_step<6.
assert travel>6.6
data = subprocess.check_output(['zstd','-qdc',bpy.data.filepath])
for key in [b'/Users/',b'/home/',b'/private/',b'/var/folders/',bytes(Path.home())]:
    assert key not in data,key
print('Verified closed paper, packed print plate and all 288 frames.',flush=True)

if args.preview:
    r.resolution_percentage = args.scale
    if args.samples:
        s.eevee.taa_render_samples = args.samples
    for f in args.preview:
        assert 1<=f<=288
        s.frame_set(f)
        r.filepath = f'//{args.tag}_{f:04d}.png'
        bpy.ops.render.render(write_still=True)
