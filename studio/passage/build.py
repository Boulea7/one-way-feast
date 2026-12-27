"""Over the rim. Build the self-contained, data-timed 44-second planetary chapter."""
import argparse
from math import atan2, cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/"origami"))
from craft import make_plane
from course import CHAPTERS, R, check, direction, manifest, mix, smooth, voyages


parser=argparse.ArgumentParser()
parser.add_argument("art",type=Path)
parser.add_argument("--samples",type=int,default=18)
parser.add_argument("--preview")
parser.add_argument("--scale",type=int,default=25)
parser.add_argument("--tag",default="rush")
parser.add_argument("--no-save",action="store_true")
opt=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
art=opt.art.resolve()
folder=art/"passage"
folder.mkdir(exist_ok=True,parents=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
import setpiece as sp
s=bpy.context.scene
s.name="Three flights / three itineraries"
s.frame_start,s.frame_end=1,1056
s.view_settings.view_transform="AgX"
s.view_settings.look="AgX - Medium High Contrast"
s.view_settings.exposure=.27
rd=s.render
rd.engine="BLENDER_EEVEE"
rd.fps=24
rd.fps_base=1.
rd.resolution_x,rd.resolution_y=3840,2160
rd.resolution_percentage=100
rd.filepath="//frames/shot_"
rd.threads_mode="FIXED"
rd.threads=2
rd.image_settings.file_format="PNG"
rd.image_settings.color_mode="RGB"
rd.image_settings.color_depth="8"
rd.image_settings.compression=15
rd.film_transparent=False
rd.use_motion_blur=True
rd.motion_blur_shutter=.265
ee=s.eevee
ee.taa_render_samples=opt.samples
ee.shadow_pool_size="1024"
ee.shadow_ray_count=2
ee.shadow_step_count=7
ee.motion_blur_steps=1
ee.use_fast_gi=True
ee.fast_gi_method="AMBIENT_OCCLUSION_ONLY"
ee.fast_gi_distance=.42
ee.fast_gi_ray_count=2
ee.bokeh_max_size=96

sp.group("01 • Clockwork and silk")
sp.prepare()
sp.rig()
sp.planetarium()
sp.group("02 • Engraved atlas")
sphere=sp.item("Ceremonial axis")
sphere.rotation_mode="QUATERNION"
sp.globe_textures(art,sphere)
sp.dawn_wisps(sphere)
sp.group("03 • Aeroplane and camera")
pilot=make_plane(sp.layer,sphere,"Air mail / one folded sheet")
pilot.rotation_mode="QUATERNION"
body=pilot.children[0]
camera=sp.item("Transit",bpy.data.cameras.new("Cooke • animated prime"))
camera.rotation_euler=(pi/2,0,0)
s.camera=camera
lens=camera.data
lens.sensor_fit="HORIZONTAL"
lens.sensor_width=36
lens.clip_start=.024
lens.clip_end=130
lens.dof.use_dof=True
lens.dof.aperture_blades=8
lens.dof.aperture_ratio=1.13
Z=Vector((0.,0.,1.))
V=Vector
plans=[]
oldrot,oldpilot=None,None


def key_pose(frame,target,eye,up,focal,stop,offset=.12,top=.018,roll=0,fd=None):
    """Rig attached to a real look-at basis; roll is around the optical axis."""
    global oldrot
    front=(target-eye).normalized()
    right=front.cross(up).normalized()
    vertical=right.cross(front).normalized()
    rotation=Matrix((right,front,vertical))
    if roll:
        rotation=Matrix.Rotation(roll,3,'Y')@rotation
    q=rotation.to_quaternion()
    if oldrot is not None and q.dot(oldrot)<0:
        q.negate()
    assert abs(q.magnitude-1)<.0001
    oldrot=q
    distance=(target-eye).length
    sp.set_at(sphere,"location",frame,-(rotation@target))
    sp.set_at(sphere,"rotation_quaternion",frame,q)
    sp.set_at(camera,"location",frame,(0,-distance,0))
    sp.set_at(lens,"lens",frame,focal)
    sp.set_at(lens,"shift_x",frame,-offset)
    sp.set_at(lens,"shift_y",frame,top)
    sp.set_at(lens.dof,"aperture_fstop",frame,stop)
    sp.set_at(lens.dof,"focus_distance",frame,distance if fd is None else fd)
    return distance,rotation


def basis(d):
    east=Z.cross(d).normalized()
    return east,d.cross(east).normalized()


def animate(plan,departure,terminal):
    global oldpilot
    brand=plan.which
    start=plan.start
    is_joint=brand=="both"
    mcd=brand=="mcd"
    departure_normal=V(plan.u[0])
    arrival=V(plan.u[-1])
    landing=next(f for f,d in enumerate(plan.ticks,1) if d>=plan.maximum)
    for anchor,keys in [
        (departure,[(0,.00001),(1,.52),(10,1.03),(14,1.),(plan.spans["depart"][1],1.),
                    (plan.spans["depart"][1]+1,.00001)]),
        (terminal,[(0,.00001),(landing-7,.00001),(landing+3,1.075),(landing+9,1.),
                   (len(plan.ticks),1.),(len(plan.ticks)+1,.00001)])]:
        for relative,v in keys:
            sp.set_at(anchor,"scale",start+relative-1,(v,)*3)
    # These explicit cuts also switch off the motion shutter at either side of each cut.
    cuts=set()
    for name,(a,b) in plan.spans.items():
        f0=a+start-1
        s.timeline_markers.new(brand+" • "+name,frame=f0)
        cuts.update([a,b])
    for local in range(1,len(plan.ticks)+1):
        name,t=plan.shot(local)
        f=local+start-1
        pos,i,reached,progress=plan.sample(local)
        p=V(pos)
        state=p.normalized()
        sp.set_at(rd,"motion_blur_shutter",f,0. if local in cuts else .12 if name=="spin" else .265)
        if name=="depart":
            east,north=basis(departure_normal)
            azimuth=radians({"kfc":-50+57*t,"mcd":62-49*t,"both":-34-45*t}[brand])
            side=east*cos(azimuth)+north*sin(azimuth)
            altitude=mix(.87 if mcd else .51,1.28 if mcd else .8,smooth(t))
            look=departure_normal*(R+.163)
            dist=(1.31 if not is_joint else 1.52)+.43*smooth(t)
            eye=look+dist*(side*cos(altitude)+departure_normal*sin(altitude))
            up=departure_normal
            key_pose(f,look,eye,up,45 if mcd else 48,4.,.112,.012,.075*sin(t*pi))
        elif name in ("pacific","atlantic"):
            # Align the nose with the lifted great-circle thread. Use the segment
            # being completed at its exact arrival frame, never the next bearing.
            j=int(plan.longest if name=="atlantic" else plan.ahead)
            a,b=V(plan.u[j-1]),V(plan.u[j])
            plane=a.cross(b).normalized()
            run=plane.cross(state).normalized()
            along=max(0,min(1,(plan.ticks[local-1]-plan.d[j-1])/plan.arc[j]))
            slope=atan2(R*1.16*(1-2*along),p.length)
            tangent=run*cos(slope)+state*sin(slope)
            up=tangent.cross(plane).normalized()
            roll=sin(pi*along)*(.16*sin(t*pi*2.3)-.11)
            middle=Matrix((tangent,plane,up)).transposed()@Matrix.Rotation(roll,3,"X")
            q=middle.to_quaternion()
            if oldpilot is not None and q.dot(oldpilot)<0:
                q.negate()
            oldpilot=q
            size=.405 if name=="atlantic" else .37
            # Vertical clearance protects the wing tips throughout the bank.
            location=p+state*(.088+.096*(2*along-1)**2)
            sp.set_at(pilot,"location",f,location)
            sp.set_at(pilot,"rotation_quaternion",f,q)
            sp.set_at(pilot,"scale",f,(size,)*3)
            if name=="atlantic":
                angle=radians(-118+72*smooth(t))
                height=.62+.55*sin(t*pi)
                radius=2.57+1.81*sin(t*pi)
                focal=46.
            elif is_joint:
                angle=radians(-148+101*t)
                height=.41+.28*sin(t*pi)
                radius=1.01+2.52*smooth(t)
                focal=38.
            elif mcd:
                angle=radians(-21-126*smooth(t))
                height=1.06-.47*t
                radius=2.84-.97*sin(t*pi)
                focal=51.
            else:
                angle=radians(-139+85*smooth(t))
                height=.31+.51*t
                radius=1.26+1.69*t
                focal=42.
            aim=location-state*.04+tangent*.048
            eye=aim+radius*((run*cos(angle)+plane*sin(angle))*cos(height)+state*sin(height))
            key_pose(f,aim,eye,state,focal,5.5,.089,.011,-.072*cos(t*pi))
        elif name=="spin":
            # Look east over the KFC itinerary, west over the other two.
            l0,l1=((-120.,156.) if brand=="kfc" else (-158.,-413.) if mcd else (-164.,-425.))
            lon=mix(l0,l1,.55*t+.45*smooth(t))
            lat=17+15*sin(pi*t)-24*smooth((t-.58)/.42)
            if mcd:
                lat=-13+50*sin(t*pi)
            elif is_joint:
                lat=-2+42*sin(t*pi*.94)
            facing=V(direction(lat,lon))
            focal=42+9*sin(t*pi)
            half=36/focal*.5625*.5
            zoom=(.87 if not is_joint else .91)+.26*(1-smooth(t/.31))
            radius=R*((1/half/zoom)**2+1)**.5
            east,north=basis(facing)
            lean=radians((-9+20*t) if mcd else (16-29*t))
            look=V((0,0,0))
            key_pose(f,look,facing*radius,Z,focal,8.3,.147,.004,lean,radius-R)
        else:
            east,north=basis(arrival)
            u=smooth(t*.89+.08)
            bearing=(radians(-82+64*u) if not mcd else radians(139+41*u))
            toward=east*cos(bearing)+north*sin(bearing)
            height=.57+.31*(1-u)
            near=1.86 if is_joint else 2.3
            dist=mix(6.12,near,smooth((t+.1)/1.14))
            aim=arrival*(R+.13)
            eye=aim+dist*(toward*cos(height)+arrival*sin(height))
            key_pose(f,aim,eye,arrival,46.5,6.3,.127,.01,-.096*(1-t))
        active=name in ("pacific","atlantic")
        for prop in ("hide_viewport","hide_render"):
            if local in cuts:
                sp.set_at(body,prop,f,not active)


for n,plan in enumerate(voyages(),4):
    print("Chart",plan.which,check(plan),flush=True)
    sp.group(str(n).zfill(2)+" • "+plan.which.upper())
    sp.filaments(plan,sphere)
    dep=sp.beacon(plan,sphere,0)
    arr=sp.beacon(plan,sphere,-1)
    animate(plan,dep,arr)
    plans.append(plan)

s.frame_set(190)
s["source"]="data/revised • actual order • graphic arcs raised for clarity"
s["flight"]="Time-lapse • never a transport schedule"
s["coverage"]="© OpenStreetMap contributors • ODbL • Natural Earth • see NOTICE.txt"
(folder/"journey.json").write_text(manifest(plans),encoding="utf-8")
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=="FILE_BROWSER" and space.params:
                space.params.directory = b"//"
        if area.type=="VIEW_3D":
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.shading.color_type="MATERIAL"
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.file.pack_all()
if not opt.no_save:
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"shot.blend"),compress=True)
if opt.preview:
    rd.resolution_percentage=opt.scale
    for f in map(int,opt.preview.split(",")):
        s.frame_set(f)
        rd.filepath=str(folder/(opt.tag+"_"+str(f).zfill(4)+".png"))
        bpy.ops.render.render(write_still=True)
