"""A dining clock. The plane docks to the fork hand and wakes each place setting."""
from math import cos, sin, radians, tau, pi
from random import Random
import bpy
from lacquer import (
    V, X, Y, ORIGIN, group, obj, key, keyset, ramp, spline, Shader, paint,
    mesh, prism, box, lathe, band, wire, disc, ball, tube, engraving, lamp
)

PAPER = 1.34
DECK = .531
TOUCH = DECK + .062*PAPER
ARRIVAL = 83
MONTHS = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
          'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN')
# The nonuniform approach arc lets the plane clear the open window and breakfast.
# World xyz, bank, nose-down pitch, heading. End of the flight is a short skid.
FLIGHT = [
    (-12, -6.30, 10.64, 3.88, 19, 8, -51),
    (1, -4.74, 8.36, 3.35, 15, 9, -57),
    (12, -3.65, 6.60, 3.01, 22, 12, -65),
    (24, -3.12, 4.92, 2.74, 14, 6, -83),
    (32, -3.16, 3.84, 2.52, -9, 9, -91),
    (38, -3.12, 3.08, 2.31, -24, 13, -75),
    (48, -2.58, 2.01, 1.93, -29, 16, -48),
    (60, -1.54, 1.13, 1.45, -9, 20, -33),
    (72, -.64, .48, .888, 7, 19, -37),
    (78, -.31, .234, .680, 1.8, 4.2, -37),
    (ARRIVAL, -.121, .091, TOUCH, 0, 0, -37),
    (90, 0., 0., TOUCH, 0, 0, -37)
]
# 08/12/18 are serving times on three fixed detents, not civil clock angles.
# The short backstroke takes up play in the escapement after each engagement.
DETENTS = [
    (89, -37), (95, -57), (103, -181.8), (108, -180), (119, -180),
    (130, -244), (135, -271.7), (139, -270), (151, -270),
    (162, -341), (167, -361.4), (172, -360), (189, -360),
    (205, -420), (225, -628), (253, -1014), (273, -1190),
    (285, -1262), (291, -1260), (305, -1260), (330, -1350),
    (349, -1431), (366, -1440)
]


def pose(frame):
    x, y, z, bank, pitch, angle = spline(frame, FLIGHT)
    if frame > 89:
        angle, = spline(frame, DETENTS)
    return (x, y, z), tuple(map(radians, (bank, pitch, angle)))


def palette():
    global brass, glint, copper, lacquer, ivory, porcelain, charcoal, red, gold, printred
    brass = paint('Champagne • satin', 'e8a548', .24, .82, .20, 95)
    glint = paint('Polished chamfers', 'ffda84', .18, .93, .26)
    copper = paint('Wound copper', 'cc7632', .32, .80, .24, 81)
    lacquer = paint('Bottle green enamel', '113c42', .285, .15, .33, 70)
    ivory = paint('Eggshell vitreous enamel', 'fff1d3', .31, .08, .29, 87)
    porcelain = paint('Bone china', 'fffaea', .27, .01, .44)
    charcoal = paint('Gunmetal', '18242d', .32, .49, .18)
    red = paint('Chilli glaze', 'db0007', .27, .08, .39)
    gold = paint('Sunflower', 'ffbc0d', .26, .12, .32)
    printred = paint('Carmine block print', 'e4002b', .47)


