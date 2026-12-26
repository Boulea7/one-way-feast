"""Points of Light. Original 88-second chamber score for 《两处换线》."""
import argparse
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy import ndimage, signal
import soundfile as sf

import signal_foley as fx
import synth as s

DEST = Path.home() / ".cache/one-way-feast/art/signal/audio"
SR = s.RATE
FRAMES = 88 * SR
PI = np.pi
STEP = 1/6  # 12 eighth notes to a 2 s bar. Downbeats land at the cuts.
TILES = dict(zip("ABCDEFGH", "A4 D4 F#4 E4 G4 C#5 B4 D5".split()))
PATHS = (("ABCDEFGH",), ("ABCeD", "FGH"), ("BAH", "CDEFg"), ("BAHFgCeD",))
STEPS = ((10,), (16, 15), (26, 9), (10,))


def pulse(stage, lane, i):
    """Start time of the ith tile on the specified track, in seconds."""
    return 16+8*stage+fx.time_at(104+i*STEPS[stage][lane])


def u(low, high):
    return s.rng.uniform(low, high)


def shift(n, octaves):
    return n[:-1]+str(int(n[-1])+octaves)


def celesta(at, note, gain, length, pan, reverse=False):
    """Off-centre felt blow, tuned steel bar and paired wooden resonator."""
    t = s.clock(length+.43)
    f = s.hz(note)
    x = s.tau*f*t
    beating = 1 + .19*np.sin(x*.0035)
    y = beating*np.sin(x)*np.exp(-2.08*t) + .38*np.sin(1.004*x)*np.exp(-4.2*t)
    for ratio, amp, decay in [(2.017,.162,9), (3.983,.194,7), (5.807,.06,22),
                              (9.611,.068,31), (12.38,.035,44)]:
        if ratio*f < 14800:
            y += amp*np.sin(ratio*x+u(-.6,.6))*np.exp(-decay*t)
    y += .108*s.air(t,530,4700)*np.exp(-104*t)
    y *= s.ramp(t/.003)*(1-s.ramp((t-length)/.43))
    if reverse:
        # A short pull into the attack is audible when travelling in reverse.
        count = min(len(t), round(.16*SR))
        pad = s.ramp(t[:count]/.16)
        s.mix(at-count/SR, y[:count][::-1]*pad, .43*gain, pan, .63)
    s.mix(at,y,gain*.78,pan,.37,.094)


def wire(at, note, gain, length, pan):
    """Thin, finger-plucked double courses. String stiffness stretches high harmonics."""
    t = s.clock(length+.18)
    f = s.hz(note)
    bend = t+.00026*(1-np.exp(-61*t))
    position = u(.124,.214)
    for offset in [-1,1]:
        x = s.tau*f*(1+offset*u(.0009,.0021))*bend
        y = np.zeros_like(x)
        for k in range(1,min(20, int(14300/f))):
            body = .84+.77*np.exp(-((k*f-634)/134)**2)
            amp = body*np.sin(k*PI*position)/k**1.32
            tail = np.exp(-(1.74+.52*k)*(f/315)**.39*t)
            y += amp*np.sin(x*k*(1+.000031*k*k)+.04*k)*tail
        y += s.air(t,590,5800)*.061*np.exp(-124*t)
        y *= s.ramp(t/.0017)*(1-s.ramp((t-length)/.18))
        s.mix(at+.004*offset,y,gain*.8,pan+.083*offset,.32,.108)


def solo(at, note, gain, length, pan, kind, previous):
    """A dark single reed, flugelhorn and a breathy transverse flute."""
    reed, horn = kind=="reed", kind=="brass"
    f = s.hz(note)
    attack = min(length*.46, .087 if reed else .119 if horn else .052)
    end = .154 if horn else .117 if reed else .091
    t = s.clock(length+end)
    env = s.ramp(t/attack)*(1-s.ramp((t-length)/end))
    pressure = .81+.19*np.sin(PI*t/(length+end))+.04*np.sin(t*8.3)
    lip = -.013 if previous is None else np.clip(s.hz(previous)/f-1,-.073,.073)
    vib = s.ramp(t/.41)*np.sin(s.tau*u(4.4,5.2)*t + u(-.68,.68)*np.sin(t*7))
    drift = .0015*np.sin(t*u(4,9))+lip*np.exp(-t/(attack*.39))
    x = s.tau*f/SR*np.cumsum(1+drift+.0039*vib+.001*s.air(t,12,64))
    y = np.zeros_like(t)
    for k in range(1,min(23,int(10800/f))):
        h = k*f
        if reed:
            wall = .254 if k%2==0 else 1.075
            wall *= .936+.38*np.exp(-((h-1040)/351)**2)
            g = wall*np.exp(-h/3020)/k**.92
        elif horn:
            bell = .76+.55*np.exp(-((h-495)/275)**2)
            g = bell*1.39*np.exp(-h/1240)/k**.68
        else:
            g = 1.17*np.exp(-h/2200)/k**1.54
        y += g*np.sin(x*k+u(-.92,.92))*(.46+.54*pressure*env)**(.43*k)
    breath = s.air(t,1680,6550)+.42*s.air(t,580,2550)
    y += (.035 if reed else .021 if horn else .056)*breath*(.63+np.exp(-t*28)*2.95)
    s.mix(at-attack*.55,pressure*env*y,gain,pan,.48,.047)


