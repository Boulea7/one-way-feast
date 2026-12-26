
"""Foley for the 88-second railway film. Frame numbers are 1-based at 24 fps."""
import numpy as np

import foley as fx
import synth as s

SR = s.RATE
SWITCHES = [
    (24, [(56,"F"),(59,"G"),(62,"H"),(72,"A"),(75,"B"),(78,"C"),(81,"e"),(84,"D")],
     [(20,"FGH"),(36,"ABCeD")], [(12,"OK")]),
    (32, [(55,"F"),(58,"g"),(67,"H"),(72,"B"),(75,"A"),(78,"C"),(81,"D"),(84,"E")],
     [(20,"H"),(26,"Fg"),(35,"CDE"),(44,"AB")], [(12,"OK"),(18,"WI")]),
    (40, [(52,"B"),(55,"A"),(58,"H"),(66,"F"),(69,"g"),(78,"C"),(81,"e"),(84,"D")],
     [(20,"BAH"),(32,"Fg"),(44,"CeD")], [(12,"OK")])
]

# Distances in scene units. Positive offsets lead the locomotive centre.
AXLES = (1.582,.864,-.864,-1.582)+tuple(
    centre+offset for centre in (-4.004,-7.814) for offset in (1.376,.658,-.658,-1.376)
)


def time_at(frame):
    return (frame-1)/24


def position(t):
    return .277*t+3.956*np.where(t<3.4,t*t/6.8,t-1.7)


def plate(at, f, gain, pan, decay=.034):
    t = fx.clock(decay*9)
    y = fx.mode(t,f,decay,.032)
    for r,level in [(1.042,.49),(1.65,.33),(2.321,.31),(4.113,.17),(5.237,.091)]:
        if r*f < 14800:
            y += level*fx.mode(t,r*f,decay/r,.063)
    y += .244*fx.air(t,300,5400)*np.exp(-t*112)
    fx.put(at,y*fx.ease(t/.0008),gain,pan)


def lever(at, pan, gain):
    """Cam and pawl. Spring stretches, handle reaches the notch, contacts bounce."""
    t = fx.clock(.31)
    x = s.tau*(254*t+276*t*t)
    spring = .24*np.sin(x)+.136*np.sin(1.31*x)+.19*fx.air(t,560,2170)
    fx.put(at-.31,spring*np.sin(np.pi*t/.31)**.85,gain*.32,pan)
    fx.fleck(at-.294,.39*gain,pan,2130,.73)
    fx.contact(at-.251,288,.471*gain,pan,.74)
    fx.whoosh(at-.083,.226,.108,gain*.18,pan*.71,pan)
    fx.contact(at,132,gain*1.073,pan,1.26)
    plate(at+.002,578,gain*.429,pan,.046)
    for t,g in [(.004,.72),(.041,.47),(.058,.171),(.087,.099)]:
        fx.fleck(at+t,gain*g,pan,1440,.74)
        fx.contact(at+t,174,gain*.364*g,pan,.54)


def blow(at, duration, gain, dawn):
    """A three-chamber air horn opens progressively, with a distant reflection."""
    t = fx.clock(duration+.34)
    direct = np.zeros_like(t)
    pressure = fx.ease(t/.071)*(1-fx.ease((t-duration)/.147))
    drift = (.005*np.sin(26*t)+.002*fx.air(t,6,43))-.021*(1-pressure)
    pitch = "D4 A4 F#4" if dawn else "B3 F#4 A4"
    for i,note in enumerate(pitch.split()):
        x = s.tau*s.hz(note)*np.cumsum(1+drift+(.003*i-.004)*t)/SR
        t0 = t-.014*i
        envelope = fx.ease(t0/(.061+i*.025))*(1-fx.ease((t0-duration)/.16))
        for k in range(1,11):
            tone = (1/k**.88)*np.exp(-k*.207)*(.67+.4*envelope)**k
            direct += [1,.65,.443][i]*tone*np.sin(k*x+.13*i*k)*envelope
    direct += .225*fx.air(t,750,4400)*pressure
    direct *= 1-.21*fx.ease(t/duration) if dawn else 1
    for offset,vol,pan in [(0,1,.043),(.137,.31,-.41),(.231,.21,.58),(.421,.14,-.32),(.598,.07,.57)]:
        cutoff = 1710 if dawn else 3420
        fx.put(at+offset,fx.bp(direct,172,cutoff/(1+offset)),gain*vol,pan)


