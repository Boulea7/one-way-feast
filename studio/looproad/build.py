"""Build the self-contained 20 + 12 second roundabout cutaways."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

parser=argparse.ArgumentParser()
parser.add_argument('work',type=Path)
parser.add_argument('--preview',type=int,nargs='+')
parser.add_argument('--scale',type=int,default=33)
parser.add_argument('--samples',type=int,default=5)
parser.add_argument('--town-only',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
work=args.work.resolve()
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'frostcar')]
if not bpy.app.background or '--factory-startup' not in sys.argv or bpy.data.filepath:
    raise RuntimeError('Requires a fresh background process')
bpy.ops.wm.read_factory_settings(use_empty=True)
from objects import *
import town, route_anim

scene=bpy.context.scene
scene.name='Rondel • Route 1'
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x,scene.render.resolution_y=3840,2160
scene.render.resolution_percentage=100
scene.render.fps=24
scene.frame_start,scene.frame_end=1,768
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.color_depth='8'
scene.render.image_settings.compression=16
scene.render.filepath='//frames/shot_'
scene.eevee.taa_render_samples=16
scene.eevee.shadow_ray_count=3
scene.eevee.shadow_pool_size='1024'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.08
scene.world=bpy.data.worlds.new('Blue hour')
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.014,.037,.082,1)
g=dict(np.load(work/'town.npz'))
motion=dict(np.load(work/'frames.npz'))
CUT=int(motion['cut'])
scene['routes_sha256']=str(g['digest'])
scene['attribution']='© OpenStreetMap contributors · ODbL 1.0 | ÍslandsDEM and IS 50V · Náttúrufræðistofnun, CC BY 4.0'
root=new('Local scale')
root.scale=(S,)*3
town.pavement(g,root)
town.village(g,root)
town.lanterns(g,root)
town.municipal(g,root)
town.drift(root)
route_anim.micro(g,motion,root)
for ob in list(scene.objects):
    if not ob.animation_data:
        switch(ob,1,CUT-1)
    if ob.animation_data and ob.name.startswith(('Frost · ','Celestial rings')):
        switch(ob,1,CUT-1)
print('Local scene',len(scene.objects),flush=True)
if not args.town_only:
    import country, transition
    relief=dict(np.load(work/'relief.npz'))
    transition.fade(work,relief,root)
    country.bake(g,motion,relief,work)
elif not args.preview or max(args.preview)>=CUT:
    raise RuntimeError('Local test only')

lamp('Blue moon',(-8,-3,12),'d1ecff',.53,.14,None,'SUN',(0,0,0),True)
lamp('Backscatter',(6,10,4),'8dccff',.45,.29,None,'SUN',(0,0,0),False)
studio=lamp('Rim strip',(1.,3.6,5.8),'ffcc9a',143.,4.1,None,'AREA',(0,-2.,0),True)
switch(studio,1,CUT-1)
bounce=lamp('Softbox',(-1.6,-6.7,3.4),'8fdfff',50.,3.8,None,'AREA',(0,-2.,0),True)
switch(bounce,1,CUT-1)
camera=new('Spectator',bpy.data.cameras.new('Eighty north'))
camera.rotation_mode='QUATERNION'
camera.data.dof.use_dof=True
camera.data.clip_start=.015
camera.data.clip_end=213.
scene.camera=camera
last=None
for f,row in enumerate(motion['cam'],1):
    scale=S if f<CUT else M
    loc=Vector(row[:3])*scale
    target=Vector(row[3:6])*scale
    camera.location=loc
    q=(target-loc).to_track_quat('-Z','Y')
    if last is not None and q.dot(last)<0: q.negate()
    last=q
    camera.rotation_quaternion=q
    camera.data.lens=row[6]
    camera.data.clip_start=(target-loc).length*.15
    key(camera.data,f,"clip_start")
    camera.data.dof.focus_distance=(target-loc).length
    camera.data.dof.aperture_fstop=row[7]
    key(camera,f,'location','rotation_quaternion')
    key(camera.data,f,'lens')
    key(camera.data.dof,f,'focus_distance','aperture_fstop')
for f,name in [(1,'B → D'),(97,'First pass'),(205,'D'),(242,'Split on old route'),
               (337,'Repeating'),(373,'17.676 m'),(481,'D → A'),(505,'Fork'),
               (CUT,'Elevation'),(721,'Merge')]:
    scene.timeline_markers.new(name,frame=f)
comp=bpy.data.node_groups.new('Sodium halation','CompositorNodeTree')
scene.compositing_node_group=comp
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layers=comp.nodes.new('CompositorNodeRLayers')
layers.location=(-330,0)
glare=comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value='Fog Glow'
glare.inputs['Size'].default_value=.64
glare.inputs['Threshold'].default_value=.91
glare.inputs['Strength'].default_value=1.12
output=comp.nodes.new('NodeGroupOutput')
output.location=(330,0)
comp.links.new(layers.outputs['Image'],glare.inputs['Image'])
comp.links.new(glare.outputs['Image'],output.inputs[0])

if args.preview:
    scene.render.resolution_percentage=args.scale
    scene.eevee.taa_render_samples=args.samples
    for f in args.preview:
        scene.frame_set(f)
        scene.render.filepath=str(work/f'preview_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    import labels
    labels.save(scene,work,g,motion,relief)
    scene.frame_set(414)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
                area.spaces.active.shading.type='MATERIAL'
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    space.params.directory=b' '*256
                    space.params.directory=b'//'
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(work/'shot.blend'),compress=True)
