"""Two restaurant entrances in Bangkok. The lift and cross section are schematic miniatures."""
from figures import *
from supper import burger

deep=mat('Midnight','0B2636',.34,coat=.39)
ink=mat('Night glass','063541',.27,coat=.47)
turquoise=mat('Satin peacock','008786',.31,coat=.25)
blues=mat('Lido','275677',.45)
tea=mat('Blue gradient','39C5C1',.25,glow=1.94)
sunset=mat('Sconce','FF8425',.26,glow=3.05)
redlamp=mat('Chaser','FD3026',.31,glow=2.03)
leaf_gold=mat('Art Deco gold','E08A28',.28,metal=.58)
bokeh=(mat('Neon • gold','FFB95D',.62,glow=1.52),
       mat('Neon • paper','FFEBB7',.62,glow=2.27),
       mat('Neon • cool','7DDCF2',.62,glow=1.84))

G=.636
rise=1.575
TOP=G+5*rise
lift_x=-1.631
lift_y=-1.374


def between(q):
    t=min(1,max(0,(q-337.)/100))
    return smooth(t)*rise*5


def skyline(root):
    # Receding layers of tiny, softly illuminated windows read as a second scale.
    rng=Random(125)
    p=Parts()
    for n in range(3):
        for j in range(-13,14):
            x=j*2.64+.884*n+rng.uniform(-.32,.32)
            y=9.2+3.063*n+rng.uniform(-1.,1.)
            w,g=rng.uniform(1.61,2.53),rng.uniform(2.7,10.2)+n*2.76
            paint=rng.choice((deep,ink,wall))
            p.box(x,y,-.6,w,1.57,g,paint)
            p.box(x,y,g-.61,w*.7,.878,.21,paint)
            if rng.random()<.23:
                p.rod((x,y,g-.49),(x,y,g+.612),.038,ink)
                p.oval(x,y,g+.653,.053,.053,.054,redlamp)
            col=rng.choice(bokeh)
            for u in range(-2,3):
                for z in range(1,int((g-.3)/.401)):
                    if rng.random()<.24:
                        p.box(x+.156*w*u,y-.805,z*.401,.127,.031,.182,
                              col if rng.random()<.92 else bokeh[0])
    p.make('Window lights',parent=root)
    backdrop('Dusk','0D425D',root,-.164,back=21.,focus=3)
    spotlight('Town light',(-5.,2.84,13.4),(0,17,5),(.29,.64,1.),1650,12,root)
    spotlight('Grazing light',(0,-2.,6.38),(0,-1.,0.),(.42,.8,.86),114,4,root)


def theatre_reel(x,y,z,par,s):
    spindle=group('Reel',(x,y,z),parent=par)
    for r,offset,material in ((.422,-.075,brass),(.384,-.093,flank),(.362,-.117,brass),(.072,-.138,deep),(.041,-.153,brass)):
        badge('Reel cheek',0,offset,0,r,.035,material,.012,spindle)
    for i in range(6):
        a=tau*i/6
        badge('Aperture',.229*cos(a),-.153,.229*sin(a),.085,.012,deep,.008,spindle,32)
    torus('Edge',0,-.165,0,.393,.016,cream,spindle,vertical=True)
    spin(spindle,[(360,0),(447,s*130),(553,s*319)],1)


def cinema(parent):
    base=group('Projection booth',(.072,.295,TOP+1.59),parent=parent)
    pill('Projection box',0,0,.376,1.74,.734,.474,.123,ink,base,.029,True)
    pill('Projection box trim',0,-.473,.373,1.537,.568,.045,.102,gold,base,.02,True)
    pill('Projection box cover',0,-.514,.373,1.476,.51,.037,.094,deep,base,.01,True)
    p=Parts()
    for j in range(7):
        p.box(.041+.075*j,-.563,.23,.035,.022,.31,brass)
    p.make('Vent',.006,base)
    for d in (-1,1):
        theatre_reel(.449*d,-.224,1.074,base,-1 if d==1 else -.8)
    point('Booth lamp',(-1.27,-.105,.414),(1,.68,.26),4.2,.44,base)
    unit('Turret',-.86,-.261,.245,.303,.37,.32,brass,.022,base)
    for i,(dx,m,length,width) in enumerate(((-.8,navy,.61,.175),(-1.24,brass,.272,.221),(-1.474,day,.082,.194))):
        lens=disc('Lens',dx,-.266,.401,width,length,m,.018,base)
        lens.rotation_euler.y=-pi/2
    p=Parts()
    p.oval(-.5,-.561,.376,.122,.034,.122,rouge)
    p.oval(-.5,-.587,.376,.049,.022,.049,lamp)
    p.make('Pilot',parent=base,smooth=True)
    # A little bank of red seats: auditorium suggestion, no reproduction of a film.
    for j in range(3):
        for i in range(4):
            a=.89+.345*i
            y=.24+.381*j
            z=TOP+.137+j*.144
            unit('Velvet seat',a,y,z,.326,.31,.118,redwood,.039,parent)
            unit('Velvet back',a,y+.116,z+.04,.316,.105,.405,rouge,.043,parent)