def wheels():
    t = fx.clock(8.21)
    d = position(t)
    # Two axle pairs per car. Contact positions come from the track geometry.
    for i,dx in enumerate(AXLES):
        at = np.interp(10.5691-dx,d,t)
        pan = .47-.81*i/11
        volume = (.151 if i<4 else .114 if i<8 else .079)*(.77 if i%2 else 1)
        fx.contact(at,126+i*2.2,volume,pan,.87)
        plate(at+.003,448+i*3.5,volume*.417,pan,.056)
        plate(at+.013,1130-i*9.34,volume*.237,pan,.086)
        fx.fleck(at+.006,volume*.49,pan,917)
        fx.contact(at+.024,162,volume*.25,pan,.47)
        for seam in range(394,425,6):
            travel = (seam-400-dx)/3.463
            if 0<=travel<7.63:
                pan = -.572+.146*travel
                volume = (.044 if i<4 else .031)*(1-.119*travel)
                fx.contact(80+travel,132+i,volume,pan,.73)
                plate(80+travel+.002,371,volume*.33,pan,.033)
    phase = d/.319
    velocity = .277+3.956*np.minimum(1,t/3.4)
    # Motor slip and rail rumble; the whine and rolling noise share a wheel clock.
    motor = s.tau*np.cumsum((49+32*velocity)*(1+.009*fx.air(t,4,27)))/SR
    power = fx.path(t,(0,.34),(1.12,.67),(3.63,.87),(5,.64),(6.88,.4),(8.17,0))
    y = .32*np.sin(motor)+.12*np.sin(2.004*motor)+.089*np.sin(5.09*motor)
    y += .56*fx.air(t,52,188)+.28*fx.air(t,238,572)+.087*fx.air(t,870,3100)
    envelope = .79+.16*np.sin(phase)+.074*np.cos(phase*2)+.065*fx.air(t,9,39)
    fx.put(0,power*envelope*y,.058,.21-.042*t)
    for j in range(3,49):
        hit = np.interp(.52*j,d,t)
        pan = .21-.056*hit
        fx.contact(hit,fx.rng.uniform(191,245),.026*power[round(hit*SR)],pan,.52)
    fx.fleck(time_at(8),.058,.06,1470)
    fx.contact(time_at(8),221,.064,.04,.59)
    plate(time_at(16),966,.029,.06,.12)
    blow(time_at(28),10/24,.077,False)
    lever(time_at(62),.36,.139)
    fx.whoosh(time_at(66),.49,.37,.026,.53,-.29)
    plate(time_at(66.35),368,.068,-.184,.053)
    fx.whoosh(time_at(167),.87,.65,.038,-.53,.63)
    blow(80+119/24,34/24,.036,True)
    t = fx.clock(8)
    bed = .41*fx.air(t,59,183)+.22*fx.air(t,215,653)+.05*fx.air(t,1160,3890)
    fx.put(80,bed*(1-fx.ease(t/7.1)),.047,-.35+.104*t)
    # Water under the bridge, approaching the camera and falling away.
    for side in [-1,1]:
        body = fx.air(t,119,870)*.34+.17*fx.air(t,1110,6500)
        bubbles = 1+.32*fx.air(t,4,24)+.093*fx.air(t,121,790)
        distance = fx.path(t,(0,.09),(2.16,.48),(2.81,1),(3.62,.74),(5.4,.08),(7.31,0))
        fx.put(80,body*bubbles*distance,.031,side*.59)

