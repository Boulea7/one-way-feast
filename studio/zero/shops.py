"""Opening the first address like a music box. This is not a floor plan."""
from figures import *
from supper import burger, bucket


def countertop(unit0,M):
    accent=butter if M else tomato
    body=navy if M else oxblood
    facade=cream if M else milk
    plate=maple if M else rouge
    p,m=Parts(),Parts()
    # A cutaway, including details visible through the windows in the closeups.
    p.box(0,1.45,.017,3.65,.18,2.163,body)
    for i in range(7):
        x=(i-3)*.49
        for j in range(4):
            p.box(x,-.22+.46*j,.007,.482,.45,.041,cream if (j+i)%2 else paper)
    for i in range(-13,14):
        p.box(i*.13,1.357,.083,.118,.057,1.09,plate if i%3 else redwood)
    p.box(0,1.341,1.207,3.5,.063,.271,body)
    for i in range(4):
        x=(i-1.5)*.804
        p.box(x,1.266,1.012,.785,.064,.624,brass)
        p.box(x,1.222,1.036,.739,.043,.575,wall)
        if i in (1,2):
            p.box(x,1.188,1.078,.59,.018,.421,redwood if i==2 else ocean)
            (burger_icon if M else box_icon)(m,x,1.174,1.302,.42)
        else:
            for k in range(5):
                w=[.257,.278,.233,.34,.237][k]
                p.box(x-.274+w/2,1.19,1.11+.083*k,w,.019,.027,day if k%3 else accent)
                p.box(x+.23,1.19,1.11+.083*k,.089,.019,.026,accent)
    p.box(0,.29,.044,2.824,.393,.439,body)
    p.box(0,.285,.441,2.92,.46,.075,cream)
    p.box(0,.076,.396,2.826,.022,.033,brass)
    for j in range(-16,17):
        p.box(.084*j,.082,.082,.058,.025,.288,plate)
    for i in (-1,1):
        x=.93*i
        p.box(x,.27,.505,.228,.172,.09,slate)
        p.box(x,.223,.569,.317,.036,.196,navy)
        p.box(x,.198,.589,.277,.015,.151,aqua)
    for i in (-1,0,1):
        x=i*.216
        p.drum(x,.152,.516,.067,.181,(white,rouge,butter)[i+1],24,.082)
        p.drum(x,.152,.695,.089,.026,milk,24)
        p.drum(x,.152,.72,.009,.091,rouge)
    p.make('Cash desk and menu',.006,unit0)
    m.make('Pictograms',parent=unit0,smooth=True)
    for i in (-1,1):
        walker((i*.541,.754,.047),unit0,accent if i==1 else cream,0 if M else 1,
               yaw=-18*i,size=.92,hat=True)
    spotlight('Menu light',(0,.62,1.7),(0,1.25,1.24),(1,.859,.67),14.2,2.48,unit0,.26)
    point('Atrium light',(0,-.131,1.39),(1,.76,.46),21.5,.64,unit0)


def awning(booth,M):
    p=Parts()
    bright=butter if M else rouge
    dark=navy if M else milk
    # Stitched canvas and a scalloped valance.
    for i in range(15):
        x=(i-7)*.234
        tint=bright if i%2==0 else (saffron if M else milk)
        slope=[(x-.117,-.334,2.04),(x-.117,-.849,1.814),
               (x-.117,-.843,1.763),(x-.117,-.334,1.982)]
        p.shell(list(reversed(slope)),[(x+.117,y,z)for _,y,z in reversed(slope)],tint)
        val=[(x-.116,-.865,1.82),(x-.116,-.865,1.714)]
        val.extend((x+.116*cos(t),-.865,1.714+.07*sin(t))for t in [pi+j*pi/12 for j in range(1,13)])
        val.append((x+.116,-.865,1.82))
        p.shell(val,[(a,-.894,z) for a,b,z in val],tint)
    p.make('Scalloped canopy',.004,booth)
    for i in (-1,1):
        x=i*1.763
        unit('Porcelain pier',x,.534,0,.201,1.92,2.145,cream,.024,booth)
        unit('Lacquer',x,-.416,.012,.136,.093,1.924,bright,.016,booth)
        for z in (.125,1.56):
            unit('Piping',x,-.472,z,.144,.038,.037,brass,.008,booth)
        for x in (i*.55,i*1.407):
            unit('Storefront mullion',x,-.333,.008,.044,.057,1.895,dark,.006,booth)
        unit('Kick board',i*1.112,-.313,.004,1.12,.074,.142,body(M),.018,booth)
        unit('Transom',i*1.112,-.313,1.393,1.12,.089,.038,brass,.009,booth)
        unit('Pull',.554*i,-.419,.588,.026,.047,.33,gold,.01,booth)
    unit('Door header',0,-.333,1.397,1.12,.091,.121,body(M),.012,booth)
    unit('Strip light',0,-.37,1.439,.739,.04,.034,day,.012,booth)


def body(M):
    return navy if M else oxblood


