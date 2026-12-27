"""A travelling swell, breaking water feathered along the coast, and impact spray."""
from math import sin, cos, radians, pi, tau, sqrt
import numpy as np
import bpy
from path import SEA, clamp, blend, FPS
from island import shoreline, STACKS
from workshop import Graph, mat, palette, key, new, Batch, U, pick, color

# Wavelength, amplitude and azimuth. Horizontal acceleration is deliberately
# subdued in this shallow, wind-sheltered lagoon.
SWELLS=((8.4,.126,111.),(5.3,.092,74.),(3.24,.061,147.),(2.03,.029,21.))


def water_paint():
    water=mat('Lagoon · Travelling water','147e88',.185,.14,.14,.08,haze=False)
    g=Graph(water)
    xyz=g.node('NewGeometry').outputs['Position']
    depth=g.node('Attribute',attribute_name='Distance to sand').outputs['Fac']
    rocks=g.node('Attribute',attribute_name='Distance to rock').outputs['Fac']
    z=g.math('SUBTRACT',g.xyz(xyz),SEA)
    # Refracted glints and broken bands of colour over the sand.
    streak=g.vec('MULTIPLY',xyz,(.78,1.14,1.))
    coral=g.noise(streak,.213,4,.56,.095)
    channel=g.math('ADD',depth,g.math('MULTIPLY',g.math('SUBTRACT',coral,.52),25.))
    base=g.ramp(g.scalar(channel,-2.,69.),[
        (0.,'a2e7bc'),(.084,'73d9b0'),(.21,'19c1b8'),(.39,'04839a'),
        (.57,'055477'),(.82,'183e64'),(1.,'142f55')])
    # Wave crests carry a fine bright edge with the colour of backlit jade.
    crest=g.scalar(z,-.026,.275,0.,.52,True)
    c=g.mix(base,'14a9a7',crest)
    wind=g.wind(xyz,(.52,-3.7,1.29))
    fast=g.wind(xyz,(-2.16,-5.8,-1.45))
    detail=g.noise(g.vec('MULTIPLY',wind,(.97,1.84,.78)),2.31,3.1,.578,.054)
    chop=g.noise(g.vec('MULTIPLY',fast,(.74,1.22,.82)),.71,3.68,.542,.11)
    ripples=g.math('ADD',detail,g.math('MULTIPLY',chop,1.42))
    g.bump(ripples,.063,.32)
    porous=g.math('ADD',g.math('MULTIPLY',detail,.71),g.math('MULTIPLY',chop,.85))
    # Surf produced by the sea floor, high crests, and the lava stacks.
    shore=g.scalar(depth,-.45,4.1,1.,0.,True)
    wash=g.scalar(rocks,-.12,3.85,1.,0.,True)
    high=g.scalar(z,.078,.229,.02,.765,True)
    exposed=g.scalar(depth,1.1,21.,1.,.36)
    breakers=g.math('MULTIPLY',high,exposed)
    flow=g.math('MAXIMUM',shore,wash)
    foam=g.math('ADD',g.math('ADD',breakers,flow),porous)
    white=g.scalar(foam,1.288,1.613,0.,1.,True)
    c=g.mix(c,'e4fff9',white)
    g.link(c,g.p['Base Color'])
    g.link(c,g.p['Emission Color'])
    g.link(g.scalar(white,.0,.91,.132,.61),g.p['Roughness'])
    g.link(g.scalar(white,.0,.87,.175,.534),g.p['Emission Strength'])
    g.p['Coat Roughness'].default_value=.121
    # The colour of the horizon should approach the sunlit air gradually.
    g.haze(59.,490.,.84,'ffcfab')
    g.layout()
    return water


