"""Open counter and receipt desk. In-house paper food model, no linked assets."""
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random

import bpy

from craft import (Parts, disc, group, key, lines, mat, ring, typeface, unit)
from paints import (bone, brass, calica, china, copper, ebony, glass, gold, ink, lamp,
                    moss, oak, paper, pine, plaster, red, rose, ruby, teal,
                    terracotta, turq, walnut, white_light)

HOME=Path(__file__).resolve().parents[1]
NORMAL=(0,0,0)
R=Random(1439)
nickel=mat('Satin nickel','c5cfca',.28,.62)
quartz=mat('Carrara counter','fff1dc',.32,.03,.16,grain=(8,.009,.22))
glazed=mat('Glazed brick','f7eed8',.27,coat=.2)
pool=mat('Pool enamel','0d5149',.5,coat=.19)
slate=mat('Table surface','005548',.71,grain=(18,.011,.44))
curry=mat('Crispy batter','e99726',.56,grain=(16,.021,.51))
cream=mat('Printed card','ffeac2',.55,glow=.25)
receipts=mat('Thermal paper','fff4da',.64,grain=(44,.003,.24))
vermilion=mat('Printing ink','cb0632',.74)


def sculpture():
    source=HOME/'food/miniatures.blend'
    with bpy.data.libraries.load(str(source),link=False) as (_,found):
        found.collections=['02 · Crispy bucket']
    basket=found.collections[0]
    basket.instance_offset=(0,0,0)
    for ob in basket.objects:
        if ob.parent is None:
            assert ob.name.startswith('Turntable')
            ob.animation_data_clear()
            ob.location=(0,0,0)
            ob.rotation_euler=(0,0,0)
    return basket


def bucket(parent,coll,x,y,z,scale,angle=0.):
    g=group('Fresh batch',(x,y,z-.04*scale),angle,parent)
    g.instance_type='COLLECTION'
    g.instance_collection=coll
    g.scale=(scale,)*3
    return g


def glass_drink(a,x,y,z,s):
    for r,h,d,t,m in ((.44,0,1.82,.63,red),(.65,1.82,.106,.65,china),(.64,1.92,.083,.57,china),
                      (.056,1.987,.82,.056,red),(.655,1.76,.061,.655,china)):
        a.drum(x,y,z+s*h,r*s,d*s,m,44,t*s)
    for i in (-1,0,1):
        a.rod((x+s*i*.214,y-.44*s,z+.25*s),(x+s*i*.214,y-.561*s,z+1.47*s),.064*s,china,6)


def meal(parent,basket,x,y,z,angle=0.,index=0):
    root=group('Pick up · 1439',(x,y,z),angle,parent)
    unit('Service tray',0,0,0,.59,.391,.033,red,.016,root)
    unit('Liner',0,0,.03,.545,.344,.006,paper,.003,root)
    bucket(root,basket,-.098,.02,.036,.121, .827*index)
    a=Parts()
    glass_drink(a,.174,.048,.036,.114)
    a.drum(.076,-.094,.036,.049,.044,curry,28,.057)
    a.drum(.076,-.094,.08,.06,.009,china,28)
    a.drum(.076,-.094,.089,.05,.006,rose,28)
    a.make('Cola and salsa',.002,root)
    return root


def pos(parent,x):
    a=Parts()
    a.box(x,-1.259,1.047,.355,.285,.046,ebony)
    a.box(x,-1.24,1.082,.118,.133,.22,nickel)
    a.box(x,-1.25,1.28,.548,.064,.358,ebony)
    a.box(x,-1.29,1.316,.494,.023,.305,glass)
    for i in range(4):
        a.box(x-.12,-1.313,1.537-.053*i,.163,.009,.017,paper if i else gold)
    a.box(x+.104,-1.312,1.354,.167,.012,.187,red)
    a.make('Register',.0036,parent)
    typeface('KFC',(x+.101,-1.331,1.452),.081,white_light,parent,'display',.003)