def numbers(booth,M):
    bright=butter if M else rouge
    ink=navy if M else milk
    shell=body(M)
    unit('Crown moulding',0,.545,1.932,3.92,2.25,.799,shell,.092,booth)
    unit('Brass fillet',0,.545,2.663,3.964,2.283,.071,brass,.031,booth)
    unit('Roof',0,.545,2.729,3.838,2.154,.08,cream,.035,booth)
    unit('String course',0,-.596,1.982,3.823,.085,.043,brass,.015,booth)
    unit('Frieze',0,-.589,2.071,3.745,.086,.492,shell,.029,booth)
    p=Parts()
    for j in range(-16,17):
        for z in (2.061,2.612):
            bulb(p,j*.112,-.649,z,.024,m=lamp if (j%2 or not M) else beacon)
    for x in (-1.862,1.862):
        for j in range(5):
            bulb(p,x,-.628,2.122+.104*j,.021)
    p.make('Marquee lights',parent=booth,smooth=True)
    for j,label in enumerate(['1025','1026'] if M else ['1033']):
        x=(j-.5)*1.427 if M else 0
        length=1.354 if M else 1.606
        plate=group('Unit '+label,(x,-.65,2.338),parent=booth)
        pill('Number • brass',0,0,0,length,.504,.048,.102,gold,plate,.014,True)
        pill('Number • enamel',0,-.05,0,length-.049,.457,.05,.08,bright,plate,.011,True)
        typeface(label,(0,-.1,.004),.491,ink,plate,face='display',relief=.025)
        p=Parts()
        for x in (-1,1):
            p.oval(x*(length/2-.073),-.104,0,.025,.016,.025,brass)
        p.make('Rivets',parent=plate,smooth=True)
        stop=106+10*j if M else 157
        spin(plate,[(stop-11,79),(stop,-8),(stop+5,2),(stop+10,0)],0)
        slide(plate,[(stop-11,(0,-.217,.229)),(stop,(0,-.042,0)),(stop+7,(0,0,0))])
    if not M:
        for i in (-1,1):
            for k in range(3):
                plate=unit('Stripe',i*(1.094+k*.221),-.678,2.113,.137,.062,.439,
                           milk if k==1 else rouge,.018,booth)
                plate.rotation_euler.y=.098


def shop(M,ob):
    countertop(ob,M)
    awning(ob,M)
    numbers(ob,M)
    par=group('Roof ornament',(0,.323,2.798),parent=ob)
    disc('Puck',0,0,0,.864,.118,redwood if M else navy,.041,par)
    disc('Puck • enamel',0,0,.111,.746,.06,brass,.027,par)
    torus('Neon',0,0,.109,.794,.026,beacon if M else day,par)
    if M:
        burger('Burger sign',(0,0,.157),par,.665)
    else:
        bucket('Chicken sign',(0,0,.157),par,.52)
    spin(par,[(97,-23),(193,9),(288,45 if M else -18)])


def build(zero):
    root=group('Qinhuangdao',zero)
    backdrop('Sesame','FCC252',root,back=11.,focus=4)
    softbox(root,.5,s=.86)
    decks=group('Sliding halves',parent=root)
    # The plinth splits at the cut. The two sets are typographic representations.
    for i,d in enumerate((-1,1)):
        wing=group('A' if i==0 else 'B',(2.196*d,0,0),parent=decks)
        for z,size,depth,h,paint,r in (
                (.005,4.27,4.483,.156,redwood,.184),(.161,4.39,4.624,.115,brass,.29),
                (.271,4.376,4.621,.239,cream,.29),(.503,4.34,4.6,.054,milk,.29)):
            pill('Platform',0,0,z,size,depth,h,r,paint,wing,.022)
        p=Parts()
        for j in range(14):
            u=(j-6.5)*.301
            p.box(u,-2.14,.557,.188,.046,.009,butter if i==0 else rouge)
        for j in range(7):
            u=(j-3)*.593
            p.box(u,-1.27,.556,.005,1.537,.003,paper)
        p.make('Markings',parent=wing)
        booth=group('Shop',(0,.334,.556),parent=wing)
        shop(i==0,booth)
        planter(1.784*d,-.965,.553,.85,wing,True)
        planter(-1.783*d,-.553,.557,.846,wing)
        table(.954*d,-1.238,.554,wing)
        walker((-.602*d,-.907,.55),wing,pool if i else melon,0 if i else 1,
               yaw=d*25,size=.896,tray=True)
        slide(wing,[(1,(0,0,0)),(194,(0,0,0)),(216,(-.011*d,0,0)),
                    (236,(.384*d,0,0)),(248,(.349*d,0,0)),(288,(.366*d,0,0))])
    pin0=pin('One map point',(0,-.06,4.516),.744,root)
    slide(pin0,[(1,(0,0,5.2)),(209,(0,0,5.)),(234,(0,0,-.171)),(243,(0,0,.08)),
                (259,(0,0,0)),(288,(0,0,.053))])
    spin(pin0,[(1,-141),(210,-138),(232,-11),(251,13),(288,3)])
    # The extension slides out of two slots as the music box opens.
    unit('Transverse bridge',0,-1.747,.318,1.574,1.05,.222,redwood,.041,root)
    unit('Deck',0,-1.747,.525,1.56,1.029,.027,brass,.012,root)
    for j in range(13):
        unit('Tread',.115*(j-6),-1.746,.536,.091,.924,.019,milk,.007,root)
    for i in (-1,1):
        walker((i*1.537,-1.757,.556),root,cream if i<0 else butter,0 if i<0 else 2,
               yaw=-90*i,size=.804,stride=(193,288,5,2.54),hat=i==1).location.y+=i*.181


def motion(idx,q):
    t=.36*q+.64*smooth(q)
    if idx==1:
        return ((177.691+.131*t,-.345,2.964+.027*t),4.085+2.702*t,55,24-31*t,3.5+6*t,1.05,-.023+.027*t)
    if idx==2:
        return ((182.149+.024*t,-.35,2.893+.036*t),3.121+3.814*t,51,-22+42*t,9-4*t,1.14,.022-.032*t)
    v=.118*q+.882*smooth(q/.42)
    return ((182.163-2.163*v,-.35+.30*v,2.929-.475*v),6.935+7.19*v,51-7*t,20.2-31.9*t,
            5+9*v+2.4*t,1.47+.25*v,.01*(1-v))
