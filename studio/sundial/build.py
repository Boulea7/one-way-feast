"""Build a self-contained Blender shot for the last 528 frames of One Way Feast."""
import argparse
from pathlib import Path
import sys
import time
import bpy

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent/'origami')]

from camera import animate_camera
from chronicle import assemble
from terrace import counter, drape, lights, rooftops, sky, supper


def setup():
    if not bpy.app.background or '--factory-startup' not in sys.argv or bpy.data.filepath:
        raise RuntimeError('Use Blender background mode and --factory-startup.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'The perpetual supper'
    scene.frame_start, scene.frame_end = 1,528
    r = scene.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 3840,2160,100
    r.fps, r.fps_base = 24, 1.
    r.threads_mode, r.threads = 'FIXED',2
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 15
    r.film_transparent = False
    r.filepath = '//frames/shot_'
    r.use_motion_blur, r.motion_blur_shutter = True,.27
    e = scene.eevee
    e.taa_render_samples = 16
    e.motion_blur_steps = 1
    e.shadow_pool_size = '1536'
    e.shadow_ray_count = 2
    e.shadow_step_count = 8
    e.use_fast_gi = True
    e.fast_gi_method = 'AMBIENT_OCCLUSION_ONLY'
    e.fast_gi_ray_count = 2
    e.fast_gi_distance = .431
    e.bokeh_max_size = 192
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    return scene


def finish(scene):
    for event,title in [
        (1,'Window at first light'),(83,'Touchdown'),(90,'Locked'),
        (104,'Breakfast'),(136,'Lunch'),(168,'Supper'),
        (191,'First leaf'),(276,'January again'),(287,'Every jewel alight'),
        (311,'The whole table'),(385,'Moon • end titles'),(528,'Out')
    ]:
        scene.timeline_markers.new(title,frame=event)
    scene.frame_set(1)
    # Blender stores append origins on local IDs for subsequent re-use.
    # Copy once per ID and remap all users to keep shared meshes shared.
    for group in (bpy.data.collections, bpy.data.meshes, bpy.data.curves,
                  bpy.data.materials, bpy.data.images):
        for block in list(group):
            if not block.library_weak_reference:
                continue
            name = block.name
            local = block.copy()
            if isinstance(block, bpy.types.Image) and block.packed_file and not local.packed_file:
                payload = block.packed_file.data
                local.pack(data=payload, data_len=len(payload))
            block.user_remap(local)
            group.remove(block)
            local.name = name
    linked = [item.name for item in bpy.data.all_ids if item.library]
    if linked:
        raise RuntimeError(f'Linked IDs remain: {linked}')
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib, do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    space.params.directory = b'//'
                if space.type=='VIEW_3D':
                    space.region_3d.view_perspective = 'CAMERA'
                    space.overlay.show_overlays = False
    assert not bpy.data.libraries
    assert not bpy.data.texts
    assert not bpy.utils.blend_paths(packed=False), bpy.utils.blend_paths(packed=False)[:4]
    assert all(p.startswith('//') for p in bpy.utils.blend_paths() if p)
    unpacked = [img.name for img in bpy.data.images
                if img.source == 'FILE' and not img.packed_file]
    if unpacked:
        raise RuntimeError(f'Unpacked images remain: {unpacked}')


def build():
    start=time.monotonic()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--desk',type=Path,help='Packed dispatch/tabletop.blend')
    parser.add_argument('--preview',nargs='+',type=int)
    parser.add_argument('--scale',type=int,default=33)
    parser.add_argument('--samples',type=int,default=6)
    parser.add_argument('--prefix',default='preview')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.directory.resolve()
    out.mkdir(parents=True,exist_ok=True)
    desk=args.desk or out.parent/'dispatch'/'tabletop.blend'
    dest=out/'shot.blend'
    if not args.preview and not args.check and dest.exists():
        raise FileExistsError(f'Choose a new directory to preserve {dest}.')
    scene=setup()
    models=supper(scene,desk,HERE.parent/'food'/'miniatures.blend')
    counter()
    assemble(*models)
    drape()
    sky()
    rooftops()
    lights(scene)
    animate_camera(scene)
    finish(scene)
    print(f'Built {len(scene.objects)} objects in {time.monotonic()-start:.2f}s.',flush=True)
    if args.preview:
        scene.render.resolution_percentage=args.scale
        scene.eevee.taa_render_samples=args.samples
        for f in args.preview:
            if not scene.frame_start <= f <= scene.frame_end:
                raise ValueError(f)
            scene.frame_set(f)
            scene.render.filepath=str(out/f'{args.prefix}_{f:04d}.png')
            bpy.ops.render.render(write_still=True)
    elif not args.check:
        bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
        print(f'Packed {dest.name} · {dest.stat().st_size/1e6:.2f} MB.')


if __name__=='__main__':
    build()