def case():
    group('12 • Perpetual supper | case and escapement')
    base = obj('Chronometer')
    lathe('Winding drum', [
        (2.22,.007), (2.27,.012), (2.31,.031), (2.39,.082), (2.398,.11),
        (2.39,.22), (2.404,.243), (2.41,.252), (2.424,.26),
        (2.434,.288), (2.431,.31), (2.414,.323), (2.391,.33)
    ], red, parent=base, n=224)
    band('Foot • dark', (0,0,.023), 2.317, .11, .046, charcoal, base, n=220)
    band('Foot • copper', (0,0,.049), 2.376, .039, .034, copper, base, n=220)
    band('Outer ferrule', (0,0,.151), 2.39, .061, .105, brass, base, n=224)
    wire('Bottom round', (0,0,.092), 2.414, .013, glint, base, 224)
    wire('Fluted round', (0,0,.21), 2.415, .014, glint, base, 224)
    tube('Engine turned knurl',
         [[(2.421*cos(t),2.421*sin(t),z) for z,t in ((.108,a),(.192,a+.014))]
          for j in range(360) for a in (tau*j/360,)], .0052, copper, base, detail=0)
    disc('Dial blank', (0,0,.325), 2.399, .026, ivory, base, n=224)
    band('Railway track', (0,0,.336), 2.298, .188, .037, lacquer, base, n=240)
    wire('Outer gilt', (0,0,.347), 2.404, .024, glint, base, 240)
    wire('Chapter ring', (0,0,.363), 2.389, .007, copper, base, 240)
    wire('Inner gilt', (0,0,.351), 2.202, .018, brass, base, 220)
    wire('Fine rule', (0,0,.342), 2.153, .006, copper, base, 220)
    # The pin-studded winding crown barely rises over the rear edge.
    wind = obj('Winder', None, (0,0,.166), base, (0,0,radians(128)))
    disc('Neck', (2.459,0,0), .084,.16, brass, wind, rot=Y)
    disc('Milled crown', (2.583,0,0),.173,.18, glint,wind,.028,rot=Y)
    disc('End stone', (2.676,0,0),.102,.032, red,wind,.015,rot=Y)
    tube('Crown serrations', [[(x,.169*cos(a),.169*sin(a)) for x in (2.529,2.64)]
                              for j in range(40) for a in (tau*j/40,)], .009, brass,wind)
    # Black porcelain hour rail with sixty independently lit glass cabochons.
    chip = paint('Amber glass • year marks','db7819', .20, .42, .28)
    g = Shader(chip)
    info = g.make('ObjectInfo', -850)
    g.plug(g.bsdf.inputs['Emission Color'], 'ffb533')
    g.plug(g.bsdf.inputs['Emission Strength'], g.math('MULTIPLY',info.outputs['Alpha'],5.4, x=-440))
    ticks, jewels = [], []
    for i in range(60):
        a = -pi/2-tau*i/60
        x, y = cos(a), sin(a)
        p = (2.298*x, 2.298*y, .357)
        decade = not i%5
        r = .073 if decade else .044
        band('Collet', p, r, .015,.023, glint if decade else brass,base,n=24)
        jewel = ball(f'Year {i+1:02d}', p, r-.007, chip, base, 20, (1,1,.62))
        year = 190+round(i*96/59)
        keyset(jewel, 'color', [(year-1,(1,1,1,0)), (year+1,(1,1,1,1)),
                               (year+6,(1,1,1,.61)),(305,(1,1,1,.61)),(365,(1,1,1,.29))])
        jewels.append(jewel)
        for j in range(1,4):
            t = a-j*tau/240
            ticks.append([(u*cos(t),u*sin(t),.355) for u in (2.362, 2.274 if j==2 else 2.323)])
    tube('Hairline subdivisions', ticks, .0035, glint, base, detail=0)
    # Paired, rose-engine curves at the hub.
    disc('Dial recess', (0,0,.341), .995,.012, lacquer, base, n=160)
    for r, w, mat in [(.971,.014,glint),(.947,.004,brass),(.800,.006,brass),
                      (.49,.005,brass),(.45,.012,glint)]:
        wire('Repoussé', (0,0,.352),r,w,mat,base,n=160)
    for k in range(2):
        tube('Guilloché',[(r*cos(t), r*sin(t), .348) for j in range(640)
                          for t in (tau*j/640,) for r in (.872+.052*cos(24*t+pi*k),)],
             .0034, brass,base,True,1)
    lines = []
    for i in range(64):
        a = tau*i/64
        lines.append([(r*cos(a),r*sin(a),.35) for r in (.507,.746 if i%4 else .785)])
    tube('Sunburst', lines, .004, brass,base,detail=1)
    for i in range(8):
        a = tau*i/8
        half = [(.24,0),(.481,.069),(.758 if i%2==0 else .659,0)]
        for s, mat in ((-1,copper),(1,glint)):
            prism('Compass rose',[(x,s*y) for x,y in half],.008,mat,(0,0,.355),
                  base,.001,rot=(0,0,a))
    # Four screw heads pass through the dial and hold it against the spring barrel.
    for i in range(4):
        t = tau*(i+.5)/4
        x, y = 1.954*cos(t),1.954*sin(t)
        disc('Washer',(x,y,.345),.080,.014,copper,base,.003,n=36)
        disc('Countersunk bolt',(x,y,.356),.067,.018,glint,base,.007,n=36)
        box('Turn',(x,y,.365),(.095,.013,.003),charcoal,base,rot=(0,0,1.9*t))
        wire('Inset',(x,y,.341),.104,.004,brass,base,36)
    disc('Pivot', (0,0,.401),.251,.123, brass,base,.02)
    wire('Hub', (0,0,.40), .256,.012, copper,base)
    pivot = obj('Fork • hand',None,ORIGIN,base)
    prism('Pressed brass hand',[(-.618,-.061),(-.218,-.093),(.382,-.055),(.695,-.047),
          (.681,-.096),(.847,0),(.681,.096),(.695,.047),(.382,.055),(-.218,.093),(-.618,.061)],
          .061,glint,(0,0,.474),pivot,.01)
    prism('Vermilion pointer',[(-.28,-.042),(.722,-.028),(.718,-.051),(.812,0),(.718,.051),
          (.722,.028),(-.28,.042)],.012,red,(0,0,.509),pivot,.003)
    wire('Counterpoise',(-.594,0,.474),.096,.032,brass,pivot,n=60)
    disc('Counterpoise • enamel',(-.594,0,.474),.067,.046,red,pivot,.009,n=60)
    disc('Slip clutch',(0,0,.492),.205,.077,red,pivot,.014)
    wire('Lip of clutch',(0,0,.51),.199,.008,glint,pivot,80)
    disc('Magnetic seat',(0,0,.526),.159,.010,glint,pivot,.004)
    return pivot