def bucket_icon(a,x,y,z,s):
    """Menu illustration made of shallow, layered pieces of cut card."""
    for j in range(7):
        u=R.uniform(-.25,.25)
        v=R.uniform(.01,.15)
        a.oval(x+u*s,y,z+(.16+v)*s,.13*s,.018,.139*s,curry,11,7)
    def at(u,v):
        return x+u*s,y-.022,z+v*s
    def strip(lo,hi,m,depth):
        a.face([(u,v-depth,w) for u,v,w in (at(lo*.24,-.25),at(hi*.24,-.25),
                                               at(hi*.35,.21),at(lo*.35,.21))],m)
    strip(-1,1,china,0)
    for i in range(4):
        strip(-1+.571429*i,-.714286+.571429*i,red,.002)
    a.box(x,y-.028,z+.19*s,.72*s,.01,.036*s,china)


def counter(basket):
    root=group('Plaza Cristal · A15 / A16',(180,0,0))
    p=Parts()
    a=Parts()
    p.box(0,1.93,-.2,26.,.48,9.,bone)
    p.box(0,-1.156,-.341,32.,21.,.31,quartz)
    for x in range(-13,14):
        for j in range(10):
            p.box(x,-j,-.038,.992,.992,.038,glazed)
    for j in range(17):
        for x in range(-9,10):
            a.box(x*.426+.106*(j%2),.861,j*.194,.419,.191,.189,glazed)
    for s in (-1,1):
        x=s*4.37
        p.box(x,-.138,0,.945,3.82,5.6,red)
        for k in (-1,0,1):
            a.box(x+k*.259,-2.082,.023,.134,.16,4.69,china)
        p.box(x,-2.13,2.362,.968,.14,.51,ink)
        typeface('A15' if s==-1 else 'A16',(x,-2.24,2.609),.4,china,root,'ticket',.011)
        p.box(s*6.2,-.08,0,2.66,3.2,5.51,plaster)
        for k in range(8):
            a.box(s*6.3,-1.75,k*.61,2.89,.24,.093,calica)
    p.box(0,-.369,3.14,8.06,3.54,.32,ink)
    for x in range(-15,16):
        a.box(x*.244,-.061,3.03,.11,3.54,.17,oak)
    p.box(0,-1.997,3.334,9.74,.496,1.383,red)
    p.box(0,-2.13,3.245,9.74,.419,.114,rose)
    p.box(0,-2.192,3.218,9.74,.144,.037,white_light)
    p.box(0,-2.02,4.713,10.32,.731,.121,quartz)
    p.box(0,-.77,4.82,14,2.3,2.8,bone)
    for k in range(-18,19):
        a.box(k*.31,-1.99,4.835,.22,.132,2.668,plaster)
    for side in (-1,1):
        for j in range(3):
            p.box(side*(3.88-j*.481),-2.262,3.532,.233,.08,.98,china)
    sign=typeface('KFC',(0,-2.294,4.041),1.39,white_light,root,'display',.063)
    sign.data.shear=.18
    typeface('1439',(2.104,-2.286,4.063),.343,china,root,'ticket',.017)
    p.box(0,-1.19,0,7.996,.734,1.032,ink)
    p.box(0,-1.185,.968,8.176,.967,.08,quartz)
    for i in range(-24,25):
        a.box(i*.158,-1.619,.053,.139,.181,.914,walnut if i%2 else oak)
    p.box(0,-1.694,.05,7.8,.084,.046,brass)
    p.box(0,-1.664,.916,7.8,.101,.044,lamp)
    typeface('RECOGE',(-.017,-1.754,.498),.493,china,root,'sign',.013)
    for j in (-1,1):
        pos(root,j*2.133)
        p.box(2.25*j,.29,.17,1.561,.519,1.617,nickel)
        p.box(2.25*j,-.019,.552,1.398,.18,1.082,ink)
        for z in (.7,1.087,1.471):
            a.box(2.25*j,-.141,z,1.451,.209,.052,nickel)
            a.box(2.25*j,-.183,z+.236,1.409,.173,.036,lamp)
            for k in range(4):
                a.box(2.25*j+(k-1.5)*.313,-.06,z+.054,.261,.207,.137,
                      china if (k+j)%2 else red)
    p.box(0,.122,.25,2.026,.464,1.27,ink)
    for j in range(5):
        a.box((j-2)*.391,-.121,1.138,.287,.106,.332,(red,gold,pine,turq,ruby)[j])
        a.box((j-2)*.391,-.211,.958,.082,.131,.163,nickel)
    p.box(0,-.716,1.929,7.495,.326,1.108,ebony)
    for i,caption in enumerate(('POLLO','RECETA','COMBO','PARA DOS','FAMILIAR')):
        x=1.46*(i-2)
        c=red if i%2==0 else cream
        b=cream if i%2==0 else ink
        p.box(x,-.877,1.997,1.392,.12,.956,c)
        typeface(caption,(x,-.962,2.817),.239,b,root,'sign',.008)
        if i==0:
            bucket_icon(a,x,-.957,2.353,.862)
        elif i==1:
            for k in range(3):
                a.rod((x-.322+k*.30,-.978,2.183),(x-.187+k*.30,-.978,2.399),.038,china)
                a.oval(x-.186+k*.30,-.99,2.442,.138,.024,.164,curry)
        elif i==4:
            bucket_icon(a,x-.288,-.957,2.349,.73)
            bucket_icon(a,x+.287,-.957,2.349,.73)
        else:
            bucket_icon(a,x-.276,-.957,2.353,.751)
            a.box(x+.11,-.987,2.342,.165,.012,.038,b)
            a.box(x+.11,-.986,2.278,.042,.012,.164,b)
            for j in range(1+(i==3)):
                xx=x+.322+j*.203
                a.rod((xx,-.965,2.184),(xx,-.965,2.478),.064,gold if i==2 else red,10,.094)
                a.box(xx,-.965,2.471,.19,.161,.028,china)
                a.rod((xx,-.969,2.492),(xx+.034,-.967,2.596),.013,red)
    a.make('Paint, counters and cut paper',.0028,root)
    p.make('One open counter',.013,root)
    for i in (-1,0,1):
        meal(root,basket,i*.859,-1.36+.072*abs(i),1.048,.102*i,i)
    return root



