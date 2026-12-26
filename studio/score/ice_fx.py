"""Iceland. Original procedural Foley. Scene frame numbers start at one."""
from math import tau

import numpy as np

import foley as fx

SR = fx.RATE
# Seconds relative to the centre of the car reaching each lamp. Interpolated
# from the road rig at ±1.31 m. --motion checks the bake against the animation.
AXLES = (
    ((-.09582,.10242),(-.11340,.11077),(-.11075,.11823),(-.08986,.07669)),
    ((-.09450,.10060),(-.11403,.11077),(-.11075,.11508),(-.09761,.08670)),
)
# Camera-space positions at the instant of each contact on the icefield.
LAMP_X = {
    "sphere": (3362,2238,2643,2066,2383,2422,2357,678),
    "baseline": (668,2161,2307,2255,1945,2569,2314,3536),
    "strict": (3486,1853,2488,1829,2352,2318,2243,686),
}


def u(a,b):
    return fx.rng.uniform(a,b)


def weather(at,length,gain,coast=False):
    """Slow pressure fronts, crossing gusts and water hitting the rock shelf."""
    t = fx.clock(length)
    env = fx.ease(t/.42)*(1-fx.ease((t-length+1.2)/1.16))
    for side in (-1,1):
        swell = .5+.4*np.sin(t*u(.9,1.7)+side)+.13*np.cos(t*3.1)
        wind = fx.air(t,102,347)*.59+fx.air(t,393,1170)*.27+fx.air(t,2170,7390)*.145
        surf = .42*fx.air(t,62,186)+.26*fx.air(t,690,3600)+.146*fx.air(t,5500,12050)
        if coast:
            wind += surf*(.34+.72*np.sin(.74*t+side*.39)**6)
        fx.put(at,wind*env*(.51+.49*swell),gain,.77*side)


def gull(at,length,gain,pan,base):
    t = fx.clock(length)
    call = fx.path(t/length,(0,.76),(.14,1.03),(.27,1.1),(.36,1.04),(.73,.97),(1,.65))
    ph = tau*base/SR*np.cumsum(call+.016*np.sin(t*71)+.008*fx.air(t,13,160))
    sound = np.sin(ph)+.46*np.sin(2*ph)+.19*np.sin(3*ph)+.11*fx.air(t,1200,4600)
    sound *= np.sin(np.pi*t/length)**.8
    fx.put(at,sound,gain,pan)
    fx.put(at+.148,sound,gain*.22,-pan)


def wheels(at,length,gain,points,pan,snow=0):
    """points are relative seconds, proximity and four-cylinder firing rate."""
    t = fx.clock(length)
    timeline,proximity,frequency = zip(*points)
    level = np.interp(t,timeline,proximity)*fx.ease(t/.09)*(1-fx.ease((t-length+.16)/.16))
    firing = np.interp(t,timeline,frequency)*(1+.008*fx.air(t,3,9))
    ph = tau/SR*np.cumsum(firing)
    exhaust = np.sin(ph)+.44*np.sin(2*ph)+.29*np.sin(2.5*ph)+.226*np.sin(4*ph)
    exhaust += .13*np.sin(7*ph+.19*np.sin(t*7))+.18*fx.air(t,95,230)
    exhaust *= .69+.21*np.sin(ph*.5)+.095*fx.air(t,2,23)
    motion = np.interp(t,*zip(*pan))
    fx.put(at,exhaust*level,gain,motion)
    for side in (-1,1):
        surface = fx.air(t,236,1050)*.24+fx.air(t,1570,6720)*(.085+snow*.125)
        crunch = np.maximum(0,fx.air(t,7,124))**2
        tread = surface*(.74+.17*np.cos(.09*ph)+.29*crunch)
        fx.put(at,tread*level,gain,motion+.13*side)
    for _ in range(round(length*snow*48)):
        k = int(u(0,t.size-1))
        fx.fleck(at+k/SR,level[k]*gain*u(.08,.62),motion[k]+u(-.14,.14),u(1420,3520),.96)