def landing(store,level):
    floor=G+level*rise
    deck=group('Floor '+str(level),(0,0,floor),parent=store)
    cap=level in (0,5)
    sign='G' if level==0 else '5'
    tint=redwood if level==5 else deep
    glass=ink if level%2==0 else deep
    # A continuous curved platform, with ceramic inlay.
    pill('Slab',0,.278,-.167,6.545,2.464,.144,.381,brass if cap else glass,deck)
    pill('Walking surface',0,.264,-.057,6.512,2.45,.069,.363,cream if cap else pool,deck)
    pill('Wayfinding strip',0,.259,-.153,6.597,2.509,.037,.404,beacon if cap else tea,deck,.008)
    unit('Rear wall',0,1.45,-.01,6.21,.132,1.562,glass,.027,deck)
    for x in (-2.996,3.03):
        unit('Pier',x,.667,.001,.21,1.024,1.506,glass,.022,deck)
        unit('Trim',x,.14,.001,.12,.038,1.509,brass,.009,deck)
    p,m=Parts(),Parts()
    # Storefront reveals its depth behind the shop sign.
    if cap:
        unit('Hotel wing',-2.148,.654,.011,1.498,.486,1.423,navy,.035,deck)
        p.box(-1.63,.463,.01,1.411,.118,1.401,slate)
        for i in range(-4,5):
            p.box(-1.63+i*.142,.394,.01,.077,.038,1.4,brass if i in (-4,4) else deep)
        p.box(1.217,1.218,.0,3.086,.23,1.392,oxblood if level==5 else maple)
        for i in range(19):
            p.box(-.147+i*.149,1.079,.043,.122,.053,1.289,
                  tomato if level==5 else butter if i%2 else maple)
        p.box(.562,.223,.012,1.643,.32,.406,navy)
        p.box(.562,.223,.38,1.73,.42,.06,cream)
        for j in range(16):
            p.box(-.161+.093*j,.055,.047,.049,.027,.282,brass)
        for j in (0,1):
            p.drum(.864+.165*j,.121,.433,.049,.149,rouge if j else milk,18,.061)
            p.drum(.864+.165*j,.121,.579,.064,.02,cream,18)
        p.box(.113,.179,.433,.258,.106,.193,wall)
        p.box(.113,.118,.459,.206,.021,.143,glint)
        walker((.518,.675,.008),deck,cream,2 if level==5 else 1,yaw=-27,size=.81,hat=True)
        if level==0:
            table(2.103,.215,.01,deck)
            planter(2.814,.611,0,.812,deck)
        p.box(1.11,-.311,1.218,3.651,.984,.193,tint)
        p.box(1.11,-.329,1.148,3.631,.934,.07,brass)
        pill('Marquee',1.08,-.849,1.19,3.56,.463,.138,.139,tint,deck,.022,True)
        title='CINEMA' if level else 'FOOD HALL'
        typeface(title,(1.276,-1.,1.196),.384,day,deck,face='sign',relief=.01)
        for k in range(2):
            for j in range(24):
                bulb(m,-.472+j*.135,-.986,1.024+.332*k,.017,gold,beacon if j%2 else lamp)
        for j in (-1,1):
            unit('Round column',1.104+j*1.677,-.438,0,.089,.103,1.305,brass,.02,deck)
        badge('Meal emblem',-.141,-1.,1.179,.337,.095,brass,.022,deck)
        badge('Sun',-.141,-1.09,1.179,.296,.036,rouge,.012,deck)
        burger_icon(m,-.141,-1.143,1.179,.52)
        p.rod((-2.93,.41,.9),(-2.93,-1.511,.9),.049,brass,16)
        badge('Floor medallion',-2.928,-1.513,.875,.422,.077,gold,.029,deck)
        badge('Counter',-2.928,-1.585,.875,.373,.033,navy,.013,deck)
        typeface(sign,(-2.928,-1.627,.893),.744,day,deck,face='sign',relief=.008)
        unit('Luminous board',-.698,-.806,.082,.409,.139,.746,navy,.028,deck)
        unit('Lamp',-.698,-.889,.11,.354,.064,.687,butter,.01,deck)
        # A raised, recognisable sandwich on the front of each shop.
        burger_icon(m,-.698,-.972,.541,.337)
        p.box(-.698,-.968,.244,.219,.019,.034,redwood)
        p.box(-.698,-.97,.313,.18,.019,.023,rouge)
        spotlight('Restaurant',(.58,-.084,1.229),(.51,.658,.47),(1,.64,.33),25,.866,deck)
        point('Marquee',(-1.89,-1.1,1.38),(1,.65,.29),7.7,.421,deck)
    else:
        for k in range(-5,6):
            p.box(k*.492,1.325,.112,.418,.125,1.029,ink if k%2 else turquoise)
            p.box(k*.492,1.229,1.074,.061,.038,.218,tea if k%4 else beacon)
        for side in (-1,1):
            outset=2.77*side
            p.box(outset,-.431,.014,.137,.154,1.452,brass)
        # Cross-braced escalator in the back of the atrium.
        side=1 if level%2 else -1
        for lane in (-.31,.213):
            a=(-1.551*side,.536+lane,.086)
            b=(1.396*side,.536+lane,1.63)
            for j in range(20):
                t=j/20
                px=lerp(a[0],b[0],t)
                p.box(px,a[1],lerp(a[2],b[2],t)-.104,.158,.434,.111,navy)
                p.box(px,a[1],lerp(a[2],b[2],t),.158,.434,.015,cream)
            for d in (-1,1):
                v=Vector((0,.224*d,.224))
                p.rod(Vector(a)+v,Vector(b)+v,.022,brass)
                for j in range(7):
                    u=Vector(a).lerp(Vector(b),j/6)+v
                    p.rod(u-Vector((0,0,.283)),u,.012,slate)
        for i in range(16):
            x=-2.783+i*.37
            p.rod((x,-.733,.01),(x,-.733,.39),.019,leaf_gold)
        p.rod((-2.833,-.733,.39),(2.865,-.733,.39),.026,brass)
        planter(2.352,.036,.011,.794,deck)
        badge('Indicator',-2.698,-.646,.743,.237,.071,brass,.031,deck)
        badge('Lamp',-2.698,-.705,.743,.173,.052,ink,.019,deck)
        lit=badge('Chasing indicator',-2.698,-.772,.743,.149,.031,beacon,.009,deck)
        hit=[0,366,380,394,409][level]
        stand(lit,[(hit-4,.001),(hit,1.22),(hit+4,1.)])
        if level in (1,3,4):
            walker((1.969,-.368,.011),deck,[pool,peach,aqua,milk,butter][level],level,
                yaw=66 if level==4 else -63,size=.84)
        point('Evening light',(1.514,-.204,1.232),(.49,.78,1),15.3,.62,deck)
    p.make('Architecture and fittings',.004,deck)
    m.make('Illuminated signs',parent=deck,smooth=True)


