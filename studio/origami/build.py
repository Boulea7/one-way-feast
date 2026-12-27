"""A boarding receipt folds into a paper dart, shot on a walnut desk."""
import argparse
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('directory',type=Path)
parser.add_argument('--save',action='store_true')
parser.add_argument('--preview',nargs='+',type=int)
parser.add_argument('--samples',type=int,default=5)
parser.add_argument('--scale',type=int,default=33)
parser.add_argument('--tag',default='preview')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
out = args.directory.resolve()
plate = out/'letterpress.png'
assert plate.is_file(), 'Run press.py first'
assert bpy.app.background and '--factory-startup' in sys.argv and not bpy.data.filepath
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.name = 'One Way Feast · Flight of the receipt'
scene.frame_start, scene.frame_end = 1,288
r = scene.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 3840,2160,100
r.fps = 24
r.threads_mode, r.threads = 'FIXED',2
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.image_settings.compression = 16
r.filepath = '//frames/shot_'
r.use_stamp_filename = False
r.film_transparent = False
r.use_motion_blur = True
ee = scene.eevee
ee.taa_render_samples = 20
ee.shadow_pool_size = '1024'
ee.shadow_ray_count = 2
ee.shadow_step_count = 8
ee.motion_blur_steps = 1
ee.use_fast_gi = True
ee.fast_gi_method = 'AMBIENT_OCCLUSION_ONLY'
ee.fast_gi_distance = .135
ee.fast_gi_ray_count = 2
ee.bokeh_max_size = 145
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.view_settings.look = 'None'
scene.view_settings.exposure = -.95

import craft
import table
import motion

unit = table.collection('01 · Four folds, one sheet')
paper = craft.Paper()
root,shell = craft.assemble(paper,unit,None,'Boarding pass')
table.finish_paper(shell,plate,paper)
table.collection('02 · Lens')
camera = table.obj('Documentary camera',bpy.data.cameras.new('Five setups'))
scene.camera = camera
camera.rotation_mode='QUATERNION'
camera.data.clip_start = .001
camera.data.clip_end = 34.
camera.data.dof.use_dof = True
camera.data.dof.aperture_blades = 8
camera.data.dof.aperture_ratio = 1.1
motion.take(scene,root,shell,paper,camera)
table.make_table()
# Appending the food preserves a weak source path even after making the
# collections local. Independent datablocks retain the meshes without it.
for group in (bpy.data.collections,bpy.data.meshes,bpy.data.materials):
    for block in list(group):
        if block.library_weak_reference:
            title = block.name
            local = block.copy()
            block.user_remap(local)
            group.remove(block)
            local.name = title
for lib in list(bpy.data.libraries):
    if not lib.users:
        bpy.data.libraries.remove(lib)
for act in list(bpy.data.actions):
    if not act.users:
        bpy.data.actions.remove(act)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                space.params.directory = b'//'
            if space.type=='VIEW_3D':
                space.region_3d.view_perspective = 'CAMERA'
                space.overlay.show_overlays=False
bpy.ops.file.pack_all()
scene.frame_set(1)
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'shot.blend'),compress=True)
print('Folded stock',len(shell.data.vertices),'vertices',len(scene.objects),'scene objects',flush=True)
if args.preview:
    ee.taa_render_samples = args.samples
    r.resolution_percentage = args.scale
    for f in args.preview:
        assert scene.frame_start <= f <= scene.frame_end
        scene.frame_set(f)
        r.filepath = str(out/f'{args.tag}_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