def metal(at,f,gain,pan,decay=.096):
    t = fx.clock(decay*10)
    y = np.zeros_like(t)
    for ratio,amp in ((1,1),(1.012,.35),(2.49,.38),(3.13,.18),(5.21,.12)):
        y += amp*fx.mode(t,ratio*f,decay/ratio**.54,.012)
    fx.put(at,y*fx.ease(t/.0012),gain,pan)


def road():
    weather(0,8.14,.055,True)
    wheels(.08,7.97,.094,[(0,.13,66),(3.91,.31,85),(4,.71,89),(5.17,.79,101),
                           (5.39,.67,76),(7.41,1,97),(7.86,.52,66),(7.97,0,64)],
           [(0,-.33),(4,-.072),(7.32,-.24),(7.92,.8)],.88)
    fx.whoosh(7.715,.441,.279,.134,-.68,.84)
    # The wind dies at the cut to the cabin. Tightly folded paper opens in two stages.
    wheels(8,4,.027,[(0,.91,72),(3.98,.76,80)],[(0,0),(4,-.12)])
    fx.rustle(8.183,.41,.039,-.12,26)
    fx.contact(8.472,184,.112,-.14,.73)
    fx.rustle(8.682,.307,.021,-.08,13)
    fx.rustle(10.276,.457,.023,.11,18)
    t = fx.clock(2.93)
    steam = fx.air(t,3700,10100)*(.58+.24*np.sin(t*6.3)+.23*np.sin(t*14))
    fx.put(8.69,steam*np.sin(np.pi*t/2.93),.016,.23)
    weather(91.45,12.55,.059,True)
    wheels(92,8.4,.072,[(0,1,84),(1.4,.95,92),(1.56,.87,77),(3,.87,86),(5,.26,80),(8.4,0,71)],
           [(0,-.23),(2.95,.05),(5,.23),(8.4,.12)],.57)
    for at,dur,level,side,f in [(93.32,.427,.025,-.71,862),(93.92,.318,.018,-.56,817),
                                (97.58,.644,.031,.63,941),(98.43,.33,.024,.45,870),
                                (100.34,.533,.017,-.57,765)]:
        gull(at,dur,level,side,f)


def field(cues,time_at):
    for name,(_,frames) in cues.items():
        for i,frame in enumerate(frames):
            at = time_at(frame)
            pan = (LAMP_X[name][i]-1920)/2700
            fx.contact(at,245+i*12,.093,pan,.63)
            fx.fleck(at+.008,.095,pan,2360,.66)
            fx.whoosh(at-.041,.139,.125,.029,pan*.53,pan)
    for at,lead,tail,gain in [(12.37,.8,.55,.088),(19.95,.44,.34,.073),(27.75,1.49,.59,.119),
                              (48.16,.161,.48,.091),(49.97,.58,.33,.077),(61.14,1.1,.42,.082)]:
        fx.whoosh(at,lead,tail,gain,.51,-.43)
    for frame,pan in [(709,.28),(733,-.07),(757,.12)]:
        at = time_at(frame)
        fx.contact(at,124,.179,pan,1.39)
        metal(at,660,.075,pan)
        fx.fleck(at+.033,.084,pan,1370)
        if frame == 757:
            metal(at,623,.062,-.32,.153)


