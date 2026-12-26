"""Inspect saved animation without evaluating any external scripts or drivers."""
import argparse
import json
from math import pi
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roads import Plate

parser=argparse.ArgumentParser()
parser.add_argument("--uhd",type=int,nargs="+",default=[])
parser.add_argument("--preview",type=int,nargs="+",default=[])
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
work=Path(bpy.data.filepath).parent
s=bpy.context.scene
r=s.render
assert "--disable-autoexec" in sys.argv
assert (s.frame_start,s.frame_end,r.fps,r.fps_base)==(1,384,24,1)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,100)
assert (r.pixel_aspect_x,r.pixel_aspect_y)==(1,1)
assert r.filepath=="//frames/shot_####" and r.engine=="BLENDER_EEVEE"
assert (r.image_settings.file_format,r.image_settings.color_mode,r.image_settings.color_depth)==("PNG","RGB","8")
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert not bpy.data.texts
assert all(not o.animation_data or not o.animation_data.drivers for o in s.objects)
plates={k:Plate(k) for k in "BDG"}
anchors={}
for k,plate in plates.items():
    for field in ("store","street","near","cut","roof","dial"):
        name=k+"."+field
        ob=s.objects[name]
        v=complex(*ob.location.xy)
        if field in ("store","near","street"):
            assert abs(v-getattr(plate,field))<.00001
        if field=="cut":
            assert abs(v-sum(plate.cut)/2)<.00001
        anchors[name]=ob

car=s.objects["D • turning"]
frames=[]
trajectory=[]
a,b=plates["D"].cut
before=None
for f in range(1,385):
    s.frame_set(f)
    row={}
    for name,ob in [*anchors.items(),("car",car)]:
        p=world_to_camera_view(s,s.camera,ob.matrix_world.translation)
        x,y=round(p.x*3840,2),round((1-p.y)*2160,2)
        visible=p.z>0 and 0<=x<3840 and 0<=y<2160 and ob.scale.x>.0001
        row[name]=[x,y,visible]
    frames.append(row)
    if 105<=f<=209 or 362<=f<=384:
        xs=[row[k+".dial"][0] for k in "BDG"]
        assert 400<xs[0]<xs[1]<xs[2]<3440
    if 225<=f<=340:
        xy=complex(*car.location.xy)
        x,y,v=row["car"]
        assert v and 80<x<3760 and y<1810,(f,x,y)
        angle=car.rotation_euler.z
        if before:
            assert abs(before[0]-xy)<.145 and abs(angle-before[1])<.22,(f,angle)
        before=xy,angle
        u=(xy-a)/(b-a)
        if 277<=f<=301:
            assert abs(xy-b)<.00001
        if 0<=u.real<=1:
            assert abs(u.imag)<.00001
        trajectory.append((f,u.real,angle))
assert abs(trajectory[301-225][2]-trajectory[277-225][2]-pi)<.00001
for (f,t,_),(_,q,_) in zip(trajectory,trajectory[1:]):
    assert t<=q+.00001 if f<277 else t>=q-.00001
for level in [0,.5,.999]:
    crossings=[f for (f,t,_),(_,q,_) in zip(trajectory,trajectory[1:]) if (t-level)*(q-level)<0]
    assert len(crossings)==2,(level,crossings)
    print("D",level,"Crossings",crossings)
doc={"fps":24,"size":[3840,2160],"start":1,"offset_s":76,
     "events":{m.frame:m.name for m in sorted(s.timeline_markers,key=lambda m:m.frame)},
     "frames":frames}
(work/"labels.json").write_text(json.dumps(doc,separators=(",",":"),allow_nan=False,ensure_ascii=False)+"\n")
print("Verified",len(s.objects),"objects,",len(frames),"frames")
for f in (1,49,134,206,277,316,378):
    print(f,[frames[f-1][k+".dial"] for k in "BDG"],frames[f-1]["car"])
for kind,ids in [("uhd",args.uhd),("preview",args.preview)]:
    if kind=="preview":
        r.resolution_percentage=33
        s.eevee.taa_render_samples=8
    for f in ids:
        s.frame_set(f)
        r.filepath=str(work/f"{kind}_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
