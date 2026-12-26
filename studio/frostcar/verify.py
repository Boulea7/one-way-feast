"""Check animation and occlusion on the packed file, with script execution disabled."""
from math import radians, degrees
from pathlib import Path
import subprocess
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
camera=scene.camera
render=scene.render
assert (scene.frame_start,scene.frame_end,render.fps,render.fps_base)==(1,576,24,1)
assert (render.resolution_x,render.resolution_y,render.resolution_percentage)==(3840,2160,100)
assert render.engine=='BLENDER_EEVEE' and render.filepath=='//frames/shot_'
assert render.image_settings.file_format=='PNG' and render.image_settings.color_mode=='RGB'
assert camera.data.dof.use_dof and camera.data.type=='PERSP'
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert not [image for image in bpy.data.images if image.source=='FILE']
assert not any(o.type=='FONT' for o in scene.objects) and not bpy.data.texts
car=scene.objects['Frost · 4×4']
meal=scene.objects['Midnight picnic']
wheels=[o for o in car.children if o.name.startswith('Frost · Tyre')]
assert len(wheels)==4
occluders=[]
for o in scene.objects:
    if o.name.startswith(('The winter village','Columnar basalt','Copper lanterns','Snow bank','Edge reflectors','Breakwater')):
        occluders.append((o,BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())))
        assert o.matrix_world==o.matrix_world.Identity(4)
crust=scene.objects['Buttermilk crunch']
food_bvh=BVHTree.FromObject(crust,bpy.context.evaluated_depsgraph_get())
cuts=(1,97,193,289,361)
bounds={}
hidden=[]
worst=0
for f in range(1,577):
    scene.frame_set(f)
    if f in cuts:
        c=f
        bounds[c]=[1,0,1,0]
    else:
        d=prev.rotation_difference(camera.rotation_quaternion).angle
        worst=max(worst,d)
        assert d<radians(6),(f,degrees(d))
    prev=camera.rotation_quaternion.copy()
    if f in (96,97,192,193,288,289,360,361): assert render.motion_blur_shutter==0
    for w in wheels: assert abs(w.matrix_world.translation.z-.4)<1e-5
    if f>1:
        length=(car.location-last).length
        assert abs((wheels[0].rotation_euler.y-spin)*.4-length)<.0001
    spin=wheels[0].rotation_euler.y
    last=car.location.copy()
    if c==193:
        anchor=meal.matrix_world@Vector((0,-.1,1.26))
        inverse=crust.matrix_world.inverted()
        origin=inverse@camera.location
        _,_,hit,_=food_bvh.ray_cast(origin,((inverse@anchor)-origin).normalized())
        assert hit is not None,f
    elif c==97:
        anchor=car.matrix_world@Vector((.059,-.938,.826))
    else:
        anchor=car.matrix_world@Vector((0,0,1.04))
    a=world_to_camera_view(scene,camera,anchor)
    assert a.z>0 and 0<a.x<1 and 0<a.y<1,(f,a)
    bx=bounds[c]
    bx[0]=min(a.x,bx[0]); bx[1]=max(a.x,bx[1])
    bx[2]=min(a.y,bx[2]); bx[3]=max(a.y,bx[3])
    v=anchor-camera.location
    if c!=193:
        for o,bvh in occluders:
            _,_,face,_=bvh.ray_cast(camera.location,v.normalized(),v.length)
            if face is not None: hidden.append((f,o.name))
print('Subject centers, normalized x range and y range from bottom',bounds)
print('Worst frame rotation within shot',degrees(worst))
print('Static foreground intersections',hidden)
assert not hidden,hidden
data=subprocess.check_output(['zstd','-qdc',bpy.data.filepath])
for prefix in [b'/Users/',b'/private/',b'/home/',b'/var/folders/',bytes(Path.home())]:
    assert prefix not in data,prefix
print('Verified',len(scene.objects),'objects, 576 frames and no external assets.')
if '--' in sys.argv:
    for f in sys.argv[sys.argv.index('--')+1:]:
        scene.frame_set(int(f))
        render.filepath=f'//uhd_{int(f):04d}.png'
        bpy.ops.render.render(write_still=True)
