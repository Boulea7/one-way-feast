"""Cold-open verification of the supper-table shot. No builder or source tree required."""
from pathlib import Path
from math import cos, sin, radians, degrees, pi, tau
import argparse
import json
import subprocess
import sys
import time

import bpy
from mathutils import Vector
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('--labels',type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
start = time.monotonic()
s = bpy.context.scene
r, o, cam = s.render, s.objects, s.camera
assert '--disable-autoexec' in sys.argv and bpy.app.background and bpy.data.filepath
assert (s.frame_start,s.frame_end,r.fps,r.fps_base)==(1,528,24,1.)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,100)
assert r.filepath=='//frames/shot_' and r.engine=='BLENDER_EEVEE'
assert r.image_settings.file_format=='PNG' and r.image_settings.color_mode=='RGB'
assert r.image_settings.color_depth=='8' and not r.film_transparent
assert cam.data.type=='PERSP' and cam.data.dof.use_dof and r.use_motion_blur
assert 16 <= s.eevee.taa_render_samples <= 24 and s.eevee.use_fast_gi
assert not bpy.data.libraries and not bpy.data.texts
assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith('//')]
assert not bpy.utils.blend_paths(packed=False)
assert not [im.name for im in bpy.data.images
            if im.source == 'FILE' and not im.packed_file]
assert all(f.name=='Bfont Regular' or f.filepath.startswith('<builtin>') for f in bpy.data.fonts)
assert not any(v.animation_data and v.animation_data.drivers for v in o)
for im in [bpy.data.images['lacquer.png'],bpy.data.images['emboss.png']]:
    assert im.packed_file and tuple(im.size)==(8192,4096) and im.filepath=='//'+im.name
for material in bpy.data.materials:
    if material.node_tree:
        assert not any(n.type=='SCRIPT' for n in material.node_tree.nodes)
for name in ('mcd','kfc'):
    route = o['Arrive • '+name]
    assert len(route.data.splines) > 10000 and route.parent.name=='World • degrees east'
assert len([item for item in o if 'stop' in item])==10
assert o['Turntable • brioche'].parent==o['Turntable • chicken'].parent==o['Tray']
raw=subprocess.check_output(['zstd','-qdc',bpy.data.filepath])
for private in (b'/Users/',b'/home/',b'/private/',b'/var/folders/',bytes(Path.home())):
    assert private not in raw, private
del raw

dart = o['Last landing']
sheet, = dart.children
assert sheet.type=='MESH' and len(sheet.data.vertices)>100
plate = o['Magnetic seat']
pivot = o['Fork • hand']
hour = [o[f'Lift • {i:02d}'] for i in (8,12,18)]
leaves = [item for item in o if item.name.startswith('Leaf • ')]
assert len(leaves)==13
expected = [31,28,31,30,31,30,31,31,30,31,30,31,31]
offset = 2
for leaf, size in zip(sorted(leaves,key=lambda v: -v.children[0].location.z), expected):
    sheet0,=leaf.children
    columns=sorted([v for v in sheet0.children if v.name.startswith('Dates')],
                   key=lambda v:v.location.x)
    assert len(columns)==7
    for day,item in enumerate(columns):
        for row,text in enumerate(item.data.body.split('\n')):
            number=7*row+day+1-offset
            assert text==(str(number) if 1<=number<=size else '')
    offset=(offset+size)%7
lights = [o[f'Year {i:02d}'] for i in range(1,61)]
markers={m.frame:m.name for m in s.timeline_markers}
assert {1,83,90,104,136,168,191,276,287,311,385,528} <= set(markers)
size = len(sheet.data.vertices)
corners = np.ones((size,4),dtype=np.float64)
xyz = np.empty(size*3,dtype=np.float32)
sheet.data.vertices.foreach_get('co', xyz)
corners[:,:3] = xyz.reshape(-1,3)
assert abs(xyz.reshape(-1,3)[:,2].min()+.062) < 2e-5
assert abs(np.ptp(corners[:,0])-1) < 1e-5
assert np.ptp(corners[:,1])>.5
front = np.array([(x,y,z,1) for x in (-.555,.555) for y,z in
                  ((-1.484,.946),(-2.037,.366))]).T
dial = np.array([(2.43*cos(t),2.43*sin(t),.34,1) for t in np.arange(100)*tau/100]).T
bounds = {'calendar':[],'plane':[],'title':[],'watch':[]}
points=[]
worst=0
lit=0
angle=None
def project(matrix, v):
    clip = matrix@v
    if clip.ndim==1:
        return [round((1+clip[0]/clip[3])*1920,2),round((1-clip[1]/clip[3])*1080,2)]
    assert np.all(clip[3]>0)
    return np.column_stack(((1+clip[0]/clip[3])*1920,(1-clip[1]/clip[3])*1080))