def morning(place):
    """A demitasse of coffee and a sunny-side-up muffin."""
    bread = paint('Toasted English muffin', 'c16421', .42,grain=105,alt=('ffbd6a',15))
    ham = paint('Ham', 'bd301b', .38,glaze=.21,grain=92,alt=('e36130',43))
    yolk = paint('Runny yolk','ff9606', .22,glaze=.38)
    white = paint('Fried egg • white', 'fff7df', .39,glaze=.11,grain=82)
    coffee = paint('Espresso', '5a1b05', .205,glaze=.41,alt=('ae5018',11))
    cream = paint('Foam','ffdfad', .54,grain=140)
    beans = paint('Roasted blend','481507',.39,grain=97)
    base = obj('Muffin',None,(-.143,-.132,.026),place)
    lathe('Sourdough',[(.175,0),(.209,.008),(.219,.029),(.216,.077),(.191,.092),
                      (.162,.096)],bread,parent=base)
    disc('Smoky ham',(0,0,.115),.21,.046,ham,base,.015)
    box('Melt',(0,0,.141),(.341,.341,.021),gold,base,.009,.025,(0,0,-.39))
    verts, faces = [], []
    for r,z in [(.147,.145),(.178,.149),(.195,.164),(.172,.185),(.113,.198),(.002,.20)]:
        for i in range(96):
            t=tau*i/96
            d = r*(1+.053*cos(4*t-.39)+.069*sin(5*t)+.014*cos(13*t))
            verts.append((d*cos(t),d*sin(t),z+.007*sin(4*t)*r/.18))
    for i in range(len(verts)-96):
        j=i+1 if (i+1)%96 else i+1-96
        faces.append((i,j,96+j,96+i))
    mesh('Sunny side up',verts,faces,white,parent=base,smooth=True)
    ball('Silky yolk',(-.024,-.014,.19),.104,yolk,base,48,(1,1,.73))
    mug=obj('Porcelain espresso',None,(.105,.117,.027),place)
    lathe('Foot ring',[(.133,0),(.136,.007),(.137,.018),(.119,.027)],brass,parent=mug)
    lathe('Cherry cup',[(.118,.023),(.132,.032),(.147,.043),(.181,.083),(.201,.136),
                        (.21,.216),(.216,.297),(.212,.31),(.199,.32),(.188,.317),
                        (.178,.31),(.16,.08),(.12,.055)],red,parent=mug)
    lathe('Glazed interior',[(.183,.288),(.199,.313),(.193,.323),(.185,.324),(.177,.318),
                             (.171,.309),(.161,.097)],porcelain,parent=mug)
    wire('Gilt rim',(0,0,.285),.214,.006,glint,mug)
    tube('Cup handle',[(.185+.138*cos(t),0,.182+.105*sin(t))
                       for i in range(51) for t in (-1.61+3.22*i/50,)],.032,red,mug)
    disc('Coffee',(0,0,.271),.178,.026,coffee,mug,.007)
    wire('Crema',(0,0,.284),.167,.004,cream,mug,72)
    heart=[(.069*sin(t)**3,(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))*.004)
           for i in range(72) for t in (tau*i/72,)]
    prism('Latte heart',heart,.001,cream,(-.004,.008,.285),mug)
    for i in range(3):
        o = obj('Bean',None,(.19+.058*i,-.24+.041*i,.057),place,(0,0,.78+.24*i))
        ball('Bean',ORIGIN,.037,beans,o,20,(.71,1.22,.77))
        tube('Crease',[(.002*sin(i*pi/6),.032*cos(i*pi/12),.028*sin(i*pi/12))
                      for i in range(13)],.003,copper,o,detail=0)