def stamp(parent, n, f):
    """Touch the page before leaving ink; move the handle clear of the lens."""
    root=group('Block press · '+str(n),parent=parent)
    disc('Rubber die',0,0,0,.581,.111,vermilion,.022,root)
    disc('Copper rim',0,0,.09,.62,.084,brass,.018,root)
    disc('Turned beech',0,0,.152,.652,.207,walnut,.04,root)
    disc('Upper lip',0,0,.24,.659,.042,oak,.009,root)
    disc('Neck',0,0,.333,.295,.557,oak,.04,root)
    disc('Ferrule',0,0,.36,.319,.13,brass,.023,root)
    a=Parts()
    a.oval(0,0,1.016,.488,.484,.441,red if n==2 else ink,48,28)
    a.make('Enameled handle',parent=root,smooth=True)
    disc('Cap',0,0,1.385,.246,.092,brass,.019,root)
    typeface(str(n),(0,0,1.495),.426,ink,root,'display',.01,NORMAL)
    outside= -6.9 if n==2 else 6.9
    key(root,'location',[(f-13,(outside,1.7,2.311)),(f-7,(outside*.172,.39,1.81)),
                         (f-3,(0,0,.82)),(f,(0,0,0.)),(f+1,(0,0,0.)),
                         (f+4,(0,0,.69)),(f+9,(outside*.196,.38,1.7)),(f+15,(outside,-1.,2.39))])
    ink_gate=group('Fresh imprint',parent=parent)
    for r,w in [(.570,.02),(.527,.0065)]:
        lines('Printed border', [[(x,y,.004) for x,y in ring(0,0,r,98)]],vermilion,w,ink_gate,True)
    typeface(str(n),(0,0,.008),1.072,vermilion,ink_gate,'display',.004,NORMAL)
    key(ink_gate,'scale',[(f-1,(.00001,)*3),(f,(1.,)*3)])


