"""Cold-open QA. Validate baked animation and optionally render still frames only."""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

begin=time.monotonic()
parser=argparse.ArgumentParser()
parser.add_argument('frames',type=int,nargs='*')
parser.add_argument('--scale',type=int,default=100)
parser.add_argument('--samples',type=int)
parser.add_argument('--prefix',default='uhd')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
scene=bpy.context.scene
objects=scene.objects
cam=scene.camera
render=scene.render
assert bpy.app.background and '--disable-autoexec' in sys.argv
assert (scene.frame_start,scene.frame_end,render.fps,render.fps_base)==(1,288,24,1.)
assert (render.resolution_x,render.resolution_y,render.resolution_percentage)==(3840,2160,100)
assert render.engine=='BLENDER_EEVEE' and render.filepath=='//frames/shot_'
assert 16<=scene.eevee.taa_render_samples<=24 and render.use_motion_blur
assert render.image_settings.file_format=='PNG' and render.image_settings.color_mode=='RGB'
assert render.image_settings.color_depth=='8'
assert cam.data.type=='PERSP' and cam.data.dof.use_dof
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert not [i for i in bpy.data.images if i.source=='FILE']
assert not bpy.data.texts and not any(ob.type=='FONT' for ob in objects)
assert all(not ob.animation_data or not ob.animation_data.drivers for ob in objects)
source=Path(bpy.data.filepath)
assert source.name=='shot.blend'
work=source.parent
assert source.stat().st_size<100_000_000
raw=subprocess.check_output(['zstd','-qdc',str(source)])
for pattern in (b'/Users/',b'/private/',b'/home/',b'/var/folders/',bytes(Path.home())):
    assert pattern not in raw,pattern
del raw

car=objects['Frost · 4×4']
coach=objects['Frost · Coachwork']
wheels=[o for o in car.children if o.name.startswith('Frost · Tyre')]
assert len(wheels)==4
gull=objects['Whitecap · lead gull']
sea=objects['Trade winds · Sea']
assert len(sea.data.shape_keys.key_blocks)==9
assert sum(o.name.startswith('Trade-wind palm') for o in objects)>=20
assert sum(o.name.startswith('Spindrift · ') for o in objects)>=7
assert objects['A longboard for the trip'].parent==coach

# The sea-height bound follows from the lengths of the two quadrature
# coefficients, independent of exact lens position and phase.
swell=.126+.092+.061+.029
sea_level=-10.5
static_prefix=('Trade-wind palm','Scree and sand','Lava stacks','The pocket beach',
               'Rain-cut ridgelines','Laurel crowns','Red hibiscus','Wave-profile steel')
intersections=[]
scene.frame_set(1)
trees=[]
for ob in scene.objects:
    if ob.name.startswith(static_prefix):
        b=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
        assert ob.matrix_world==ob.matrix_world.Identity(4)
        trees.append((ob.name,b))

last=None
max_turn=0.
max_speed=0.
min_clear=999.
min_sea=999.
min_gull=999.
stats=[]
worst_slip=0.
centres={'car':[],'gull':[]}
def xy(p):
    q=world_to_camera_view(scene,cam,p)
    if q.z<=0: return None
    return [round(q.x*3840,2),round((1.-q.y)*2160,2)]

def check_view(f,name,pos):
    pt=xy(pos)
    assert pt and 0<pt[0]<3840 and 0<pt[1]<2160,(f,name,pt)
    centres[name].append(pt)
    v=pos-cam.location
    for label,b in trees:
        point,n,i,d=b.ray_cast(cam.location,v.normalized(),v.length)
        if i is not None: intersections.append((f,label,name))

for f in range(1,289):
    scene.frame_set(f)
    eye=cam.matrix_world.translation.copy()
    rot=cam.rotation_quaternion.copy()
    pos=coach.matrix_world@V((0.,0.,1.))
    bird=gull.matrix_world.translation.copy()
    tyres=[(w.matrix_world.translation.copy(),w.rotation_euler.y) for w in wheels]
    for i,w in enumerate(wheels):
        assert abs(tyres[i][0].z-.4)<1e-5
        assert abs(w.rotation_euler.z)<.137
        if w.location.x<0: assert abs(w.rotation_euler.z)<1e-6
        if last:
            dist=(tyres[i][0]-last[2][i][0]).length
            rolled=.40*(tyres[i][1]-last[2][i][1])
            worst_slip=max(worst_slip,abs(rolled-dist))
            assert abs(rolled-dist)<.0001,(f,i,rolled,dist)
    if last:
        delta=math.degrees(last[1].rotation_difference(rot).angle)
        assert delta<2.1,(f,delta)
        max_turn=max(max_turn,delta)
        speed=(eye-last[0]).length*24
        assert 8.<speed<23.,(f,speed)
        max_speed=max(max_speed,speed)
    assert cam.data.dof.focus_distance>2.4
    min_sea=min(min_sea,eye.z-sea_level-swell)
    for label,b in trees:
        hit,n,index,d=b.find_nearest(eye,2.0)
        if hit is not None: min_clear=min(min_clear,d)
        if 108<=f<=262:
            hit,n,index,d=b.find_nearest(bird,2.)
            if hit is not None: min_gull=min(min_gull,d)
    if f<=104: check_view(f,'car',pos)
    if 111<=f<=257: check_view(f,'gull',bird)
    stats.append({'frame':f,'car':xy(pos) if f<=115 else None,
                  'gull':xy(bird) if 104<=f<=268 else None})
    last=(eye,rot,tyres)
print('Frame-to-frame camera turn, degrees',round(max_turn,4))
print('Peak camera speed, m/s',round(max_speed,3))
print('Distance error per tyre, m',round(worst_slip,7))
print('Nearest static surface to camera and gull, m (2 m search radius)',min_clear,min_gull)
print('Minimum camera clearance above highest possible swell, m',min_sea)
print('Occlusion candidates',intersections)
for name,data in centres.items():
    print('Subject centre in pixels',name,[(round(min(v)),round(max(v))) for v in zip(*data)])
assert min_clear>.32 and min_gull>.65 and min_sea>.78
assert not intersections,intersections
(work/'labels.json').write_text(json.dumps({'origin':'top-left','size':[3840,2160],
                       'frames':stats},ensure_ascii=False,indent=2)+'\n')
print('Verified',source.stat().st_size,'bytes',len(objects),'objects in',
      round(time.monotonic()-begin,2),'s',flush=True)

render.resolution_percentage=args.scale
if args.samples: scene.eevee.taa_render_samples=args.samples
for f in args.frames:
    assert 1<=f<=288
    scene.frame_set(f)
    render.filepath=f'//{args.prefix}_{f:04d}.png'
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print('Frame',f,'cost incl. output',round(time.monotonic()-t,3),'s',flush=True)