def line(start, spec, voice, gain, pan, *, unit=STEP, octaves=0):
    """Pitch followed by the duration in subdivisions. A dot is a rest."""
    tick = 0
    last = None
    for item in spec.split():
        n, beats = item.split(':')
        length = int(beats)
        if n != ".":
            pitch = shift(n.rstrip('!'), octaves)
            t = start+tick*unit+u(-.009,.009)
            g = gain*(1.15 if n.endswith('!') else 1 if tick%6==0 else .94 if length>=3 else .82)*u(.94,1.06)
            d = length*unit
            if voice == 'wire':
                wire(t,pitch,g,d+.11,pan)
            elif voice == 'cel':
                celesta(t,pitch,g,d+.19,pan)
            elif voice == 'felt':
                s.key(t,pitch,g,d+.29,pan)
            elif voice == 'bow':
                s.strings(t-.046,pitch,d-.052,g,pan,min(.161,d*.42),.237,1.03)
            else:
                solo(t,pitch,g,d-.046,pan,voice,last)
            last = pitch
        else:
            last = None
        tick += length
    return tick*unit

# Bass, cello, three inner voices and a halo. One symbol per 2 s, or two halves.
PARTS = {
    "b":   "B1 F#2 D3 B3 C#4 F#4",
    "ba":  "A1 F#2 D3 B3 D4 F#4",
    "b7":  "B1 F#2 D3 A3 D4 F#4",
    "g":   "G1 D3 F#3 B3 D4 A4",
    "g6":  "G1 D3 G3 B3 D4 E4",
    "gs":  "G1 D3 G3 B3 D4 F#4",
    "fs":  "F#1 C#3 F#3 B3 E4 F#4",
    "f7":  "F#1 C#3 F#3 A#3 E4 F#4",
    "fa":  "A#1 F#2 E3 A#3 C#4 F#4",
    "f":   "F#1 C#3 E3 A3 C#4 F#4",
    "d":   "D2 A2 F#3 A3 D4 E4",
    "d9":  "D2 A2 F#3 A3 C#4 E4",
    "df":  "F#1 D3 F#3 A3 D4 E4",
    "da":  "A1 D3 F#3 A3 D4 F#4",
    "ac":  "C#2 A2 E3 A3 C#4 F#4",
    "as":  "A1 E3 G3 A3 D4 E4",
    "a":   "A1 E3 A3 C#4 E4 F#4",
    "a7":  "A1 E3 G3 A3 C#4 E4",
    "e":   "E2 B2 G3 B3 D4 F#4",
    "es":  "E2 B2 G3 A3 D4 F#4",
    "ed":  "D2 G2 E3 B3 D4 G4",
    "eg":  "G#1 E3 G#3 B3 E4 F#4",
    "gm":  "G1 D3 G3 A#3 D4 E4",
    "cs":  "C#2 G#2 E3 B3 C#4 F#4",
    "c7":  "C#2 G#2 F3 B3 C#4 F4",
}
HARMONY = (
    # Night train, measuring the distance.
    "b ba g fs/f7  d ac b7 g6/as "
    # Eight lights, two failed attempts and the final alignment.
    "df gs d gs  f d9 es gs  b7 e g fs/f7  b7 g b e "
    # The map folds in two, the switches fan out around the world.
    "d fa b7  g a eg gm da/a7 "
    "d9 ac b g eg gm df/as a7 "
    # Dawn.
    "d g6/as d9 d9"
).split()
WEIGHT = [
    .79,.74,.86,.78,  1.04,.98,.94,.82,
    .64,.56,.83,.85,  .74,.61,.63,.69,
    .81,.67,.69,.88,  .93,.87,.99,1.06,
    1.13,.99,1.04,  .93,.97,1.04,.84,.92,
    1.18,1.10,1.17,.83,.71,.65,.73,.63,
    .86,.90,.71,.23
]