def meals(burger, bucket):
    group('13 • The three services')
    data = ((8,(-1.607,.057),104,morning, gold), (12,(0,1.606),136,burger,red),
            (18,(1.607,.057),168,bucket,printred))
    for hour, (x,y), on, model, accent in data:
        base = obj(f'Service • {hour:02d}', None,(x,y,.338))
        disc('Stage • recess', (0,0,.012),.625,.023,brass,base,.008)
        disc('Stage • enamel', (0,0,.028),.594,.015,lacquer,base)
        rail = paint(f'Cloche • {hour:02d}', 'ffb524', .18, .19, .28)
        bulb = Shader(rail).bsdf.inputs['Emission Strength']
        keyset(bulb,'default_value',[(on-3,0.),(on+2,5.3),(on+10,2.8),(on+24,2.8),
                                      (on+32,1.27),(292,1.27),(354,.24)])
        wire('Service ring',(0,0,.042),.558,.024,rail,base)
        wire('Service collet',(0,0,.041),.606,.008,glint,base)
        lamp('Service spill',(0,-.14,.17),.31,'ffaf29',
             [(on-2,0),(on+3,1.65),(on+20,.33),(310,.33),(360,0)],shadow=False,parent=base)
        tray = obj(f'Lift • {hour:02d}',None,(0,0,.067),base)
        # A spring return and a brief settle after the detent releases.
        for f,z in [(on-3,.074),(on+5,.247),(on+9,.213),(on+12,.224)]:
            tray.location.z = z
            key(tray,f,'location')
        disc('Bellows',(0,0,-.133), .42,.23,brass,tray,.013)
        for z in (-.18,-.125,-.07):
            wire('Bellows • fold',(0,0,z),.422,.014,copper,tray,80)
        disc('Hot plate',(0,0,-.022),.525,.041,accent,tray,.014)
        lathe('China',[(.397,0),(.44,.006),(.477,.024),(.499,.043),(.515,.082),
              (.511,.096),(.495,.10),(.482,.093),(.463,.067),(.43,.049),(.37,.027)],
              porcelain,parent=tray)
        wire('China • gold rim',(0,0,.097),.502,.006,glint,tray)
        if hour == 8:
            morning(tray)
        else:
            # Shared mesh data, so the food in the watch and on the tray match exactly.
            miniature = obj('First sample',None,(0,0,.019 if hour==12 else .014),tray,
                            (0,0,radians(13 if hour==12 else -8)))
            miniature.scale = (.253 if hour==12 else .261,)*3
            for piece in model.children:
                new = piece.copy()
                group_link = tray.users_collection[0]
                group_link.objects.link(new)
                new.parent = miniature
        plaque = obj('Service label',None,(0,-.628,.094),base,(radians(48),0,0))
        box('Badge',(0,0,0),(.455,.246,.048),brass,plaque,.011,.068)
        box('Insert',(0,0,.027),(.414,.208,.014),lacquer,plaque,.005,.052)
        engraving('Civil hour', f'{hour:02d}',(0,0,.037),.211,ivory,plaque,.0027,1.045)
        for sign in (-1,1):
            ball('Stud',(.165*sign,0,.036),.011,glint,plaque,16)
    return data