def elevator(store):
    p=Parts()
    for side in (-1,1):
        x=lift_x+side*.661
        for y in (lift_y+.38,lift_y-.334):
            p.rod((x,y,.26),(x,y,TOP+1.53),.046,brass,16)
            p.rod((x+.032*side,y-.045,.48),(x+.032*side,y-.045,TOP+1.457),.016,beacon,10)
        p.rod((x,lift_y-.33,TOP+1.47),(x,lift_y+.456,TOP+1.47),.091,brass,20)
    p.rod((lift_x-.741,lift_y,TOP+1.47),(lift_x+.741,lift_y,TOP+1.47),.085,gold)
    p.make('Vertical guides',parent=store)
    car=group('Elevator',(lift_x,lift_y,G),parent=store)
    slide(car,[(f,(0,0,between(f))) for f in range(336,439)])
    for j in (-1,1):
        cord=group('Cable',(lift_x+.249*j,lift_y+.093,TOP+1.48),parent=store)
        cord.rotation_euler.x=pi
        disc('Hanger',0,0,0,.018,1,alloy,0,cord,n=16)
        stand(cord,[(f,rise*5+.1-between(f))for f in range(336,439)],False)
    for z,h,paint in ((-.093,.113,brass),(.014,.097,tomato),(.109,.039,cream),
                      (1.171,.067,brass),(1.234,.114,rouge),(1.344,.04,brass)):
        pill('Observation car',0,0,z,1.258,.913,h,.217,paint,car,.012)
    for z in (.052,1.294):
        pill('Luminous trim',0,.002,z,1.287,.928,.027,.222,beacon,car,.006)
    p=Parts()
    for j in (-1,1):
        p.rod((j*.521,-.331,.06),(j*.521,-.331,1.212),.034,brass,16)
        p.rod((j*.521,.343,.064),(j*.521,.343,1.212),.043,brass,16)
        p.rod((j*.52,-.339,.474),(j*.52,.339,.474),.019,gold,12)
        p.box(j*.473,.363,.074,.129,.071,1.162,deep)
    p.box(0,.417,.093,1.03,.061,1.192,ink)
    p.rod((-.53,-.391,.476),(.53,-.391,.476),.02,gold,14)
    p.make('Window mouldings',parent=car)
    walker((-.194,-.023,.149),car,butter,1,18,.876,tray=True)
    walker((.195,.015,.149),car,milk,0,-24,.887,hat=True)
    badge('Direction',0,-.465,1.23,.189,.031,gold,.007,car)
    badge('Direction dial',0,-.49,1.23,.161,.024,navy,.007,car)
    lines('Arrow',[((-.089,-.521,1.202),(0,-.521,1.291),(.089,-.521,1.202))],lamp,.02,car)
    point('Cabin',(.18,-.134,1.162),(1,.803,.471),3.16,.24,car)