def skin(at, gain, pitch, pan, brush=0):
    """A mallet on skin plus snares. The low mode sags during the strike."""
    fall = 5.6 if pitch < 90 else 12.3
    t = s.clock(6.5/fall)
    x = s.tau*(pitch*u(.983,1.022)*t+.92*(1-np.exp(-38*t)))
    y = np.zeros_like(t)
    for k, amp, length in [(1,1,1),(1.57,.44,1.32),(2.16,.31,1.89),
                            (2.67,.19,2.7),(3.55,.18,3.9),(4.25,.11,4.8)]:
        y += amp*np.exp(-length*fall*t)*np.sin(x*k+u(-1,1))
    y += .276*s.air(t,320,2730)*np.exp(-77*t)
    if brush:
        y += brush*(s.air(t,860,7200)+.41*s.air(t,300,920))*np.exp(-t*14)
    s.mix(at,y*s.ramp(t/.0018),gain,pan,.4)


def bronze(at, gain, pan, length):
    """Felt rolled across a thin suspended cymbal."""
    t = s.clock(length)
    modes = np.zeros_like(t)
    for _ in range(12):
        f = u(1470,9480)
        modes += .047*np.sin(s.tau*f*t)*np.cos(s.tau*u(.2,9)*t)
    mesh = .49*s.air(t,3300,13100)+.19*s.air(t,900,3700)+modes
    y = mesh*(1+.21*s.air(t,10,35))
    y *= s.ramp(t/.014)*np.exp(-4.98*t/length)*(1-s.ramp(t/length))
    s.mix(at,y,gain,pan,.76)


def train_pulse(b, g):
    at = b*2
    if b in (0,8,9,12,13,16,17,20,21,30,39,40,42,43):
        return
    if b in (1,2,3,10,14,15,18,19,41):
        taps = [0,5,9] if b%2 else [0,3,8]
        for j,q in enumerate(taps):
            skin(at+.009+q*STEP, g*[.34,.16,.12][j], [79,138,163][j],
                 [.04,-.32,.33][j], [0,.08,.34][j])
        return
    # Accents change from two groups of three to three groups of two.
    for q in [(0,5,9),(0,4,6,10),(0,3,8,11),(0,6,9)][b%4]:
        skin(at+q*STEP, g*(.51 if not q else .34 if q==6 else .25),
             66 if q in (0,6) else 113,.03 if not q else -.23)
    for q in ((3,9) if b%3 else (4,10)):
        skin(at+q*STEP+u(.003,.013),g*(.137 if b<22 else .199),168,.28,.69)
    for q in range(12):
        if q%3==1 and b%2==0:
            continue
        strength = [.095,.037,.052,.079,.024,.061][q%6]*u(.86,1.12)
        bronze(at+q*STEP+u(-.007,.01),g*strength,-.39,.14 if q%3 else .32)
    if b in (4,22,24,32):
        bronze(at,.21*g,.39,1.76)
    if b in (7,23,31):
        count, total = {7:(4,.43),23:(7,.58),31:(10,.72)}[b]
        for i in range(count):
            t = at+2-total*(1-i/count)**1.22
            roll = (.039+.18*(i/count)**1.42)*(.87 if i%2 else 1.11)
            skin(t,g*roll,171-88*i/count,.29-.61*i/count,.614)
    if b in (4,24,32):
        s.beat(at,.92*g)
    if b in (27,28,29):
        skin(at+1.76,.098*g,147,.18,.56)


