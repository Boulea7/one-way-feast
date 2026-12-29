"""Standalone read-only checks after reopening the master without any sibling files."""
from math import asin,cos,isfinite,radians,sin,sqrt,pi
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

s=bpy.context.scene
db=bpy.data
obj=bpy.data.objects
r=s.render
assert not db.libraries and not bpy.utils.blend_paths()
assert all(im.packed_file or not im.filepath for im in db.images)
assert not any(b.type=='FONT' for b in obj)
assert not db.texts and all(not b.library for b in obj)
assert (r.engine,r.fps,r.fps_base,r.resolution_x,r.resolution_y,r.resolution_percentage)==(
        'CYCLES',24,1.,3840,2160,100)
assert (s.frame_start,s.frame_end,s.frame_step)==(1,576,1)
assert s['edition']=='v1.8.1' and s.unit_settings.scale_length==1.
cuts=(1,73,145,205,289,385,481)
assert sorted(m.frame for m in s.timeline_markers)==list(cuts)
assert len(db.cameras)==7 and len({m.camera for m in s.timeline_markers})==7
assert len(obj)>365
buckets=[b for b in obj if b.instance_collection]
assert len(buckets)==4 and len({b.instance_collection for b in buckets})==1
assert len(buckets[0].instance_collection.objects)==31
assert sum(b.name.startswith('Fresh imprint') for b in obj)==2
assert all(b.name in obj for b in db.objects)
points=(('k-9e349e20ce418',20.9634495,-89.6235283),
        ('add-a2fa8a247793f',20.9646125,-89.6207479),
        ('11786131',19.16083462,-96.13155891),
        ('12296890',19.15995075,-96.13144262))
def dist(p,q):
    lat,lon=map(radians,p[1:])
    y,x=map(radians,q[1:])
    return 12742017.6*asin(sqrt(sin(.5*(lat-y))**2+cos(lat)*cos(y)*sin(.5*(lon-x))**2))
a,b,c,d=[obj[p[0]] for p in points]
s.frame_set(576)
for j,pins in enumerate(((a,b),(c,d))):
    u,v=pins
    metres=dist(*points[j*2:j*2+2])
    assert abs(metres-u.parent['geodesic_m'])<1.e-7 and v.parent==u.parent
    assert abs((u.matrix_world.translation-v.matrix_world.translation).length-metres)<.00021
    assert u['x_m']<v['x_m'] and (u['y_m']<v['y_m'])==(j==0)
    assert u.location.z==v.location.z==0.
    print('Metric test',u.name,v.name,round(metres,5),'m')
    if j==0:
        assert abs(obj['Lower seam'].dimensions.x-metres)<.001
        assert abs(obj['Route · 61300 to 61301'].scale.x-1)<.0001

def edges(o):
    corners = [o.matrix_world @ Vector(p) for p in o.bound_box]
    return min(safe(p) for p in corners)


def safe(p):
    v=world_to_camera_view(s,s.camera,p)
    assert s.camera.data.clip_start<v.z<s.camera.data.clip_end
    return min(v.x,1-v.x,v.y,1-v.y)


reports={}
def add(name,f,value):
    if name not in reports or reports[name][0]>value:
        reports[name]=value,f


last=None
for f in range(1,577):
    s.frame_set(f)
    camera=s.camera
    shot=sum(f>=k for k in cuts)
    assert camera.name==f'Take {shot:02}',(f,camera.name)
    assert camera.data.dof.use_dof and camera.data.dof.focus_distance>1.
    assert all(isfinite(t) for t in camera.location[:]+camera.rotation_quaternion[:])
    if f not in cuts:
        assert (camera.location-last).length < (18 if 205<f<385 else .89), f
    last=camera.location.copy()
    if 217<=f<=250:
        q=(f-217)/33.
        counter=.00001+.99999*q*q*(3-2*q)
        label=a.parent['geodesic_m']
        actual=obj['Route · 61300 to 61301'].scale.x
        assert abs(counter-actual)<2.e-7
        assert round(counter*label,2)==round(actual*label,2)
    if 73<=f<=144:
        add('65',f,edges(obj['65']))
    if 145<=f<=204:
        add('67',f,edges(obj['67']))
    for name,j,w in (('67 pin',a,(213,288)),('65 pin',b,(247,288)),
                     ('Veracruz query',c,(299,384)),('Veracruz site',d,(326,384))):
        if w[0]<=f<=w[1]:
            root=j.children[0]
            for k in range(16):
                phi=k*pi/8
                p=Vector((cos(phi)*22.7,sin(phi)*22.7,24.8))
                add(name,f,safe(root.matrix_world @ p))
    if 445<=f<=480:
        add('A15+A16',f,min(edges(obj[k]) for k in ('A15','A16')))
    if 500<=f<=576:
        for g in ('MÉRIDA','VERACRUZ'):
            add(g,f,edges(obj[g].children[0]))
    if f in (505,529):
        press=obj['Block press · '+('2' if f==505 else '1')]
        assert abs(press.location.z)<.0001
        assert min(next(b for b in press.parent.children if b.name.startswith('Fresh imprint')).scale)>.999

for name, (edge,frame) in reports.items():
    print(name,frame,round(edge,4))
assert min(q[0] for q in reports.values())>.015,reports
print('PASS',len(obj),'objects',len(db.meshes),'meshes',len(db.materials),'paints, 576 frames, 7 shots, 0 external files.')
