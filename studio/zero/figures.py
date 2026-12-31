"""Miniatures shared by the two shopping centres. Front is -Y."""
from bench import *

maple=mat('Pearwood','CA6735',.5)
umber=mat('Walnut','602F2A',.44)
aqua=mat('Porcelain blue','59B9D2',.34,coat=.13)
emerald=mat('Palm leaf','148165',.47)
skin=(mat('Honey','CA7541',.49),mat('Apricot','F3AC6F',.48),mat('Umber','92503A',.48))
peach=mat('Peach','FF8658',.38)
olive=mat('Citron','BBCA48',.53)
slate=mat('Slate','31464B',.35)
hazel=mat('Oxide','733321',.34)
wall=mat('Flint','1C3743',.41)
melon=mat('Melon','FF813C',.42)
off=mat('Crimson lens','740920',.19,coat=.55)


def bulb(p,x,y,z,r=.033,base=brass,m=lamp):
    p.oval(x,y+.011,z,r*1.31,r*.53,r*1.31,base)
    p.oval(x,y-.009,z,r,r*.89,r,m)


def burger_icon(p,x,y,z,s):
    y-=.019*s
    p.oval(x,y,z+.124*s,.41*s,.031*s,.216*s,bread_paint,24)
    for i in range(4):
        p.oval(x+(i-1.5)*.124*s,y-.031*s,z+(.223-.016*(i-2)**2)*s,.024*s,.012*s,.013*s,cream,8,5)
    for j,(w,h,col) in enumerate(((.432,.074,olive),(.41,.109,wine),(.405,.101,butter),(.398,.144,bread_paint))):
        p.oval(x,y-.013*s,z-(.024+.081*j)*s,w*s,.035*s,h*s*.68,col,20,6)


bread_paint=mat('Printed orange','FF861A',.48,glow=.12)


def box_icon(p,x,y,z,s):
    for i in (-1,0,1):
        p.rod((x+.135*s*i,y,z),(x+.21*s*i,y,z+s*(.348-.074*abs(i))),.048*s,cream,10)
        p.oval(x+.17*i*s,y,z+.163*s,.133*s,.03*s,.169*s,bread_paint)
    for i in (-2,-1,0,1,2):
        m=rouge if i%2 else white
        p.rod((x+.076*s*i,y-.041*s,z-.284*s),(x+.11*s*i,y-.042*s,z+.086*s),
              .05*s,m,10,.066*s)


def planter(x,y,z,s,par,tree=False):
    base=group('Topiary' if tree else 'Palm pot',(x,y,z),parent=par)
    base.scale=(s,)*3
    p,k=Parts(),Parts()
    p.drum(0,0,0,.175,.264,cream,36,.235)
    p.drum(0,0,.224,.241,.021,brass,36)
    p.drum(0,0,.26,.196,.018,umber,36)
    if tree:
        p.rod((0,0,.24),(0,0,.918),.055,maple,14,.028)
        for i in (-1,1):
            p.rod((0,0,.44),(i*.147,0,.699),.025,maple,10,.016)
        for i in range(7):
            a=2.37*i
            r=.137 if i else .018
            k.oval(r*cos(a),r*sin(a),.9+.23*cos(a+1)*.67+.029*i,.277,.257,.35,
                   [emerald,spruce,pool][i%3],20,12)
    else:
        for i in range(12):
            a=2.44*i
            direction=Vector((cos(a),sin(a),0))
            v=direction*.052
            v.z=.28
            m=[emerald,spruce,pool,olive][i%4]
            for j in range(1,8):
                t=j/7
                end=direction*(.064+.325*t*i/12.)
                end.z=.287+(.535-.024*i)*sin(t*pi*.643)
                k.rod(v,end,.015+.037*sin(pi*(j-1)/7),m,8,.009+.046*sin(pi*t))
                v=end
    p.make('Planter',.007,base)
    k.make('Leaves',parent=base,smooth=True)
    return base