def ensemble():
    assert len(HARMONY)==len(WEIGHT)==44
    for b,(symbol,g) in enumerate(zip(HARMONY,WEIGHT)):
        # Give the river room to breathe. Three bars of sparse zither.
        if b in (35,36,37):
            for i,note in enumerate(PARTS[symbol].split()[1:]):
                wire(b*2+.42+i*.104,note,g*(.52-.042*i),.46,-.31+.141*i)
            continue
        if b==43:
            continue
        train_pulse(b,g)
        quiet = b in (0,1,8,9,12,13,14,15,16,17,18,19,20,21,38,39,40,41,42)
        half = symbol.split('/')
        duration = 2/len(half)
        for j,h in enumerate(half):
            root,*div = PARTS[h].split()
            at = b*2+j*duration
            s.bass(at,root,duration-(.37 if quiet else .16),g*(.58 if quiet else .76))
            for i,pitch in enumerate(div):
                if i==4 and b not in (4,22,23,24,28,32,33,34,40,42):
                    continue
                strength = (.75 if quiet else 1.0)*g*[.35,.257,.19,.173,.133][i]
                attack = .52 if quiet else .31
                s.strings(at-.18,pitch,duration-.024,strength,[.19,-.31,.39,-.21,.31][i],
                          attack,.54,.39+.44*g)
            if b in (0,2,4,8,10,12,14,16,18,20,22,24,27,29,32,38,40,41,42):
                for i,note in enumerate(div[:4]):
                    s.key(at+.014*i,note,g*(.225-.023*i),duration*.8,.28-.141*i)
            if quiet:
                continue
            # A bow stroke and a muted string restate the axle rhythm.
            for q in ((0,2,5,6,9,11) if b%2 else (0,3,4,7,9,10)):
                if q*STEP>=duration:
                    continue
                pitch = div[0 if q in (0,6) else 1 if q%3 else 2]
                wire(at+q*STEP+u(-.006,.009),pitch,g*(.52 if q%3==0 else .37),
                     .17 if q%3==0 else .1,-.41+.15*(q%3))
            if b>=22:
                for q in [1,3,5,8,10]:
                    if q*STEP<duration:
                        wire(at+q*STEP,div[1+(b+q)%4],g*.249,.23,.42)

def dispatch():
    """Read four switch configurations in alternating solo and duet textures."""
    for i,label in enumerate(PATHS[0][0]):
        pitch = TILES[label]
        at = 16+(15+10*i)/24
        celesta(at,pitch,.59,.37,-.49+.14*i)
        wire(at+.009,shift(pitch,-1),.38,.36,.29-.08*i)
        solo(pulse(0,0,i),pitch,.428,.348,-.184,"reed",None)
        celesta(pulse(0,0,i),pitch,.292,.382,.29)
    line(20,'F#3:3 D3:3 A3:6 G3:3 D4:3 G3:3 .:3','felt',.38,.22)
    for cut, frames, _, _ in fx.SWITCHES:
        for frame, label in frames:
            at = cut+(frame-1)/24
            note = TILES[label.upper()]
            celesta(at,note,.252,.17,.19,label.islower())
            wire(at,shift(note,-1),.196,.15,-.23)
    for intro, note, gain in [(24,'C#4',.32),(32,'B3',.38),(40,'B3',.413)]:
        s.strings(intro-.1,note,1.68,gain,-.05,.263,.52,.82)
        skin(intro+.46,.41,77,.08)
    for stage in (1,2):
        main, loop = PATHS[stage]
        # The two paths advance at different speeds.
        for i,label in enumerate(main):
            n = TILES[label.upper()]
            t = pulse(stage,0,i)
            solo(t,shift(n,-1),.53,min(.86,2.9/len(main)),-.269,"reed",None)
            wire(t+.026,n,.38,.41,-.21)
        for i,label in enumerate(loop):
            t = pulse(stage,1,i)
            n = TILES[label.upper()]
            celesta(t,n,.572,.42,.39,label.islower())
        join = 16+8*stage+fx.time_at(184)
        pitch = TILES[loop[0]]
        s.strings(t+.04,shift(n,-1),join-t-.14,.348,.26,.37,.39,.89)
        s.key(join,pitch,.371,.246,.09,"glass")
    # Closing both levers reunites the left and right hands.
    for i,label in enumerate(PATHS[3][0]):
        n = TILES[label.upper()]
        t = pulse(3,0,i)
        celesta(t,n,.522,.54,.146,label.islower())
        solo(t,n,.423,.37,-.123,"reed",None)
        wire(t+.01,shift(n,-1),.47,.41,.046)
    line(46,"B3:3 E4:3 G4:3 A4:3","bow",.256,-.214)


