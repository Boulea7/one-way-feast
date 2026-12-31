"""Assemble a 32-second kinetic miniature. All meshes and materials are local."""
import sys
from pathlib import Path
from math import radians, pi, sin, cos

import bpy
from mathutils import Quaternion, Vector

HERE=Path(__file__).resolve().parent
sys.path[0:0]=[str(HERE),str(HERE.parent/'mx')]
args=sys.argv[sys.argv.index('--')+1:]
dst,src=map(lambda v:Path(v).resolve(),args[:2])
take=args[2] if len(args)>2 else 'master'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
from craft import S, chapter, font_files, lerp, object_at, seal_lettering, smooth
s=S
s.name='Two stops at zero metres'
s['edition']='v1.9.0'
s['design']='Concept models. Shophouse positions and elevator travel are illustrative only.'
s.render.engine='CYCLES'
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=3840,2160,100
s.render.fps=24
s.render.film_transparent=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.33
s.render.threads_mode='FIXED'
s.render.threads=3
s.frame_start,s.frame_end=1,768
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.35
s.cycles.max_bounces=6
s.cycles.glossy_bounces=3
s.cycles.diffuse_bounces=2
s.cycles.sample_clamp_indirect=5.
s.cycles.blur_glossy=.39
s.cycles.samples=24
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.05
s.cycles.use_denoising=True
s.world=bpy.data.worlds.new('Studio bounce')
sky=s.world.node_tree.nodes['Background']
sky.inputs['Strength'].default_value=.36
sky.inputs['Color'].default_value=(.9,.84,.82,1.)

font_files(src)
for module,label,x in (('supper','01  |  The question',0.),
                       ('shops','02  |  Three numbers',180.),
                       ('tower','03  |  Going up',360.),
                       ('keys','04  |  A tray of 49',540.)):
    if take in (module,'master'):
        chapter(label)
        __import__(module).build((x,0,0))

seal_lettering()
chapter('05  |  Cameras')
cuts=[(1,'Brioche'),(97,'1025 + 1026'),(145,'1033'),(193,'One address'),
      (289,'Ground level'),(361,'Elevator'),(421,'Cinema'),(481,'Two floors'),
      (553,'The keyboard'),(673,'A marker'),(769,'End')]


def shot(idx,q):
    """Aim in world space, horizontal extent at subject, azimuth and elevation in degrees."""
    t=.22*q+.78*smooth(q)
    if idx==0:
        v=.086*q+.914*smooth((q-.071)/.531)
        return ((-1.17+v*1.17,-.247+.3*v,2.53-.107*v),3.47+5.71*v,55-8*v,
                 -13+23*v-9*t,12+3*v,.89+.64*v,.037*(1-v))
    if idx in (1,2,3):
        import shops
        return shops.motion(idx,q)
    if idx in (4,5,6,7):
        import tower
        return tower.motion(idx,q)
    if idx==8:
        import keys
        return keys.motion(idx,q)
    return ((-1.895-.387*t,-.036,2.124+.157*t),11.83+.519*t,57,4+4*t,14-3.8*t,1.84,-.009+.009*t)


for j,((a,label),(b,_)) in enumerate(zip(cuts,cuts[1:])):
    scope=('supper', 'shops','shops','shops','tower','tower','tower','tower','keys','supper')[j]
    if take not in ('master',scope):
        continue
    data=bpy.data.cameras.new('Optics '+str(j+1))
    data.sensor_width=36
    data.clip_start=.025
    data.clip_end=2000
    data.dof.aperture_blades=9
    data.dof.use_dof=True
    cam=object_at(f'{j+1:02} • {label}',data)
    cam.rotation_mode='QUATERNION'
    marker=s.timeline_markers.new(label,frame=a)
    marker.camera=cam
    if not s.camera:
        s.camera=cam
    for f in range(a-1,b+1):
        q=min(1,max(0,(f-a)/(b-a-1)))
        aim,width,lens,az,el,F,roll=shot(j,q)
        az,el=radians(az),radians(el)
        v=Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*(width*lens/36.)
        cam.location=Vector(aim)+v
        cam.rotation_quaternion=(-v).to_track_quat('-Z','Y') @ Quaternion((0,0,1),roll)
        data.lens=lens
        data.dof.focus_distance=v.length
        data.dof.aperture_fstop=F
        for path in ['location','rotation_quaternion']:
            cam.keyframe_insert(data_path=path,frame=f)
        for path in ['lens','dof.focus_distance','dof.aperture_fstop']:
            data.keyframe_insert(data_path=path,frame=f)
s.frame_set(1)
bpy.data.orphans_purge(do_recursive=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                space.params.directory=b'//'
            elif space.type=='VIEW_3D':
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
                space.shading.light='STUDIO'
                space.shading.show_cavity=True
print('Objects',len(bpy.data.objects),'materials',len(bpy.data.materials),'paths',list(bpy.utils.blend_paths())[:10])
assert not bpy.data.libraries and not bpy.utils.blend_paths()
dst.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
