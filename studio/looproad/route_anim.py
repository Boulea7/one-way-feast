"""Vehicle dynamics and emissive inlays on the original road centrelines."""
import numpy as np
from vehicle import build_car
from objects import *


def lengths(pts):
    return np.r_[0.,np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1).cumsum()]


def route(name,pts,m,z,r,root,start,stop):
    ob=path(name,[(x,y,z) for x,y in pts],m,r,root)
    switch(ob,start,stop)
    return ob.data


def follow(car,motion,driver,root):
    wheels=driver
    car.parent=root
    for i,k in enumerate((-1,1)):
        ob=lamp('Low beam',(2.00,.647*k,.95),'ffca7e',1.74,.071,car,
                'SPOT',(8.,.98*k,0))
        ob.data.spot_size=.84
        ob.data.spot_blend=.67
        lamp('Brake light',(-2.06,.726*k,.65),'ff4126',.13,.046,car)
    for i in range(int(motion['cut'])-1):
        car.location=(*motion['car'][i],.026)
        car.rotation_euler.z=motion['yaw'][i]
        key(car,i+1,'location','rotation_euler')


def stud(pt,m,r,z,root,n):
    b=Model()
    b.disc(iron,0,0,-.04,r,.093,40)
    b.disc(brass,0,0,.04,r*.963,.071,40)
    b.disc(ink,0,0,.11,r*.795,.049,36)
    b.disc(m,0,0,.16,r*.681,.055,36)
    b.disc(ink,0,0,.205,r*.43,.023,36)
    b.disc(hot if m!=ink else glass,0,0,.228,r*.32,.038,36)
    b.hoop(gold,(0,0,.249),r*.353,.023,36)
    for i in range(6):
        a=tau*i/6
        b.disc(bronze,r*.885*cos(a),r*.885*sin(a),.109,.036,.019,10)
    return b.finish(n,(*pt,z),root)


def micro(g,motion,root):
    car,wheels = build_car()
    contact(car)
    cut = int(motion['cut'])
    follow(car,motion,wheels,root)
    for i in range(cut-1):
        for w in wheels:
            w.rotation_euler.y = g['drive'][i]/.4
            key(w,i+1,'rotation_euler')
    normal=g['route']
    d=lengths(normal)
    light=route('B → D → A',normal,amber,.052,.234,root,1,480)
    for f,s in enumerate(g['drive'][:480],1):
        light.bevel_factor_end = max(0,(s-1.43)/d[-1])
        key(light,f,'bevel_factor_end')
    for f,w in [(1,.206),(80,.238),(136,.245),(173,.607),(205,.985),
                (242,.655),(279,.912),(310,.314),(328,.264),(480,.281)]:
        light.bevel_depth=w
        key(light,f,'bevel_depth')
    for i,(p,t1,t2) in enumerate(zip(g['arc'],g['first'],g['second'])):
        k=97+12*i
        b=stud(p,ink,.38,.008,root,'Unlit stud %d'%(i+1))
        switch(b,1,k-1)
        b=stud(p,amber,.656,.206,root,'Once %d'%(i+1))
        switch(b,k,k+239)
        c=stud(p,rose,.889,.346,root,'Twice %d'%(i+1))
        switch(c,k+240,480)
        for ob,at in ((b,k),(c,k+240)):
            for f,q in ((at,.48),(at+4,1.27),(at+8,1.)):
                ob.scale=(q,q,q)
                key(ob,f,'scale')
        for m,at in (('ff9222',k),('ff2214',k+240)):
            l=lamp('Light up',(*p,1.21),m,0.,.134,root)
            for f,e in ((at-2,0.),(at+1,1.38),(at+9,.51),(240+k if at==k else 480,.47),
                        (241+k if at==k else 481,0.)):
                l.data.energy=e
                key(l.data,f,'energy')
    repeated=route('Three shared road segments',g['arc'],rose,.037,.40,root,337,480)
    for f in range(337,374):
        repeated.bevel_factor_end=max(0,(g['drive'][f-1]-g['second'][0])/
                                      (g['second'][-1]-g['second'][0]))
        key(repeated,f,'bevel_factor_end')
    glyph=material("Directional ivory","fff5d2",.29,.13,1.72)
    for j,(u,v) in enumerate(zip(g['arc'],g['arc'][1:])):
        a=math.atan2(*(v-u)[::-1])
        mid=(u+v)*.5
        b=Model()
        for q in (-.47,.47):
            for k in (-1,1):
                b.tube(ink,(q-.348,.528*k,-.104),(q+.208,0,-.104),.176,12)
                b.tube(glyph,(q-.348,.528*k,.042),(q+.208,0,.042),.114,12)
                b.pebble(glyph,q-.348,.528*k,-.06,.114,.209,10,True)
            b.pebble(glyph,q+.208,0,-.062,.114,.21,10,True)
        arrow=b.finish('Same direction %i'%(j+1),(*mid,.567),root)
        arrow.rotation_euler.z=a
        t=382+j*6
        switch(arrow,t,480)
        grow(arrow,t,t+6)
        for k in (t+6,t+19):
            arrow.location.xy=mid+(v-u)*(.036 if k==t+6 else .006)
            key(arrow,k,'location')
    # The arrival at D is on its fixed street node. Its store lies elsewhere.
    b=Model()
    for r,m in ((4.4,brass),(3.96,ink),(3.25,amber),(1.65,white)):
        b.disc(m,0,0,0,r,1.-.094*r,36)
    dot=b.finish('D · street node',(*g['stop'],.37),root)
    switch(dot,182,cut-1)
    grow(dot,182,203)
    b=Model()
    b.hoop(amber,(0,0,.87),5.24,.18,64)
    halo=b.finish('D · arrival',(*g['stop'],0),root)
    switch(halo,199,230)
    grow(halo,199,216,2.1)
    # In the replay the common portion stops exactly at the fork.
    incoming=route('Incoming to D',g['start'],amber,.055,.31,root,481,cut-1)
    suffix=route('Original branch',g['original'][:50],amber,.076,.37,root,505,cut-1)
    west=route('To the west',g['west'][:36],violet,.123,.41,root,505,cut-1)
    inc=lengths(g['start'])[-1]
    last=lengths(g['start'])[-1]
    for f in range(481,cut):
        i=f-1
        incoming.bevel_factor_end=min(1.,1.+(g['drive'][i]-last)/inc)
        key(incoming,f,'bevel_factor_end')
        factor=max(0,g['alt'][i-480])
        for ob,pts,k in ((suffix,g['original'],50),(west,g['west'],36)):
            ob.bevel_factor_end=min(1.,factor*lengths(pts)[-1]/lengths(pts[:k])[-1])
            key(ob,f,'bevel_factor_end')
        for ob in (incoming,suffix,west):
            ob.bevel_depth= (.417 if ob==west else .332)+factor*100.
            key(ob,f,'bevel_depth')
    pin=stud(g['split'],violet,1.26,.612,root,'Divide')
    switch(pin,505,cut-1)
    for f,r in ((505,.44),(509,1.3),(517,1.),(548,4.),(564,7.8)):
        pin.scale=(r,)*3
        key(pin,f,'scale')