def solos():
    # The opening phrase leaves room for the short train whistle.
    line(.138,"F#4:2 B4:3 D5:1 .:4 C#5:2 B4:4 F#4:3 D4:3 E4:2","felt",.687,-.121)
    line(.147,"F#3:2 B3:3 D4:1 .:4 C#4:2 B3:4 F#3:3 D3:3 E3:2","wire",.48,.24)
    line(4,"G4:5 B4:2 A4:2 F#4:3 E4:3 C#4:3 A#3:4 .:2","reed",.545,-.13)
    line(4,"B4:2 D5:6 .:2 B4:2 C#5:5 E5:1 F#5:4 .:2","cel",.38,.33)
    line(8,"F#4:2 A4:3 D5!:4 E5:1 F#5:2 E5:5 C#5:2 A4:3 F#4:2 "
         "D4:3 F#4:4 B4:2 A4:3 G4:3 E4:3 D4:4 .:2","flute",.483,-.07)
    line(8,"F#3:5 A3:1 D4:4 A3:2 E4:6 C#4:4 A3:2 D4:3 F#4:6 B3:3 "
         "E4:4 .:2 A3:3 .:3","bow",.298,.19)
    dispatch()
    line(48,"D4:3 A4:2 D5:4 C#5:3 A#4:5 F#4:1 C#5:3 E5:3 "
         "D5:5 B4:2 F#4:3 D4:2","brass",.524,.16)
    line(48,"D5:3 F#5:2 A5:4 E5:3 .:4 C#5:2 A#4:4 C#5:2 D5:3 "
         "F#5:3 B5:2 A5:1 F#5:3","cel",.298,-.13)
    line(54,"B4:4 A4:2 F#4:2 G4:4 E4:2 A4:2 B4:2 C#5:4 A4:2 "
         "B4:6 G#4:4 E4:2 G4:3 A#4:3 D5:4 E5:2 F#5:3 E5:3 C#5:4 .:2",
         "reed",.537,-.152)
    line(54,"G3:3 B3:4 D4:2 B3:3 C#4:6 F#4:6 E4:5 B3:1 E4:3 B3:3 "
         "A#3:4 E4:2 G4:4 .:2 A4:9 .:3","bow",.394,.156)
    # Wide view. The brass recall the first train. At 70 s the river breaks in.
    theme = ("D4!:2 A4:3 D5!:4 C#5:3 B4:4 F#4:2 A4:2 C#5:4 "
             "D5:3 F#5:4 E5:2 D5:3")
    line(64,theme,"bow",.401,.046)
    line(64,theme,"flute",.317,-.257)
    line(64,"F#3:2 B3:3 D4:5 C#4:2 A3:6 E3:3 F#3:3 "
         "B3:5 D4:1 F#4:4 E4:2","brass",.451,.22)
    line(71.38,"B4:2 D5:1 G5:4 .:4 E5:3 B4:2 .:4 D5:3 A#4:2 G4:3 .:5",
         "flute",.299,-.26)
    line(74.62,"E4:4 D4:3 .:1 A3:6 D4:4 E4:4 C#4:6 .:3","bow",.271,.19)
    line(76,"F#4:5 E4:2 D4:4 C#4:5 .:3","wire",.371,.12)
    line(78.5,"A4:3 E4:3 C#4:3","felt",.52,.148)
    line(80,"D4!:3 A4:2 D5:4 C#5:3 B4:3 F#4:3 G4:3 E4:3 D4!:11","felt",.753,-.12)
    line(80,"D3:3 A3:2 D4:4 C#4:3 B3:3 F#3:3 G3:3 E3:3 D3:12","brass",.346,.156)
    for i,n in enumerate("D3 A3 E4 F#4 A4 D5".split()):
        wire(84.01+i*.041,n,.4,.98,-.48+.168*i)
    celesta(84.22,"D5",.36,1.87,.1)
    for i,pitch in enumerate(("D3","F#3","A3","D4")):
        s.strings(85.18+.021*i,pitch,1.32,.212-.026*i,.157*i-.265,.72,1.06,.47)
    for i,pitch in enumerate(("F#4","A4","D5")):
        s.key(85.31+.19*i,pitch,.29-.021*i,1.73,.261*i-.275,"glass")
    s.key(86.05,"D6",.219,1.42,.34,"glass")


def score():
    s.rng = np.random.default_rng(241591706)
    s.FRAMES = FRAMES
    s.dry, s.hall, s.echo = np.zeros((3,2,FRAMES),dtype="f")
    ensemble()
    solos()
    for t,dur,g in [(8,1.13,.123),(16,.9,.088),(24,.74,.082),(32,.54,.086),
                    (40,1.18,.115),(44,1.68,.145),(48,1.79,.159),(54,.81,.104),
                    (64,2.11,.174),(69.94,.83,.097),(80,1.2,.092)]:
        s.sweep(t,dur,.68,g,bright=t in (8,44,48,64,80))
    # A bell played backwards steals up to the start of the articulated melody.
    for at, pitch in [(16.625,"A4"),(44.292,"D4"),(64,"D5"),(80,"D5")]:
        t = s.clock(1.25)
        x = s.tau*s.hz(pitch)*t
        y = (.49*np.sin(x)+.24*np.sin(2.006*x)+.19*np.sin(4.033*x))*np.exp(-2.41*t)
        y *= s.ramp(t/.026)*(1-s.ramp((t-.92)/.33))
        s.mix(at-1.25,y[::-1],.379,.37,.86)
    s.space()
    # Shade the loudest octave doubling so the dialogue still reads at the crest.
    s.dry *= np.interp(np.arange(FRAMES)/SR,[0,16,19.9,22,24,39,44,61,64,77,80,87],
                       [1,1.132,1.08,.96,1.111,1.08,1,.993,.873,.901,1,1])
    return s.dry