def calendar():
    """Thirteen real leaves on one spindle, from Jan to Jan.

    The bindings consume the top margin. The leaves change order when passing
    behind the rings. Turn successive leaves over the older, already turned ones.
    """
    group('14 • A year on a spindle')
    cream = paint('Deckle • paper','fff7e6',.67,grain=144)
    blue = paint('Calendar • ink','1c363b',.46)
    holiday = paint('Calendar • weekend','cd1330',.44)
    ink_gold = paint('Calendar • marker', 'ffac0b',.32,.24)
    stand=obj('Almanac',None,(0,-1.484,.946))
    for sign in (-1,1):
        x=.606*sign
        tube('Brass tent',[(x,-.531,-.594),(x,-.021,-.024),(x,0,-.011),(x,.02,-.024),
                           (x,.521,-.594)],.024,brass,stand)
        for offset in (-.53,.52):
            disc('Ferrule',(x,offset,-.587),.057,.042,glint,stand,.01,n=32)
        ball('Cap nut',(x,0,0),.054,brass,stand)
        ball('Cap garnet',(x+sign*.033,0,0),.03,red,stand)
    disc('Calendar axle',(0,0,0),.019,1.216,glint,stand,rot=Y,n=36)
    for x in (-.431,-.355,.355,.431):
        wire('Binding coil',(x,0,.007),.067,.013,glint,stand,64,Y)
    # An ordinary, non-leap year starting on a Wednesday. Column text keeps
    # the numbers tabular. No project date or itinerary is fixed on the prop.
    lengths=(31,28,31,30,31,30,31,31,30,31,30,31,31)
    for i,title in enumerate(MONTHS):
        leaf=obj('Leaf • '+title, None,ORIGIN,stand)
        start = 191+i*7
        leaf.rotation_euler.x = radians(46)
        if i < len(MONTHS)-1:
            for f,angle in [(start,46),(start+2,25),(start+4,-58),(start+6,-157),
                            (start+8,-226),(start+10,-222),(start+12,-226)]:
                leaf.rotation_euler.x = radians(angle)
                key(leaf,f,'rotation_euler')
        offset = (6-i)*.0074
        paper=obj('Printed sheet',None,(0,0,offset),leaf)
        box('Folio',(0,-.394,0),(1.11,.763,.0042),cream,paper,.0007,.033)
        box('Red banner',(0,-.135,.00238),(1.11,.205,.00042),printred,paper,r=.012)
        engraving('Month',title,(0,-.144,.00315),.168,cream,paper,.00048,1.27)
        # End the letterpress rules in a pair of golden dots.
        for side in (-1,1):
            a=side*.382
            box('Rule',(a,-.151,.003),(.194,.005,.00035),cream,paper)
            disc('Rule stop',(a,-.151,.00334),.02,.0004,ink_gold,paper,.0001,n=24)
        start_day = (2+sum(lengths[:i]))%7
        box('Cross-rule',(0,-.322,.00295),(.982,.002,.00022),blue,paper)
        for col, day in enumerate('MTWTFSS'):
            cx = (col-3)*.14
            ink = holiday if col in (5,6) else blue
            engraving('Weekday',day,(cx,-.281,.00317),.064,ink,paper,.00025)
            rows = []
            for week in range(6):
                no = 7*week+col+1-start_day
                rows.append(str(no) if 1<=no<=lengths[i] else '')
                if no==14:
                    wire('Marked day',(cx,-.362-.07*week,.00342),.043,.003,ink_gold,paper,
                         n=44)
            column=engraving('Dates','\n'.join(rows),(cx,-.384,.00357),.073,ink,paper,
                              depth=0,tracking=1.)
            column.data.align_y='TOP_BASELINE'
            column.data.space_line=.070/.073
    return stand


def assemble(burger, bucket):
    from craft import make_plane
    palette()
    pivot = case()
    meals(burger,bucket)
    calendar()
    dart = make_plane(collection=group('15 • Last landing'),name='Last landing')
    dart.scale=(PAPER,)*3
    for f in range(1,367):
        location, angles = pose(f)
        if f <= 90:
            dart.location = location
            key(dart,f,'location')
        dart.rotation_euler = angles
        key(dart,f,'rotation_euler')
        if f >= 89:
            pivot.rotation_euler.z = angles[-1]
            key(pivot,f,'rotation_euler')
    return dart