def map_work():
    fx.whoosh(7.97,.51,.49,.053,-.34,.48)
    fx.contact(8.02,135,.079,.08,.81)
    for j,first in enumerate([21,41]):
        for i in range(8+j):
            frame = first+i*2
            at = 8+time_at(frame)
            pan = -.27+.6*j+.024*i
            fx.contact(at,523+29*i,.032,pan,.46)
            fx.fleck(at,.042,pan,1970+i*46)
            if frame in (31,41):
                plate(at,587 if j else 440,.053,pan,.096)
    # The ruler ticks are sampled at the first visible frame of each mark.
    p = np.arange(73)/72
    progress = p*p*(3-2*p)
    for distance in range(25,901,25):
        i = int(np.searchsorted(progress, distance/929.687068))
        at = 8+time_at(72+i)
        long = distance%100==0
        pan = -.17+.53*progress[i]
        fx.fleck(at,.058 if long else .032,pan,945+distance*.54,.47)
        if long:
            plate(at,772+distance*.36,.026,pan,.021)
    for frame,pitch,pan in [(72,493.88,-.17),(144,659.26,.36)]:
        at = 8+time_at(frame)
        fx.contact(at,231,.088,pan,.79)
        plate(at,pitch,.066,pan,.185)
    fx.whoosh(15.99,.64,.26,.053,-.26,.35)
    fx.whoosh(47.925,.43,.47,.061,.54,-.56)
    for start,stop,direction in [(216,240,-1),(240,280,1)]:
        at = 48+(start-193)/24
        duration = (stop-start)/24
        t = fx.clock(duration)
        x = t/duration
        progress = .25*x+.75*x*x*(3-2*x)
        for side in [-1,1]:
            tooth = np.cos(s.tau*(24+side*3)*progress)
            mechanism = .349*fx.air(t,160,580)+.18*fx.air(t,1530,3750)
            mechanism *= .63+.23*tooth+.14*fx.air(t,8,53)
            pan = side*.39+direction*(progress-.5)*.29
            fx.put(at,mechanism*np.sin(np.pi*x)**.6,.063,pan)
        fx.contact(at,184,.084,.06,.67)
    fx.contact(48+87/24,119,.133,.116,.96)
    for p,f in [(-.41,293.66),(.46,440)]:
        plate(48+87/24,f,.067,p,.234)


def cabinet():
    # Charge each signal lamp. A quiet relay sits under its pitched counterpart.
    fx.contact(16,162,.093,.11,1.09)
    t = fx.clock(32)
    # A small transformer and room tone remain after the mechanism stops.
    fan = fx.air(t,86,360)*.36+.18*fx.air(t,416,1970)+.17*np.sin(t*s.tau*120)
    fx.put(16,fan*fx.ease(t/.34)*(1-fx.ease((t-31.34)/.66)),.006,.053)
    for i in range(8):
        plate(20+time_at(8+10*i),1130+36*i,.013,-.39+i*.128,.029)
        at = 16+time_at(16+10*i)
        pan = -.39+i*.128
        fx.fleck(at,.063,pan,1770+39*i,.62)
        fx.contact(at+.007,305+i*7,.05,pan,.38)
    for cut,frames,lifts,levers in SWITCHES:
        for frame, location in levers:
            lever(cut+time_at(frame),-.38 if location=="OK" else .49,.16)
        fx.fleck(cut+time_at(14),.084,.01,1658)
        for i,(frame,blocks) in enumerate(lifts):
            at = cut+time_at(frame)
            strength = .058+.018*len(blocks)
            pan = (.43 if i%2==0 else -.32)
            fx.whoosh(at+.121,.168,.21,strength*.214,pan,-.6*pan)
            fx.contact(at,305,strength*.72,pan,.38)
            fx.fleck(at+.007,strength*.49,pan,1690,.52)
            # A motor driving a fine worm gear follows the initial release.
            t = fx.clock(.613)
            x = s.tau*(186*t+41*t*t+11*np.sin(t*3.67))
            y = .166*np.sin(x)+.119*np.sin(x*3.008)+.201*fx.air(t,470,1650)
            fx.put(at,y*np.sin(np.pi*t/t[-1])**1.4,.034,pan-.083*t)
        for i,(frame,label) in enumerate(frames):
            at = cut+time_at(frame)
            n = ord(label.upper())-65
            pan = -.21+.088*i
            if label.islower():
                fx.rustle(at-.16,.15,.021,pan,5)
            fx.contact(at,219+11*n,.083,pan,.63)
            plate(at+.002,945+28*n,.037,pan,.019)
            fx.fleck(at+.039,.038,pan,1470,.35)
            fx.contact(at+.047,414,.025,pan,.28)
        fx.contact(cut+time_at(96),159,.111,.11,.86)
        fx.fleck(cut+time_at(96)+.016,.077,.09,1340)
        fx.whoosh(cut+time_at(104),.38,.21,.028,-.28,.49)
        if cut==40:
            plate(cut+time_at(104),587.33,.076,.14,.141)
        else:
            plate(cut+time_at(104),493.88,.036,.19,.061)
            plate(cut+time_at(104)+.081,369.99,.025,.24,.051)
            # The light follows the lower arc back to the first disconnected tile.
            start = 134 if cut==24 else 140
            t = fx.clock((184-start)/24)
            x = t/t[-1]
            hum = fx.air(t,137,468)*.41+.26*fx.air(t,970,3200)
            fx.put(cut+time_at(start),hum*np.sin(np.pi*x),.017,.49-.67*fx.ease(x))
            fx.contact(cut+time_at(184),433,.058,-.19,.43)


