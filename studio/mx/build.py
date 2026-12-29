"""Assemble the six sets and seven shots of ¿Una o dos? in Blender 5.3."""
from math import sin, cos, pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
args = sys.argv[sys.argv.index('--')+1:]
src, dst = (Path(a).resolve() for a in args[:2])
take = args[2] if len(args)>2 else 'master'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0

from craft import (S, chapter, font_files, key, lerp, object_at, seal_lettering, smooth)

s=S
s.name='¿Una o dos?  ·  México'
s['edition']='v1.8.1'
s['credit']='Fuente: INEGI, DENUE mayo 2026. Streets © OpenStreetMap contributors, ODbL 1.0.'
s['units']='1 metre per Blender unit. Facades, counter and street furniture are illustrative.'
s.render.engine='CYCLES'
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=3840,2160,100
s.render.fps=24
s.render.film_transparent=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.30
s.render.threads_mode='FIXED'
s.render.threads=2
s.frame_start,s.frame_end=1,576
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.22
s.cycles.max_bounces=5
s.cycles.glossy_bounces=3
s.cycles.diffuse_bounces=2
s.cycles.sample_clamp_indirect=4.
s.cycles.blur_glossy=.36
s.cycles.samples=24
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.05
s.cycles.use_denoising=True
s.world=bpy.data.worlds.new('Morning sky')
world=s.world.node_tree
sky=world.nodes['Background']
sky.inputs['Strength'].default_value=.59
rays=world.nodes.new('ShaderNodeLightPath')
mix=world.nodes.new('ShaderNodeMixRGB')
mix.inputs[1].default_value=(.63,.746,1.,1.)
mix.inputs[2].default_value=(.51,1.27,1.93,1.)
world.links.new(rays.outputs['Is Camera Ray'],mix.inputs[0])
world.links.new(mix.outputs[0],sky.inputs[0])


