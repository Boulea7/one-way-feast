"""From sea level to the Moon — the road on the island. Blender 5.3 background."""
import sys
import time
from pathlib import Path
import argparse
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/'frostcar')]

import bpy
from math import sin, cos
from mathutils import Quaternion, Vector
from path import camera

assert bpy.app.background and '--factory-startup' in sys.argv and not bpy.data.filepath
p=argparse.ArgumentParser()
p.add_argument('directory',type=Path)
p.add_argument('--preview',nargs='+',type=int)
p.add_argument('--samples',type=int,default=5)
p.add_argument('--scale',type=int,default=33)
p.add_argument('--save',action='store_true')
p.add_argument('--prefix',default='preview')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
work=args.directory.resolve()
work.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

from workshop import new, key, atmosphere, glow
from drive import highway, journey
from island import island
from littoral import ocean, sprays
from leaves import foliage
from flight import flight

scene=bpy.context.scene
scene.name='A road on the island · Kauaʻi'
scene.frame_start=1
scene.frame_end=288
r=scene.render
r.engine='BLENDER_EEVEE'
r.resolution_x=3840
r.resolution_y=2160
r.resolution_percentage=100
r.fps=24
r.threads_mode='FIXED'
r.threads=2
r.filepath='//frames/shot_'
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8'
r.image_settings.compression=16
r.use_motion_blur=True
r.motion_blur_shutter=.31
ee=scene.eevee
ee.taa_render_samples=18
ee.shadow_pool_size='1536'
ee.shadow_ray_count=2
ee.shadow_step_count=8
ee.motion_blur_steps=1
ee.use_fast_gi=True
ee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
ee.fast_gi_distance=.92
ee.fast_gi_ray_count=2
ee.bokeh_max_size=128
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
cam=scene.camera=new('The road onto the water',bpy.data.cameras.new('Flyby'))
cam.rotation_mode='QUATERNION'
lens=cam.data
lens.clip_start=.054
lens.clip_end=1630.
lens.dof.use_dof=True
lens.dof.aperture_blades=8
lens.dof.aperture_ratio=1.09
for f in range(1,289):
    cam.location,az,el,bank,mm,focus,stop=camera(f)
    direction=Vector((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
    cam.rotation_quaternion=direction.to_track_quat('-Z','Y') @ Quaternion((0.,0.,1.),bank)
    lens.lens=mm
    lens.dof.focus_distance=focus
    lens.dof.aperture_fstop=stop
    key(cam,f,'location','rotation_quaternion')
    key(lens,f,'lens')
    key(lens.dof,f,'focus_distance','aperture_fstop')
start=time.monotonic()
for step in (atmosphere,highway,journey,island,foliage,ocean,sprays,flight,glow):
    step()
    print(f'{step.__name__} +{time.monotonic()-start:.2f} s',flush=True)
scene.frame_set(1)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                space.params.directory=b' '*256
                space.params.directory=b'//'
            if space.type=='VIEW_3D':
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
print('Unique vertices',sum(len(m.vertices) for m in bpy.data.meshes),
      'materials',len(bpy.data.materials),'objects',len(scene.objects),flush=True)
if not args.preview or args.save:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(work/'shot.blend'),compress=True)
if args.preview:
    r.resolution_percentage=args.scale
    ee.taa_render_samples=args.samples
    for f in args.preview:
        scene.frame_set(f)
        r.filepath=str(work/f'{args.prefix}_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