def walker(pos,par,outfit,r=1,yaw=0,size=1.,stride=None,tray=False,hat=False):
    """Articulated toy. Arms rotate opposite the legs around local X."""
    w=group('Customer',pos,radians(yaw),par)
    w.scale=(size,)*3
    person=group('Shoulder and hip pivots',parent=w)
    sk=skin[r%3]
    p=Parts()
    p.oval(0,0,.439,.102,.079,.077,slate)
    p.rod((0,0,.446),(0,0,.677),.109,outfit,26,.098)
    p.oval(0,0,.671,.127,.095,.076,outfit,20,9)
    p.rod((0,0,.692),(0,0,.778),.047,sk)
    p.oval(0,-.013,.85,.132,.12,.148,sk,24,16)
    p.oval(0,.039,.898,.145,.108,.131,carbon if r%3 else umber,20,11)
    p.oval(-.034,-.039,.958,.121,.102,.066,carbon if r%3 else umber,24,12)
    for side in (-1,1):
        p.oval(.13*side,-.007,.842,.021,.024,.035,sk)
        p.oval(.052*side,-.123,.85,.012,.008,.016,carbon)
    if hat:
        p.oval(0,0,.967,.151,.153,.091,redwood)
        p.oval(0,-.135,.953,.137,.098,.015,rouge)
    elif r%2:
        p.oval(0,.106,.997,.079,.067,.081,carbon if r%3 else umber)
    p.make('Jacket • face • hair',parent=person,smooth=True)
    for side in (-1,1):
        arm=group('Shoulder',(.119*side,0,.666),parent=person)
        p=Parts()
        elbow=(side*.03,-.037,-.146)
        hand=(.004*side,-.219,-.125) if tray else (.03*side,-.076,-.276)
        p.rod((0,0,0),elbow,.047,outfit,16,.037)
        p.oval(0,0,0,.048,.048,.047,outfit)
        p.oval(*elbow,.039,.039,.039,outfit)
        p.rod(elbow,hand,.032,sk,12,.028)
        p.oval(*hand,.039,.037,.042,sk)
        p.make('Sleeve',parent=arm,smooth=True)
        leg=group('Hip',(.054*side,0,.437),parent=person)
        p=Parts()
        p.rod((0,0,0),(0,0,-.375),.055,slate,16,.0365)
        p.oval(0,-.024,-.391,.046,.088,.041,milk,20)
        p.make('Trouser • sneaker',parent=leg,smooth=True)
        if stride:
            a,b,n,dist=stride
            frames=[(a+round((b-a)*i/(n*2)),(1-2*(i%2))*side) for i in range(2*n+1)]
            spin(leg,[(f,23*v)for f,v in frames],0)
            if not tray:
                spin(arm,[(f,-18*v)for f,v in frames],0)
    if stride:
        a,b,n,dist=stride
        slide(person,[(a+round((b-a)*i/(n*4)),(0,-dist*i/(n*4),.006-.028*(1-i%2)))for i in range(n*4+1)])
    if tray:
        pill('Tray',0,-.24,.562,.352,.242,.024,.053,redwood,person,.006)
        p=Parts()
        p.drum(.075,-.25,.585,.046,.14,milk,16,.058)
        p.drum(.075,-.25,.717,.061,.019,cream,16)
        p.drum(.075,-.25,.732,.009,.065,rouge)
        p.oval(-.065,-.246,.63,.076,.073,.059,butter)
        p.make('Lunch',parent=person)
    return w


def table(x,y,z,par):
    p=Parts()
    p.drum(x,y,z,.209,.038,ocean)
    p.drum(x,y,z+.036,.034,.391,brass,16)
    p.drum(x,y,z+.427,.308,.051,cream)
    for i in (-1,1):
        u=x+i*.411
        p.drum(u,y,z,.132,.027,oxblood,20)
        p.drum(u,y,z+.012,.024,.223,flank,16)
        p.drum(u,y,z+.23,.148,.071,tomato,32)
        p.rod((u+.112*i,y,z+.232),(u+.186*i,y,z+.533),.02,flank)
        p.box(u+.18*i,y,z+.414,.054,.224,.147,tomato)
    p.drum(x+.06,y,z+.473,.04,.128,rouge,16,.053)
    p.drum(x+.06,y,z+.596,.056,.016,cream,16)
    p.drum(x+.06,y,z+.612,.007,.062,redwood)
    p.make('Table for two',.009,par)