def light(name,at,target,color,energy,size,sun=False):
    l=bpy.data.lights.new(name,'SUN' if sun else 'AREA')
    l.color,l.energy=color,energy
    if sun:
        l.angle=size
    else:
        l.shape='DISK'
        l.size=size
    ob=object_at(name,l,at)
    ob.rotation_euler=(Vector(target)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return ob


font_files(src)
chapter('00  |  Morning')
light('Gulf sun',(-7,-4,10),(0,0,0),(1,.84,.62),4.78,radians(4.2),True)
if take in ('calle','master'):
    import calle
    for i in (0,1):
        chapter(['01  |  Piñatas','02  |  Calle 67'][i])
        calle.build(i)
        light('Warm bounce',(90*i+4,-10,8),(90*i,-1,2),(1,.89,.71),1020.,12.)
        light('Skylight',(90*i-4,6,15),(90*i,0,3),(.89,.957,1),2140.,8.)
if take in ('map','master'):
    import relief
    chapter('03  |  Mérida')
    relief.build('merida',src,(0.,1000.,0))
    chapter('04  |  Veracruz')
    relief.build('veracruz',src,(1000.,1000.,0))
if take in ('desk','master'):
    import counter
    basket=counter.sculpture()
    chapter('05  |  Plaza Cristal')
    counter.counter(basket)
    light('Softbox · food court',(180,-4.,5.01),(180.,-1.,1.63),(1,.82,.66),151.,6.73)
    light('Header',(180,-.38,2.865),(180,-1.12,1.21),(1,.91,.75),73.,2.54)
    chapter('06  |  Counting desk')
    counter.ledger(basket)
    light('Bounce · printing',(271,3.13,3.715),(270,0,.1),(1,.91,.78),202.,5.)
    light('Back edge',(267.,3.3,3.25),(267.,0,.7),(1,.76,.47),109.,3.6)

seal_lettering()
chapter('07  |  Seven cameras')
for frame,marker in [(1,'01    Fruta'),(73,'02    Piñatas  ·  1397'),(145,'03    Centro  ·  1129'),
                     (205,'04    Dos paradas  ·  316.34 m'),(289,'05    Dos fichas  ·  99.04 m'),
                     (385,'06    Plaza Cristal  ·  1439'),(481,'07    El recuento')]:
    s.timeline_markers.new(marker,frame=frame)


def shot(t):
    if t<=72:
        a=(t-1)/71
        q=.12*a+.88*smooth((a-.36)/.625)
        r=smooth((a-.47)/.497)
        return ((-5.22+.57*a+1.13*q,-4.48-1.56*a-1.43*q,1.22+2.11*q),
                (-4.72-.24*a+.71*q,-2.53+.44*r,1.224+.21*q+2.047*r), 70-8*q,.0055+.002*q, -.051+.069*q)
    if t<=144:
        a=(t-73)/71
        q=.33*a+.67*smooth(a)
        return ((-8.32+8.65*q,-13.73-5.57*q,2.36+3.41*q),
                (-.243+.415*q,-.87,3.13-.156*q), 43-6*q,.0042, -.02+.02*q)
    if t<=204:
        a=(t-145)/59
        q=.54*a+.46*smooth(a)
        return ((98.81-6.1*q,-12.21-5.57*q,3.09+5.84*q),
                (90.69-.93*q,-1.,2.64+.094*q),41.-3.5*q,.0035,.016*(1-q))
    if t<=288:
        q=(t-205)/83
        v=.124*q+.876*smooth((t-205)/58)
        spin=-.344+.393*v
        a=93*(1-v)
        aim=Vector((-a,1000.-40*(1-v),6.+4*v))
        arm=Vector((sin(spin),-cos(spin),0))*(322-182*v)
        arm.z=480+245*v
        return (tuple(aim+arm),tuple(aim),55.-8.*v,.0031,.026*(1-v))
    if t<=384:
        q=(t-289)/95
        v=.225*q+.775*smooth(q)
        spin=-1.228+.392*v
        aim=Vector((994.+6*v,1012.-12*v,4.))
        arm=Vector((sin(spin),-cos(spin),0))*(222-135*v)
        arm.z=241+74*v
        return (tuple(aim+arm),tuple(aim),49+2*v,.0042,0)
    if t<=480:
        q=(t-385)/95
        v=.086*q+.914*smooth((q-.039)/.605)
        a=smooth((q-.075)/.501)
        return ((178.87+1.14*v+1.32*sin(pi*v),-3.47-11.14*v,1.744+1.127*v),
                (179.88+.12*a,-1.46-.46*a,1.255+1.166*a),64.-26.95*v,.0128-.005*v,-.022*(1-v))
    q=(t-481)/95
    v=.217*q+.783*smooth(q)
    return ((270.17-.17*v,-2.401+2.338*v,8.50+1.054*v),
            (270,0,.074),48.-.6*v,.0201,.022*(1-v))


# Independent animated cameras prevent shutter samples at a cut from blending sets.
cuts=(1,73,145,205,289,385,481,577)
for no,(a,b) in enumerate(zip(cuts,cuts[1:]),1):
    data=bpy.data.cameras.new('Lens '+str(no))
    data.sensor_width=36
    data.clip_start=.045
    data.clip_end=2700
    data.dof.aperture_blades=9
    data.dof.use_dof=True
    cam=object_at(f'Take {no:02}',data)
    cam.rotation_mode='QUATERNION'
    marker=next(m for m in s.timeline_markers if m.frame==a)
    marker.camera=cam
    if no==1:
        s.camera=cam
    for f in range(a-1,b+1):
        eye,aim,lens,focus,roll=shot(max(a,min(b-1,f)))
        at=Vector(aim)-Vector(eye)
        cam.location=eye
        rot=at.to_track_quat('-Z','Y')
        from mathutils import Quaternion
        cam.rotation_quaternion=rot @ Quaternion((0,0,1),roll)
        data.lens=lens
        data.dof.focus_distance=at.length
        data.dof.aperture_fstop=focus*100
        for p in ['location','rotation_quaternion']:
            cam.keyframe_insert(data_path=p,frame=f)
        for p in ['lens','dof.focus_distance','dof.aperture_fstop']:
            data.keyframe_insert(data_path=p,frame=f)
s.frame_set(1)
# Blender keeps a reusable source-path record even on appended data.
# Remap each referenced ID once, preserving all of its collection instances.
for store in (bpy.data.collections,bpy.data.meshes,bpy.data.materials):
    for old in list(store):
        if old.library_weak_reference is None:
            continue
        label,new=old.name,old.copy()
        old.user_remap(new)
        store.remove(old)
        new.name=label
for lib in list(bpy.data.libraries):
    assert not lib.users_id
    bpy.data.libraries.remove(lib)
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
print('Objects',len(bpy.data.objects),'paths',list(bpy.utils.blend_paths())[:10])
assert not bpy.data.libraries and not bpy.utils.blend_paths()
dst.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