def build(zero):
    root=group('Bangkok',zero)
    skyline(root)
    softbox(root,.1,.42)
    softbox(root,7.6,.42)
    spotlight('Cross light',(4.8,-4.2,5.8),(0,0,5.),(.32,.64,1),510,5.,root,9)
    spotlight('Backlight',(-7,5,10),(-1.1,0,4.84),(.25,.68,1),1490,6.,root,7)
    podium=group('Palace',parent=root)
    for z,w,d,h,m in ((-.11,7.4,4.67,.226,deep),(.091,7.28,4.61,.097,brass),
                      (.174,7.197,4.56,.317,turquoise),(.47,7.132,4.512,.132,cream)):
        pill('Base',0,-.31,z,w,d,h,.47,m,podium,.034)
    for i in range(6):
        landing(podium,i)
    pill('Roof',0,.154,TOP+1.401,6.633,2.691,.161,.4,deep,podium,.029)
    pill('Roof trim',0,.154,TOP+1.455,6.666,2.717,.063,.411,brass,podium,.016)
    pill('Crown',0,.154,TOP+1.542,6.562,2.682,.061,.378,leaf_gold,podium,.021)
    cinema(podium)
    elevator(podium)
    for i in (-1,1):
        planter(i*3.069,-.967,.596,.633,podium,False)
    walker((2.196,-1.731,.598),podium,peach,1,-97,.937,stride=(289,380,4,2.18))
    walker((-.29,-.522,TOP+.011),podium,turquoise,1,-40,.89,tray=True)
    # Dial lamps rise out of two floors for the wide shot.
    for d in (0,1):
        z=G+.805+(TOP-G)*d
        x=4.503
        plate=group('Match',(x,-1.228,z),parent=podium)
        badge('Billboard',0,0,0,.802,.096,brass,.046,plate)
        badge('Background',0,-.093,0,.723,.064,rouge,.032,plate)
        burger('Burger',(.041,-.48,-.458),plate,.456)
        stand(plate,[(478,.0001),(486+11*d,.0001),(500+11*d,1.15),(509+11*d,1.)])
    rule=group('Vertical separation',(4.503,-1.229,G+.779),parent=podium)
    disc('Ruler',0,0,0,.071,TOP-G,beacon,0,rule)
    stand(rule,[(480,.0001),(498,.0001),(512,1)],False)


def motion(idx,q):
    t=.32*q+.68*smooth(q)
    if idx==4:
        return ((359.956-.953*t,-1.062,G+.793+.185*t),8.071-1.846*t,46,-8+15*t,5-6*t,1.03,-.013*t)
    if idx==5:
        f=361+59*q
        return ((358.471+.145*t,lift_y-.144,G+.767+between(f)),3.68+.8*t,47,14-34*t,4-13*t,.888,-.027*sin(q*pi))
    if idx==6:
        return ((359.349+.761*t,-.841,G+between(421+59*q)+.843+.655*t),6.983+1.368*t,49,
                 -17+26*t,-4+11*t,1.26,.012*(1-t))
    v=.158*q+.842*smooth(q/.78)
    return ((360.11+.42*v,-.548+.71*v,TOP+1.37-4.187*v),8.378+18.423*v,49+6*t,
            9-27*t,7-2*t,1.62+1.8*t,0.)