def open_air():
    for t,amount,pan in [(54,.031,.34),(64,.047,-.42),(80,.036,-.36)]:
        fx.whoosh(t,.71,.42,amount,-pan,pan)
    # Wisps of air beneath the high-altitude shot.
    t = fx.clock(6)
    for side in [-1,1]:
        n = .38*fx.air(t,42,187)+.088*fx.air(t,780,2970)
        flutter = .78+.22*fx.air(t,3,10)
        fx.put(64,n*flutter*np.sin(np.pi*t/t[-1]),.021,side*.76)


def odometers():
    for i,(a,b) in enumerate([(55.5,57.5),(57,59),(58.5,61)]):
        pan = -.34+.34*i
        fx.whoosh(54.12+.476*i,.151,.211,.032,-.56,.42)
        fx.contact(a,174+i*26,.093,pan,.68)
        t = fx.clock(b-a)
        u = t/(b-a)
        # Unevenly spaced catches as the drive accelerates and coasts down.
        travel = .22*u+.78*u*u*(3-2*u)
        turns = 28+7*i
        for j in range(1,turns):
            at = a+np.interp(j/turns,travel,t)
            fx.fleck(at,.039 if j%5 else .066,pan,950+95*i,.61)
            fx.contact(at,367+64*i,.024 if j%5 else .057,pan,.31)
        rattle = .21*fx.air(t,232,890)+.13*fx.air(t,2120,6370)
        motor = .19*np.sin(225*s.tau*travel)+.036*np.sin(1131*s.tau*travel)
        fx.put(a,(rattle+motor)*np.sin(np.pi*u),.031,pan)
        fx.contact(b,158,.109,pan,.68)
        plate(b, [440,494,587][i],.069,pan,.1)
    fx.whoosh(61.66,.38,1.31,.029,-.61,.53)
    for i in range(23):
        t = 61.53+(i/22)**.71*1.65
        fx.fleck(t,.028,.49*np.cos(i*2.51),1230+41*i,.45)
    for frame,f,pan in [(23,523,-.31),(38,784,.36)]:
        at = 64+time_at(frame)
        fx.contact(at,234,.083,pan,.83)
        plate(at,f,.073,pan,.108)
    for i in range(18):
        fx.fleck(66+54/24*i/18,.031,-.3+i*.039,1330+24*i,.54)

def birds():
    """Several independent air jets and calls cross the distant insect bed."""
    rand = fx.rng.uniform
    for i in range(7):
        t = fx.clock(4.64)
        colony = rand(3830,8720)
        beat = rand(21,56)
        y = .297*fx.air(t,colony-230,colony+230)+.39*np.sin(t*s.tau*colony)
        y *= (.43+.5*np.cos(beat*s.tau*t+.37*fx.air(t,6,28)))**2
        song = (.56+.44*np.sin(rand(1.7,5.53)*t+i))**2
        fx.put(69.61+rand(0,.37), y*song*np.sin(np.pi*t/t[-1]),.007,rand(-.76,.76))
    for j,(at, freq, sweep, length, pan, level) in enumerate([
        (70.132,2150,1130,.214,-.54,.028), (70.439,2260,1290,.115,-.51,.03),
        (70.628,2460,1340,.095,-.48,.027), (70.907,2190,810,.18,-.42,.022),
        (71.404,1250,430,.357,.46,.019), (71.873,1450,530,.201,.53,.018),
        (72.184,1520,435,.213,.53,.017), (72.628,1870,810,.197,-.68,.021),
        (72.914,2410,860,.203,-.69,.018), (73.378,1680,960,.142,-.68,.018),
        (74.193,1260,526,.29,.328,.016), (74.616,1470,538,.18,.33,.013),
    ]):
        t = fx.clock(length)
        u = t/length
        if j%3==0:
            jet = freq+sweep*(.7-1.26*u**1.6+.061*np.sin(31*u))
        elif j%3==1:
            jet = freq+sweep*(-.41+u**.89+.08*np.cos(39*u))
        else:
            jet = freq+sweep*(.17+np.sin(np.pi*u**(1.49 if pan<0 else .78))-.49*u)
        jet += 41*np.sin(113*t)+23*fx.air(t,14,72)
        x = s.tau*np.cumsum(jet)/SR
        y = np.sin(x)+.19*np.sin(2.005*x)+.13*fx.air(t,1430,5300)
        y *= np.sin(np.pi*u)**.93*(.82+.17*np.cos(55*t))
        fx.put(at,y,level,pan)
        fx.put(at+.131,fx.bp(y,790,3720),level*.28,-pan*.67)
        fx.put(at+.202,fx.bp(y,1170,3150),level*.19,pan*.57)
    for i in range(11):
        at = 64+time_at(175)+i*.146
        pan = .64-.123*i
        length = rand(.113,.226)
        t = fx.clock(length)
        feathers = fx.air(t,189,1170)*.53+fx.air(t,1380,3770)*.15
        fx.put(at,feathers*np.sin(np.pi*t/t[-1])**2,.026,pan)

