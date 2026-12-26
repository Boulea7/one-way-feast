"""Export compositor anchors from the evaluated Blender camera."""
import json
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

KEYS=['car','D','r0','r1','r2','r3','split','join','old','via']


def project(scene,p,active=True):
    x,y,depth=world_to_camera_view(scene,scene.camera,Vector(p))
    shown=active and 0<=x<=1 and 0<=y<=1 and depth>scene.camera.data.clip_start
    return [round(3840*x,2),round(2160*(1-y),2),bool(shown)]


def save(scene,work,g,motion,relief):
    rows=[]
    cut=int(motion['cut'])
    objects=scene.objects
    local=objects['Local scale'].scale.x
    arcs=[]
    for name in ('original','west'):
        pts=g[name]
        d=np.r_[0.,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
        arcs.append((d/d[-1],pts))
    for f in range(1,769):
        scene.frame_set(f)
        row={name:[0,0,False] for name in KEYS}
        def point(k,xyz,active=True):
            row[k]=project(scene,np.array(xyz)*local,active)
        def anchor(k,name,active=True):
            row[k]=project(scene,objects[name].matrix_world.translation,active)
        if f<cut:
            car=motion['car'][f-1]
            point('car',(*car,1.99),f<556)
            point('D',(*g['stop'],1.23),182<=f<558)
            if f<=480:
                for i,p in enumerate(g['arc']):
                    repeated=f>=337+i*12
                    uncovered=np.linalg.norm(p-car)>2.3
                    point('r'+str(i),(*p,.614 if repeated else .43),f>=97+i*12 and uncovered)
            if f>=481:
                anchor('split','Divide',f>=505)
                for k,(d,pts) in zip(('old','via'),arcs):
                    pos=[np.interp(g['alt'][f-481],d,column) for column in pts.T]
                    point(k,(*pos,1.02),f>=505)
        else:
            anchor('split','Divide • 13 km')
            anchor('join','Reunion',f>=721)
            anchor('old','East • advance',f<=721)
            anchor('via','West • advance',f<=721)
        rows.append([row[k] for k in KEYS])
    payload=dict(keys=KEYS,frames=rows,clips=[[1,480,28],[481,768,64]],
                 cues=dict(first=[97,109,121,133],D=205,again=[337,349,361,373],
                           split=505,relief=cut,join=721))
    (work/'labels.json').write_text(json.dumps(payload,separators=(',',':'))+'\n')