def circle(studs):
    wheels(28,16.71,.081,[(0,.94,74),(2.6,.86,92),(4,.63,71),(5.55,.62,74),
                            (7,.19,85),(8.5,.28,62),(9.9,.21,75),(11,.19,65),
                            (13,.42,79),(14,.72,71),(15.5,.67,74),(16.71,0,88)],
           [(0,.08),(4,-.14),(5.5,.21),(8.5,-.45),(10,.31),(14,-.14),(15.5,.21),(16.71,.65)])
    for at,axles in zip(studs,AXLES,strict=True):
        for i in range(4):
            side = -.19+i*.141
            # Front and rear axle. A second, longer ringing mode marks red.
            for offset,level in zip(axles[i],(.147,.112)):
                fx.contact(at+i*.5+offset,133+i*13,level,side,.88)
                fx.fleck(at+i*.5+offset+.003,level*.69,side,1040,.83)
            metal(at+i*.5,(740,784,880,988)[i],.066,side,.045)
            if at == studs[1]:
                metal(at+i*.5,(1480,1568,1760,1976)[i],.087,side,.188)
    fx.whoosh(34.15,.65,.69,.057,.31,-.18)
    fx.contact(36.5,208,.127,-.31,.86)
    fx.whoosh(41.19,1.9,.76,.081,-.41,.21)
    fx.whoosh(44.07,.44,.31,.079,.08,.72)
    fx.contact(44,153,.182,.047,1.6)
    wheels(64,3.58,.074,[(0,.89,83),(1,.81,72),(2,.37,93),(3.58,0,81)],
           [(0,.03),(1,.1),(3.58,-.51)])
    fx.contact(65,196,.126,.05)
    for side in (-1,1):
        fx.whoosh(65.19,.28,.51,.059,0,side*.76)
        fx.whoosh(73.92,.76,.25,.046,.72*side,.02)
    fx.whoosh(67.5,1.45,1.07,.103,-.24,.31)
    fx.contact(74,220,.175,0)
    metal(74,987.77,.095,.31,.279)


def parking():
    def at(frame):
        return 76+(frame-1)/24

    for frame,side in [(25,.03),(49,-.19),(169,-.48),(205,.49)]:
        t = at(frame)
        fx.whoosh(t-.06,.24,.14,.043,side*.6,side)
        fx.contact(t,168,.143,side,.81)
        metal(t+.004,485 if frame==25 else 784,.061,side)
        fx.fleck(t+.037,.087,side,1337)
    for i,frame in enumerate((109,121,133)):
        side = (i-1)*.54
        t = at(frame)
        start = at(73+i*8)
        fx.whoosh(t-.48,t-start-.48,.47,.041,-side*.13,side)
        # Uneven tooth contacts, decelerating as each disk seats.
        for j in range(11):
            tap = start+(t-start)*(.5-.5*np.cos(np.pi*(j+1)/12))
            fx.fleck(tap,.089,side,960+61*j,.37)
            fx.contact(tap,299+i*61,.042 if j%2 else .058,side,.39)
        fx.contact(t,184,.137,side)
        metal(t,535+i*96,.062,side)
    wheels(at(225),115/24,.064,[(0,.55,78),(52/24,.85,61),(64/24,.71,55),(76/24,.84,71),(115/24,.38,84)],
           [(0,-.41),(52/24,.23),(64/24,.31),(115/24,-.38)])
    for frame in (252,320):
        fx.contact(at(frame),157,.153,-.18,.73)
        metal(at(frame),659,.061,-.18,.084)
    fx.whoosh(at(289),.51,.36,.044,.47,-.48)
    t = at(313)
    fx.contact(t,107,.214,0,1.61)
    metal(t,554,.093,-.26,.249)
    metal(t,587,.084,.26,.211)
    fx.contact(t+.071,176,.079,.02,.73)
    fx.whoosh(at(351),26/24,17/24,.045,.02,.38)


def render(cues,studs,time_at):
    fx.rng = np.random.default_rng(122012434)
    fx.track = np.zeros((2,104*SR),dtype="f")
    road()
    for at,length,gain in [(11.55,16.83,.023),(27.73,20.37,.029),(47.62,16.6,.024),
                           (63.53,12.68,.033),(75.73,15.82,.021)]:
        weather(at,length,gain)
    field(cues,time_at)
    circle(studs)
    parking()
    return fx.track