def contact(car):
    # An object-space contact mask follows the suspension footprint, even when
    # the animated route and headlights pass over the same patch of asphalt.
    graph=road.node_tree
    co=graph.nodes.new('ShaderNodeTexCoord')
    co.object=car
    co.location=(-960,-420)
    norm=graph.nodes.new('ShaderNodeVectorMath')
    norm.operation='MULTIPLY'
    norm.inputs[1].default_value=(.366,.635,0.)
    graph.links.new(co.outputs['Object'],norm.inputs[0])
    length=graph.nodes.new('ShaderNodeVectorMath')
    length.operation='LENGTH'
    graph.links.new(norm.outputs[0],length.inputs[0])
    ramp=graph.nodes.new('ShaderNodeMapRange')
    ramp.interpolation_type='SMOOTHERSTEP'
    ramp.inputs[1].default_value=.45
    ramp.inputs[2].default_value=1.14
    ramp.inputs[3].default_value=.034
    ramp.inputs[4].default_value=1.
    graph.links.new(length.outputs['Value'],ramp.inputs[0])
    mix=graph.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1.
    mix.inputs[1].default_value=road.diffuse_color
    graph.links.new(ramp.outputs[0],mix.inputs[2])
    pbr=graph.nodes.get('Principled BSDF')
    graph.links.new(mix.outputs[0],pbr.inputs['Base Color'])
    glare=graph.nodes.new('ShaderNodeMath')
    glare.operation='MULTIPLY'
    glare.inputs[1].default_value=.31
    graph.links.new(ramp.outputs[0],glare.inputs[0])
    graph.links.new(glare.outputs[0],pbr.inputs['Specular IOR Level'])
    pbr.inputs['Coat Weight'].default_value=.039
    for i,node in enumerate([norm,length,ramp,mix,glare]):
        node.location=(-800+i*152,-446 if i<4 else -674)
    # Moon bounce from the passenger side on the first shot.
    soft=lamp('Lake bounce',(0,-5.,4.7),'b2edff',1.95,1.1,car,'AREA',(0,0,1.))
    for f,power in ((1,2.64),(60,2.64),(89,1.04),(140,.96),(165,.0),(308,.0),
                    (332,1.04),(391,.9),(421,0.),(480,0.),(481,2.87),(513,2.96),(538,.4)):
        soft.data.energy=power
        key(soft.data,f,'energy')
