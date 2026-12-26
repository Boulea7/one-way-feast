"""Continue the same street-level journey across the ÍslandsDEM relief."""
import math
from transition import chart
import numpy as np
from objects import *
from route_anim import lengths


def surface(r,work,root):
    h = r['height']
    ny,nx = h.shape
    y,x = np.indices(h.shape)
    x = x*r['stride']+r['offset'][0]
    y = y*-r['stride']+r['offset'][1]
    p = np.column_stack((x.ravel(),y.ravel(),h.ravel()))
    uv = np.column_stack(((x.ravel()-r['offset'][0]+5)/r['width'],
                          1+(y.ravel()-r['offset'][1]-5)/r['width']))
    idx=np.arange(nx*ny,dtype=np.int32).reshape(h.shape)[:-1,:-1].ravel()
    faces=np.column_stack((idx,idx+nx,idx+nx+1,idx+1))
    mesh=bpy.data.meshes.new('Elevation · 40 m')
    mesh.vertices.add(len(p))
    mesh.vertices.foreach_set('co',p.ravel().astype('f'))
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype=np.int32))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    mesh.update()
    mesh.uv_layers.new(name='IS 50V').data.foreach_set('uv',uv[faces.ravel()].ravel().astype('f'))
    o=new('Capital Region',mesh,parent=root)
    mat=material('ÍslandsDEM','ffffff',.62,.08,.53)
    nodes=mat.node_tree.nodes
    image=nodes.new('ShaderNodeTexImage')
    image.image=chart(work)
    pbr=nodes.get('Principled BSDF')
    image.location=(-445,0)
    for channel in ('Base Color','Emission Color'):
        mat.node_tree.links.new(image.outputs['Color'],pbr.inputs[channel])
    mesh.materials.append(mat)


def rows(r,root):
    b=Model()
    m=[material('Distant amber','ffac4d',.46,.04,3.57),
       material('Distant white','b2eaff',.42,.05,1.51),
       material('Faint town','fb8752',.46,.03,.67)]
    for x,y,z in r['lamps']:
        if z<2: continue
        w=rng.uniform(2.5,7.6)
        if math.hypot(x,y)<1600: w*=.63
        b.block(rng.choice(m),(x,y,z+1.11),(w*1.4,w,w*.69),rng.random()*tau)
    b.finish('Lit windows',parent=root)


def pin(m,n,root,head=False):
    b=Model()
    ink=material('Map shadow','102333',.45,.06,.032)
    gold=material('Map brass','e79938',.24,.66,.41)
    hot=material('Map head','fff3cd',.28,.17,3.63)
    white=material('Map ivory','fff6da',.41,.11,.82)
    if head:
        b.pebble(m,0,0,-.53,1.,1.3,16,True)
        b.disc(hot,0,0,.66,.412,.071,24)
    else:
        b.disc(ink,0,0,-.29,1.11,.39,32)
        b.disc(gold,0,0,.091,1.,.13,40)
        b.disc(ink,0,0,.213,.87,.14,40)
        b.disc(m,0,0,.35,.726,.16,40)
        b.disc(white,0,0,.50,.38,.11,40)
    return b.finish(n,parent=root)


def bake(g,motion,r,work):
    start=int(motion['cut'])
    root=new('Regional scale')
    root.scale=(M,)*3
    surface(r,work,root)
    rows(r,root)
    houses(r,root)
    fork=pin(violet,'Divide • 13 km',root)
    join=pin(mint,'Reunion',root)
    beads=[]
    for name,mat,tag in [('original',amber,'East'),('west',violet,'West'),
                         ('onward',mint,'Common road'),('through',amber,'Shared entry')]:
        pts=r[name]
        line=path(tag,pts,mat,3.1,root)
        cap=None if name in ('through','onward') else pin(mat,tag+' • advance',root,True)
        beads.append((name,pts,line,cap))
    for f in range(start,769):
        length=np.linalg.norm(motion['cam'][f-1,:3]-motion['cam'][f-1,3:6])
        width=length*36./motion['cam'][f-1,6]
        radius=width*.00346
        frac=g['alt'][f-481]
        for p,xyz in zip([fork,join],r['origin']):
            p.location=xyz+[0.,0.,radius*2.+6.]
            size=radius*3.21 if p==fork else radius*3.74*min(1.,max(.001,(f-718)/7.))
            p.scale=(size,)*3
            key(p,f,'location','scale')
        for kind,pts,ob,cap in beads:
            arc=lengths(pts)
            if kind=='through':
                progress=1.
            elif kind=='onward':
                progress=max(.000001,min(1.,(f-721)*24./arc[-1]))
            else:
                progress=min(frac,1.)
            data=ob.data
            data.bevel_depth=radius*(1.02 if kind=='west' else .90)
            data.bevel_factor_end=progress
            key(data,f,'bevel_depth','bevel_factor_end')
            ob.location.z=radius*1.37+3.3
            key(ob,f,'location')
            if cap:
                cap.location=[np.interp(progress*arc[-1],arc,col) for col in pts.T]
                cap.location.z+=ob.location.z
                cap.scale=(radius*1.82*min(1.,max(.001,(724-f)/4.)),)*3
                key(cap,f,'location','scale')
    for ob in [root,*root.children_recursive]:
        switch(ob,start,768)
    for name in ('Warm roofs at dusk','Lit windows'):
        ob=bpy.data.objects[name]
        for f,z in ((start,-172.),(start+10,-17.),(start+18,0.)):
            ob.location.z=z
            key(ob,f,'location')
    print('Regional surface',r['height'].shape,flush=True)


def houses(r,root):
    b=Model()
    walls=[material('Town charcoal','22404c',.64,.04,.21),
           material('Town copper','8c4135',.56,.07,.11),
           material('Town ice','7697a7',.44,.04,.13)]
    tiles=[material('Roof red','bc5030',.46,.04,.16),
           material('Roof blue','29526b',.48,.05,.24),
           material('Roof snow','b0c8da',.66,.06,.17)]
    windows=material('Town amber','ffbd64',.36,.08,2.5)
    for x,y,z in r['lamps'][::5]:
        if z<2 or z>390: continue
        a=rng.choice((.18,-.29,.67,-.92))
        w=rng.uniform(16.,38.)
        if math.hypot(x,y)<1600:w*=.55
        c,s=math.cos(a),math.sin(a)
        def part(m,u,v,h,size,t=0.):
            b.block(m,(x+c*u-s*v,y+s*u+c*v,z+h),size,a,0.,t)
        part(rng.choice(walls),0,0,w*.16,(w,w*.81,w*.94))
        t=rng.choice(tiles)
        for k in (-1,1):
            part(t,0,w*.213*k,w*.704,(w*1.12,w*.522,w*.134),-.48*k)
            part(windows,-w*.51,k*w*.201,w*.39,(w*.054,w*.157,w*.243))
            part(windows,k*w*.19,w*.415,w*.39,(w*.166,w*.054,w*.243))
    b.finish('Warm roofs at dusk',parent=root)