def master(path, source, target, ceiling):
    x = s.band(source,29,17500)
    sos = signal.butter(2,[690,3620],btype="bandpass",output="sos",fs=SR)
    x -= .21*signal.sosfiltfilt(sos,x)
    x[:,:960] *= s.ramp(s.clock(.02)/.02)
    x[:,-SR:] *= 1-s.ramp(s.clock(1)/.954)
    meter = pyln.Meter(SR)
    x *= 10**((target-meter.integrated_loudness(x.T))/20)
    peak = abs(x).reshape(2,-1,48).max(axis=(0,2))
    reduction = np.minimum(1,ceiling/(ndimage.maximum_filter1d(peak,43)+1e-9))
    trim = ndimage.gaussian_filter1d(reduction,5)
    x *= np.interp(np.arange(FRAMES),np.arange(len(trim))*48+24,trim)
    x *= 10**((target-meter.integrated_loudness(x.T))/20)
    tp = max(abs(signal.resample_poly(channel,4,1)).max() for channel in x)
    assert x.shape==(2,FRAMES) and np.isfinite(x).all() and tp<.85
    path.parent.mkdir(exist_ok=True,parents=True)
    sf.write(path,x.T,SR,subtype="PCM_24")
    print(f"{path} {meter.integrated_loudness(x.T):.2f} LUFS, {20*np.log10(tp):.2f} dBTP, "
          f"peak trim {-20*np.log10(trim.min()):.2f} dB, L/R {np.corrcoef(x)[0,1]:.3f}",flush=True)


def check_cues():
    """Verify the sounding notes and their attacks against the route and motion."""
    import runpy

    root = Path(__file__).resolve().parents[2]
    proof = runpy.run_path(str(root/"solver/path/two_regions.py"))["check"](root/"data")
    board = runpy.run_path(str(root/"studio/signalbox/motion.py"))
    total = 0
    for stage, state in enumerate(proof["states"]):
        paths = PATHS[stage]
        assert state["mask"]==stage and tuple(state["paths"])==paths
        slots = board["berths"](paths)
        assert set(slots)==set(TILES)
        for lane, row in enumerate(paths):
            for i, name in enumerate(row):
                time = pulse(stage,lane,i)
                sample_number = round(SR*time)
                assert sample_number % (SR//24)==0
                frame = (sample_number//(SR//24))+1-24*(16+8*stage)
                x,y,strength = board["train"](stage,lane,paths,frame)
                assert strength>0 and np.allclose([x,y],slots[name.upper()][:2])
                total += 1
        if stage:
            cut, landings, lifts, _ = fx.SWITCHES[stage-1]
            assert cut==16+8*stage
            pick = {ch.upper():f for f,word in lifts for ch in word}
            assert len(landings)==8
            for f,ch in landings:
                key = ch.upper()
                assert ch in "".join(paths)
                assert board["CUES"][stage][key]==(pick[key],f)
    expected = [90.08,94.16,103.95,108.02,113.95,118.03,
                125.49,129.56,135.56,139.63,147.09,151.16]
    times = s.clock(8)
    hits = np.interp(10.5691-np.array(fx.AXLES),fx.position(times),times)
    assert np.allclose(expected,hits*24+1,atol=.006,rtol=0)
    print(f"{total} scheduled notes, 24 pickups and landings, 12 axle crossings OK")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,nargs="?",default=DEST)
    parser.add_argument("--only",choices=["score","foley"])
    parser.add_argument("--check", action="store_true",help="Check animation and route cues, skip recording.")
    args = parser.parse_args()
    if args.check:
        check_cues()
        raise SystemExit(0)
    if args.only!="foley":
        master(args.output/"score.wav",score(),-15.5,.744)
    if args.only!="score":
        master(args.output/"foley.wav",fx.render(),-32,.215)