def extent(v):
    a=np.concatenate(v)
    return np.round(np.r_[a.min(axis=0),a.max(axis=0)],1).tolist()


def sample(item, matrix):
    bbox = np.array([(*pt,1) for pt in item.bound_box]).T
    return project(matrix@np.asarray(item.matrix_world),bbox)


# Test each saved frame, including the continuous tilt on the way out.
for f in range(1,529):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    p=np.asarray(cam.calc_matrix_camera(dg,x=3840,y=2160)@cam.matrix_world.inverted())
    now=cam.rotation_quaternion.copy()
    if angle is not None:
        worst=max(worst,degrees(angle.rotation_difference(now).angle))
    angle=now
    world=np.asarray(sheet.matrix_world)@corners.T
    bottom=world[2].min()
    assert bottom>=.5308,(f,bottom)
    if f<=184:
        bounds['plane'].append(project(p,world))
    if f>=83:
        assert abs(bottom-.531)<.00014,(f,bottom)
        assert abs(dart.rotation_euler.z-pivot.rotation_euler.z) < .001
    if f>=90:
        assert abs(dart.location.x)+abs(dart.location.y)<1e-6
        assert abs(plate.matrix_world.translation.z+.005-bottom)<1e-5
    if 9<=f<=25:
        # Test the folded wings, not just the fuselage, against the jambs.
        for x in (-6.438,-1.823,1.33):
            assert not np.any((abs(world[0]-x)<.118)&(abs(world[1]-6.704)<.18)),(f,x)
    if f<=113:
        for x,y,radius,top in ((-1.607,.057,.5,.8),(0,1.606,.52,1.13)):
            assert not np.any(((world[0]-x)**2+(world[1]-y)**2<radius**2)&(world[2]<top)),f
    for lift, frame, a in zip(hour,(104,136,168),(-180,-270,-360)):
        if f==frame+12:
            assert abs(lift.location.z-.224)<1.e-5
            assert abs(degrees(dart.rotation_euler.z)-a)<.05
            x,y=project(p,[*lift.matrix_world.translation,1.])
            assert 600<x<3550 and 350<y<1730,(f,x,y)
        if f==frame-5:
            assert abs(lift.location.z-.074)<1.e-5
    if 190<=f<=287:
        count=sum(v.color[3]>.5 for v in lights)
        assert count>=lit
        lit=count
    if f==189:
        assert max(v.color[3] for v in lights)==0
    if f==287:
        assert lit==60
        assert sum(abs(degrees(v.rotation_euler.x)+226)<.05 for v in leaves)==12
    if 203<=f<=252:
        bounds['calendar'].append(project(p,front))
    if f>=385:
        bounds['watch'].append(project(p,dial))
        for name in ('Enamel lip','Atlas • 1:10m','Glazed sesame crown',
                     'Candy stripe carton','Full moon'):
            bounds['title'].append(sample(o[name],p))
    if args.labels:
        if f<100:
            anchor=project(p,[*dart.location,1.])
        elif f<191:
            lift=hour[0 if f<125 else 1 if f<157 else 2]
            anchor=project(p,[*(lift.matrix_world.translation+Vector((0,0,.32))),1.])
        elif f<267:
            anchor=project(p,[0,-1.77,.675,1.])
        elif f<338:
            anchor=project(p,[0,0,.63,1.])
        else:
            anchor=project(p,[*o['Meridian • axle'].location,1.])
        points.append(dict(f=f,anchor=anchor))
assert worst<3.2,worst
limits={k:extent(v) for k,v in bounds.items()}
print('4K bounds, top-left origin',limits)
print('Peak camera rotation per frame',worst)
for name,box in limits.items():
    x,y,right,bottom=box
    assert x>0 and y>0 and right<3840 and bottom<2160,(name,box)
    if name=='title':
        assert x>1740 and bottom<1820
    if name=='watch':
        assert y>1180 and bottom<1820
assert abs(degrees(o['World • degrees east'].rotation_euler.z)+127)<.01
if args.labels:
    args.labels.write_text(json.dumps(dict(width=3840,height=2160,origin='top-left',fps=24,
        frames=points,bounds=limits,markers=markers),ensure_ascii=False,separators=(',',':'))+'\n')
print('Verified packed atlas, clock, 12 page turns, 3 meals and all 528 frames in '
      f'{time.monotonic()-start:.2f}s.')
