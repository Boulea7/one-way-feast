"""Painted brass and warm clay, modelmaking helpers. One unit per miniature centimetre."""
from math import sin, cos, atan2, acos, exp, hypot, pi, tau, sqrt, radians
from random import Random

import bpy
from mathutils import Vector
from craft import (Parts, S, bevel, color, disc, group, key, lerp, lines, mat,
                   object_at, ring, smooth, typeface, unit)

cream = mat('Ivory • porcelain','FFF0CF',.32,coat=.22)
milk = mat('Biscuit glaze','FFFAEF',.31,coat=.35)
paper = mat('Ivory stock','FDDDB6',.61,grain=(38,.027,.32))
white = mat('Opal glass','FFFCED',.22,coat=.35,glow=.07)
butter = mat('Taxi yellow','FFBE0C',.28,coat=.34)
saffron = mat('Ochre enamel','EE8C10',.33,coat=.28)
rouge = mat('Carmine','D90928',.27,coat=.29)
tomato = mat('Chilli red','F52124',.28,coat=.34)
oxblood = mat('Aubergine','720B23',.37,coat=.13)
redwood = mat('Vermilion • keystone','B40C26',.36)
wine = mat('Oxblood leather','430E20',.36)
navy = mat('Petrol ink','18252B',.35,coat=.23)
carbon = mat('Piano black','25171B',.21,coat=.38)
ocean = mat('Bottle','155762',.29,coat=.19)
pool = mat('Jade','4CAF9A',.38)
spruce = mat('Balsam','17756A',.43)
brass = mat('Champagne brass','F6B252',.26,metal=.74,coat=.22)
flank = mat('Brushed copper','AF561F',.39,metal=.67)
gold = mat('Polished gold','FFBF38',.20,metal=.78,coat=.31)
alloy = mat('Nickel','DAE3DE',.21,metal=.83)
beacon = mat('Amber neon','FFBA48',.22,glow=4.3)
lamp = mat('Dressing room bulb','FFE8A4',.22,glow=5.2)
day = mat('Soft white strip','FFF2C2',.22,glow=2.1)
vermilion = mat('Lit letter','F61929',.32,glow=.59)
glint = mat('Water','CBF3FF',.27,glow=.32)


def torus(name,x,y,z,r,t,m,par=None,u=112,v=12,vertical=False):
    p = Parts()
    for i in range(u):
        a = i*tau/u
        for j in range(v):
            b = j*tau/v
            w = r+t*cos(b)
            p.verts.append((w*cos(a),w*sin(a),t*sin(b)))
            p.polygon([(k%u)*v+h%v for k,h in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))],m)
    ob = p.make(name,parent=par,smooth=True)
    ob.location=x,y,z
    if vertical:
        ob.rotation_euler.x=pi/2
    return ob


def badge(name,x,y,z,r,h,m,edge=0,par=None,n=96):
    ob=disc(name,x,y,z,r,h,m,edge,par,n=n)
    ob.rotation_euler.x=pi/2
    return ob


def lozenge(x,y,w,d,r,n=12):
    out=[]
    for i,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(n+1):
            t=(i+j/n)*pi/2
            out.append((x+a*(w/2-r)+r*cos(t),y+b*(d/2-r)+r*sin(t)))
    return out


def pill(name,x,y,z,w,d,h,r,m,par=None,edge=.018,vertical=False):
    p=Parts()
    p.slab(lozenge(0,0,w,d,r),0,h,m)
    ob=p.make(name,edge,par,seg=3)
    ob.location=x,y,z
    if vertical:
        ob.rotation_euler.x=pi/2
    return ob


def tween(o,path,arr):
    key(o,path,arr)
    return o


def slide(ob,arr):
    pos=ob.location.copy()
    return tween(ob,'location',[(f,pos+Vector(d)) for f,d in arr])


def stand(ob,arr,each=True):
    pos=ob.scale.copy()
    return tween(ob,'scale',[(f,pos*j if each else (pos.x,pos.y,pos.z*j)) for f,j in arr])


def spin(ob,arr,i=2):
    rest=tuple(ob.rotation_euler)
    return tween(ob,'rotation_euler',[(f,tuple(x+radians(a)*(i==k) for k,x in enumerate(rest))) for f,a in arr])


def point(name, at, col, energy, size, parent):
    d=bpy.data.lights.new(name,'POINT')
    d.color,d.energy,d.shadow_soft_size=col,energy,size
    o=object_at(name,d,at,parent)
    return o


def spotlight(name, at, aim, col, energy, size, par, height=None):
    d=bpy.data.lights.new(name,'AREA')
    d.color,d.energy=col,energy
    d.shape='DISK' if height is None else 'RECTANGLE'
    d.size=size
    if height is not None:
        d.size_y=height
    o=object_at(name,d,at,par)
    o.rotation_euler=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return o


def backdrop(name,code,par,z=0.,back=11.,focus=3.):
    """A one-piece coloured cyclorama with a soft bend behind the model."""
    p=Parts()
    cloth=mat(name,code,.88)
    curve=[(-45.,z),(back-3,z)]
    for i in range(1,49):
        t=pi/2*i/48
        curve.append((back-3+3*sin(t),z+3-3*cos(t)))
    curve.append((back,z+58))
    for (y1,z1),(y2,z2) in zip(curve,curve[1:]):
        p.face([(-60,y1,z1),(60,y1,z1),(60,y2,z2),(-60,y2,z2)],cloth)
    p.make(name,parent=par,smooth=True)
    spotlight(name+' • wash',(-1,back-5,focus+.3),(0,back,focus),(1,.68,.42),350,8,par)


def softbox(par,base=0.,s=1.):
    t=base
    def source(name,pt,col,r,w,h=None):
        return spotlight(name,(pt[0],pt[1],pt[2]+t),(0,0,t+1.55),col,r*s,w,par,h)
    source('Key • silk',(-4.8,-5.2,8.43),(1.,.84,.69),1080,5.15)
    source('Edge • white strip',(4.8,3.8,6.5),(1.,.88,.75),1270,3,5)
    source('Bounce • cool',(5.,-5.8,4.),(.81,.89,1.),438,5.75)
    source('Rim • honey',(-3.6,3.6,4.9),(1.,.59,.25),620,3.,4.3)


def pin(name,pos,size,parent,front='0 m',flipped=None):
    """Map marker, minted with a two-sided rotating face and a bevelled lower point."""
    pivot=group(name,pos,parent=parent)
    pivot.scale=(size,)*3
    def outline(d):
        arc=acos(-.612)
        return [(d*sin(t),d*cos(t)) for t in [arc*(2*i/100-1) for i in range(101)]]+[(0,-d*1.63)]
    for r,thick,material,w in ((1.033,.34,gold,.046),(.998,.402,rouge,.046)):
        p=Parts()
        p.slab(list(reversed(outline(r))),-thick/2,thick,material)
        ob=p.make('Baked enamel',w,pivot,seg=4)
        ob.rotation_euler.x=pi/2
    for side,label in enumerate((front,flipped)):
        sub=group('Face '+str(side+1),rot=pi*side,parent=pivot)
        badge('Porcelain dial',0,-.19,0,.73,.067,cream,.021,sub)
        torus('Inside trim',0,-.253,0,.726,.028,brass,sub,vertical=True)
        if label:
            typeface(label,(0,-.26,.018),.782 if label=='0 m' else 1.25,navy,sub,relief=.019)
        else:
            badge('Hub',0,-.257,0,.275,.024,tomato,.01,sub)
    return pivot