def river():
    rand = fx.rng.uniform
    fx.whoosh(69.957,.421,.434,.038,.29,-.34)
    birds()
    t = fx.clock(10.66)
    altitude = fx.path(t,(0,0),(.58,.23),(3.44,.34),(5.39,.61),(5.66,1),(6.8,.86),
                       (8.1,.47),(9.24,.74),(10.62,0))
    for side in [-1,1]:
        density = .64+.22*fx.air(t,3,9)+.089*fx.air(t,64,530)
        foam = fx.air(t,166,1300)*.47+.266*fx.air(t,1660,6310)
        fx.put(69.48,foam*density*altitude,.044,side*.68)
    phase = s.tau*np.cumsum(63+1.63*np.sin(4.05*t)+.63*fx.air(t,4,12))/SR
    diesel = .63*np.sin(phase)+.261*np.sin(phase*2)+.164*np.sin(phase*4)
    diesel += .314*fx.air(t,74,243)
    load = fx.ease((t-3.21)/1.86)*(1-fx.ease((t-5.68)/3.92))
    fx.put(69.48,diesel*load,.039,-.26+.049*t)
    for _ in range(754):
        at = rand(2.48,10.39)
        amount = np.interp(at,t,altitude)
        pitch = np.exp(rand(np.log(293),np.log(4400)))
        decay = .0034*(1400/pitch)**.41
        x = fx.clock(decay*8)
        chirp = fx.mode(x,pitch,decay,-.15)*fx.ease(x/.00072)
        fx.put(69.48+at,chirp,amount*rand(.001,.016),rand(-.73,.73))
    # The floatplane crosses the centre at F327.5, left to right.
    t = fx.clock(4.872)
    rel = t-(327.5-266)/24
    d = np.hypot(rel,.541)
    offset = rel/d
    rpm = (1-.113*offset)*(2170+31*np.sin(t*2.7)+12*fx.air(t,3,22))
    angle = s.tau*np.cumsum(rpm/60)/SR
    motor = .19*np.sin(angle)+.37*np.sin(angle*2)+.31*np.sin(angle*4+.26)
    prop = .42*fx.air(t,86,452)+.17*fx.air(t,590,2310)
    prop *= (.81+.23*np.sin(2*angle))*(1+.126*np.cos(angle/2))
    flyby = fx.ease(t/1.36)*(1-fx.ease((t-3.38)/1.48))*(.54/d)**.78
    fx.put(64+time_at(266),(motor+prop)*flyby,.116,.813*offset)

def render():
    fx.rng = np.random.default_rng(170629)
    fx.track = np.zeros((2,SR*88))
    wheels()
    map_work()
    cabinet()
    open_air()
    odometers()
    river()
    # The workshop, train hall and open land have different reflection paths.
    for a,b,ms,amount in [(0,8,47,.187),(8,16,19,.133),(16,48,11,.15),
                           (48,54,21,.132),(80,88,89,.13)]:
        buffer = fx.track[:,a*SR:b*SR].copy()
        for c in range(2):
            for n in range(1,4):
                delay = round(SR*.001*ms*(n+.13*c))
                tap = fx.bp(buffer[(c+n)%2,:-delay],163,5320/n)
                fx.track[c,a*SR+delay:b*SR] += tap*(amount/n**1.49)
    return fx.track