def ocean():
    # Dense around the waterline, then a smooth falloff in geometric detail
    # towards the horizon, free of seams or procedural runtime dependencies.
    xaxis=np.r_[-1750.,-400.,-175.,-61.,np.arange(-20.,87.,.79),
                np.arange(87.,187.,.409),np.arange(187.,290.,1.126),
                np.geomspace(290.,2200.,31)]
    yaxis=np.r_[-2150.,-550.,-211.,-132.,np.arange(-97.,-66.,.93),
                np.arange(-66.,-19.,.349),np.arange(-19.,21.,.72),
                26.,36.,45.,65.,90.,146.,378.,940.,1950.]
    nx,ny=len(xaxis),len(yaxis)
    x,y=np.meshgrid(xaxis,yaxis)
    vertices=np.stack((x,y,np.full_like(x,SEA)),axis=-1).astype('f')
    base=np.arange(nx*ny).reshape(ny,nx)[:-1,:-1]
    faces=np.stack([base,base+1,base+1+nx,base+nx],axis=-1).reshape(-1,4)
    me=bpy.data.meshes.new('Swell field')
    me.from_pydata(vertices.reshape(-1,3).tolist(),[],faces.tolist())
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype='?'))
    me.materials.append(water_paint())
    me.update()
    sea=new('Trade winds · Sea',me)
    depth=np.array([shoreline(x0) for x0 in xaxis])[None,:]-y
    rock=np.full_like(depth,25.)
    for cx,cy,rx,ry,_ in STACKS:
        mask=(np.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2)-1.012)*sqrt(rx*ry)
        rock=np.minimum(rock,mask)

    for name,data in [('Distance to sand',depth),('Distance to rock',rock)]:
        attr=me.attributes.new(name,'FLOAT','POINT')
        attr.data.foreach_set('value',data.astype('f').ravel())

    sea.shape_key_add(name='Mean sea level')
    for j,(length,amplitude,az) in enumerate(SWELLS):
        a=radians(az)
        dx,dy=cos(a),sin(a)
        k=tau/length
        omega=sqrt(9.81*k)
        # Taper out short swell components instead of sampling sub-Nyquist waves.
        q=np.clip((249.-x)/48.,0.,1.)*np.clip((y+110.)/35.,0.,1.)
        amp=amplitude*q*np.clip((depth+4.)*.21,.24,1.)
        phase=k*(x*dx+y*dy)+j*2.8
        for i in range(2):
            p=phase+i*pi*.5
            horizontal=.31*amp*np.cos(p)
            delta=np.stack((dx*horizontal,dy*horizontal,amp*np.sin(p)),axis=-1)
            keyblock=sea.shape_key_add(name=f'{length:.2f} m · '+('sin' if not i else 'cos'),from_mix=False)
            keyblock.slider_min=-1.
            keyblock.data.foreach_set('co',(vertices+delta).astype('f').ravel())
            for f in range(0,291,2):
                keyblock.value=cos(-omega*(f-1)/FPS-i*pi*.5)
                key(keyblock,f,'value')


def sprays():
    """Scattered spindrift. The stream strikes the rock then follows ballistic arcs."""
    foam=palette('Salt spray','e6fffa fffbdb c7eee8',rough=.28,emit=.58)
    for burst,(start,cx,cy,az,force,count) in enumerate([
            (168,91.9,-36.8,177.,.77,106),
            (187,99.2,-39.7,133.,.71,103),
            (188,112.8,-31.1,251.,1.12,171),
            (205,128.46,-48.45,119.,1.18,243),
            (216,122.9,-47.2,147.,.87,136),
            (227,131.34,-47.38,72.,1.03,211),
            (234,136.91,-37.85,259.,.77,165)]):
        b=Batch()
        # Icosahedral flecks in three sizes, the largest grains trailing foam.
        samples=[]
        for i in range(count):
            a=radians(az+U(-62.,62.))
            speed=U(.41,3.1)*force
            r=U(.012,.039)*(1.68 if i%5==0 else 1.0)
            x=cx+U(-.41,.41)
            y=cy+U(-.42,.42)
            vx,vy,vz=cos(a)*speed,sin(a)*speed,U(1.31,5.42)*force
            samples.append((x,y,vx,vy,vz,U(0.,.261)))
            b.loft(pick(foam),[[(r*w*cos(j*tau/4),r*w*sin(j*tau/4),r*z)
                                  for j in range(4)] for w,z in ((.22,-1.6),(1.,0.),(.2,1.41))])
        ob=b.finish('Spindrift · %02d'%burst)
        local=np.array(b.v).reshape(-1,12,3)
        x,y,vx,vy,vz,lag=np.array(samples).T
        def state(frame):
            t=(frame-start)/FPS-lag
            time=np.maximum(0.,t)
            z=SEA+.08+vz*time-4.905*time**2
            p=np.stack((x+vx*time,y+vy*time,z),axis=-1)
            alive=np.clip(np.minimum(time*16.,(z-SEA+.06)*5.),0.,1.)
            return (p[:,None,:]+local*alive[:,None,None]).astype('f')
        ob.data.vertices.foreach_set('co',state(start).ravel())
        ob.shape_key_add(name='At rest')
        for f in range(start+2,start+43,2):
            pose=ob.shape_key_add(name=f'Spray {f}',from_mix=False)
            pose.data.foreach_set('co',state(f).ravel())
            for j in (-2,0,2):
                pose.value=1. if not j else 0.
                key(pose,f+j,'value')