def ticket(parent,n,x,angle):
    left=n==2
    city='MÉRIDA' if left else 'VERACRUZ'
    shop='CALLE 67   /   65' if left else 'A15  +  A16'
    numbers='1129   +   1397' if left else '1439'
    root=group(city,(x,0,.064),angle,parent)
    tick=484 if left else 490
    key(root,'location',[(tick-11,(x,-4,.059)),(tick+5,(x,.093,.042)),(tick+10,(x,0,.042))])
    a=Parts()
    # The top and bottom edges are cut with the same fine saw-tooth blade.
    saw=[(j/28-1.,-1.263-.034*(j%2)) for j in range(57)]
    outline=saw+[(-x,-y) for x,y in saw]
    a.slab(outline,-.048,.047,receipts)
    a.box(0,.725,.003,1.77,.025,.006,ink)
    a.box(0,-1.022,.003,1.74,.029,.006,ink)
    for i in range(28):
        a.box(-.861+.064*i,.319,.003,.042,.018,.005,terracotta)
    for x0 in (-.835,.835):
        for j in range(3):
            a.box(x0,.899+j*.098,.003,.099,.046,.005,vermilion)
    for i in range(15):
        a.box(.54+.024*i,-1.138,.003,R.uniform(.007,.021),.087,.007,ink)
    a.make('Letterpress and cut edges',.0016,root)
    typeface(city,(0,.987,.008),.412,ink,root,'sign',.004,NORMAL)
    typeface(shop,(0,.526,.008),.144 if left else .179,ink,root,'ticket',.004,NORMAL)
    typeface(numbers,(-.241,-1.136,.008),.121,ink,root,'ticket',.004,NORMAL)
    stamp(group('Visto',(.013,-.343,0),-.17 if left else .106,root),n,505 if left else 529)
    return root


def pencil(parent,x,y,d,pigment):
    root=group('Wax pencil',(x,y,.079),d,parent)
    p=Parts()
    p.rod((0,-1,0),(0,1.,0),.091,pigment,6)
    p.rod((0,-1,0),(0,-1.27,0),.091,oak,6,.021)
    p.rod((0,-1.27,0),(0,-1.36,0),.021,ebony,18,.002)
    p.rod((0,1.,0),(0,1.176,0),.094,brass,24)
    p.rod((0,1.176,0),(0,1.33,0),.082,terracotta,24)
    p.make('Point',.005,root)


def ledger(basket):
    root=group('Two sheets · three stops',(270,0,0))
    unit('Receipt desk',0,0,-.388,28,20,.38,slate,.054,root)
    a=Parts()
    for x in (-4,4):
        a.box(x,0,.001,1.1,7,.02,pool)
    for i in range(17):
        for x in (-3.4,3.4):
            a.box(x,i*.31-2.48,.002,.091,.151,.011,moss)
    a.make('Inset edge pattern',parent=root)
    pencil(root,2.716,-.645,-.132,gold)
    pencil(root,2.976,-.557,-.132,red)
    ticket(root,2,-1.19,.066)
    ticket(root,1,1.19,-.047)
    bucket(root,basket,-3.267,.10,.001,.676,-.327)
    a=Parts()
    for j in range(8):
        a.oval(-2.8+R.uniform(-.21,.14),-.83+R.uniform(-.2,.22),.041,
               .04,.023,.032,curry,8,5)
    a.make('Flakes',parent=root)
    for x,y in [(2.63,1.17),(3.11,1.264),(2.937,1.766)]:
        disc('Copper token',x,y,0,.23,.041,copper,.009,root)
        lines('Milled rim',[[(a,b,.041) for a,b in ring(x,y,.19)]],brass,.014,root,True)
    return root
