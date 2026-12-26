"""Before sunrise. Original score for the 104 s Iceland road film, 120 BPM."""
import argparse
import json
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy import ndimage, signal
import soundfile as sf

import synth as s

ROOT = Path(__file__).resolve().parents[2]
DEST = Path.home() / ".cache/one-way-feast/art/aurora/audio"
SR, N = s.RATE, 104*s.RATE
TAU = s.tau
# The order inside the data file assigns the letters. Each light owns a pitch.
NOTES = dict(zip("ABCDEFGH", "E4 F#4 E5 G4 F#5 B4 A4 D5".split()))
CUES = {
    "sphere": ("ADBHGECF", (25,61,73,85,97,109,121,157)),
    "baseline": ("FCEHGBDA", (193,229,241,253,265,277,289,337)),
    "strict": ("ABDGHECF", (433,481,505,529,553,577,601,649)),
}
STUDS = (32, 42)


def field(frame):
    return 12+(frame-1)/24 if frame <= 384 else 48+(frame-385)/24


def transpose(name, steps):
    return name[:-1]+str(int(name[-1])+steps)


def u(a,b):
    return s.rng.uniform(a,b)


def fiddle(at, name, hold, gain, pan, slide=0):
    """Solo bowed string. Two bridge spectra crossfade with pressure.

    slide is the pitch just before the note, in semitones relative to its target.
    The sympathetics follow the open E and B strings even after the bow lifts.
    """
    f = s.hz(name)
    t = s.clock(hold+.158)
    attack = min(.083,hold*.29)
    env = s.ramp(t/attack)*(1-s.ramp((t-hold)/.158))
    pressure = (.72+.25*np.sin(np.pi*t/(hold+.12))+.13*np.exp(-t*9)
                +.028*s.air(t,2,15))
    vib = .0057*s.ramp(t/.31)*np.sin(TAU*t*u(4.71,5.45)+.41*np.sin(t*8))
    speed = 1+vib+.0012*np.sin(12*t+u(0,6))+.00078*s.air(t,3,18)
    speed += ((2**(slide/12)-1)*np.exp(-t/.022)-.0045*np.exp(-t/.037))
    phase = np.cumsum(speed)*(TAU*f/SR)+.026*s.air(t,27,161)
    body, edge = np.zeros_like(t), np.zeros_like(t)
    for k in range(1, min(34, int(12000/f))):
        freq = f*k
        bridge = (.61+.57*np.exp(-((freq-521)/135)**2)
                  +.53*np.exp(-((freq-891)/210)**2)+.77*np.exp(-((freq-2430)/620)**2))
        amp = bridge*np.exp(-freq/5200)*np.sin(.84*k)/k**1.06
        partial = amp*np.sin(phase*k+u(-.37,.37))
        if k < 4:
            body += partial
        else:
            edge += partial
    tone = body+edge*(.59*pressure+.76*np.exp(-t*12))
    tone += s.air(t,1260,6170)*(.016+.098*np.exp(-t*39))
    tone *= env*pressure
    tone /= max(.19,np.sqrt(np.mean(tone*tone)))
    s.mix(at,tone,gain*.495,pan,.57,.13)
    if name[0] in "BEA":
        q = s.clock(hold+1.14)
        ring = np.sin(TAU*f*2.002*q)+.39*np.sin(TAU*f*3.008*q)
        s.mix(at,ring*s.ramp(q/.17)*np.exp(-2.45*q),gain*.106,-pan,.74)


def pipe(at, name, hold, gain, pan):
    """Air jet and a narrow stopped bore. A brief octave flutter starts the note."""
    f = s.hz(name)
    t = s.clock(hold+.17)
    jet = s.air(t,421,6610)
    puff = np.exp(-t*23)
    drift = .0039*np.sin(t*31.1)*s.ramp(t/.42)+.002*s.air(t,2,13)
    x = np.cumsum(1-.024*puff+drift)*(TAU*f/SR)+.013*jet
    y = np.sin(x)+(.13+.52*puff)*np.sin(2*x)+.095*np.sin(3*x)+.035*np.sin(5*x)
    y += (.042+.147*puff)*jet+.086*s.air(t,f*.91,f*1.09)
    env = s.ramp(t/.049)*(1-s.ramp((t-hold)/.17))*(.88+.09*np.sin(t*13))
    s.mix(at,y*env,gain,pan,.72,.23)


def lyre(at, name, hold, gain, pan):
    """Nail, paired strings, split bridge and short hollow wooden soundbox."""
    f = s.hz(name)
    t = s.clock(hold+.36)
    point = u(.189,.286)
    pick = s.air(t,800,6300)*np.exp(-t*125)
    box = np.sin(TAU*223*t)*np.exp(-t*37)+np.sin(TAU*467*t)*np.exp(-t*46)
    s.mix(at,(.143*pick+.088*box)*s.ramp(t/.0015),gain,pan,.2)
    for direction in (-1,1):
        x = TAU*f*(1+direction*u(.0008,.0028))*(t+.00018*(1-np.exp(-76*t)))
        y = np.zeros_like(t)
        for k in range(1,min(17,int(13000/f))):
            strength = np.sin(point*np.pi*k)*np.exp(-f*k/6700)/k**1.22
            fall = np.exp(-(1.24+.49*k**1.19)*(f/320)**.38*t)
            y += strength*fall*np.sin(k*x*(1+.000049*k*k))
        y *= s.ramp(t/.0028)*(1-s.ramp((t-hold)/.36))
        s.mix(at+.003*direction,y,gain*.77,pan+.12*direction,.39,.135)


def skin(at, gain, pan=0, rim=False):
    """Deep hide drum, with a hand behind the edge to choke the rebound."""
    t = s.clock(.59 if rim else 1.59)
    f = (127 if rim else 53)*u(.973,1.029)
    bend = t+.007*(1-np.exp(-t*61))+.0024*(1-np.exp(-t*190))
    y = np.zeros_like(t)
    for ratio, strength in ((1,1),(1.59,.41),(2.14,.38),(2.31,.28),(3.55,.19),(4.73,.11)):
        y += strength*np.sin(TAU*f*bend*ratio)*np.exp(-t*(14 if rim else 5)*ratio**.88)
    y += .264*s.air(t,110,1430)*np.exp(-t*49)+.075*s.air(t,3300,9200)*np.exp(-t*153)
    if not rim:
        # Beater striking the head, with a short wooden cavity resonance.
        y += (.63*np.sin(TAU*166*bend)+.45*np.sin(TAU*207*bend))*np.exp(-t*23)
        y += (.39*s.air(t,435,1430)+.14*s.air(t,2410,5730))*np.exp(-t*67)
    s.mix(at,y*s.ramp(t/.0038),gain,pan,.39 if rim else .22)


# Bass, low fifth or inversion, inner line and two upper neighbours.
VOICES = {
    "e": "E2 B2 G3 B3 F#4", "g": "G2 D3 G3 B3 E4",
    "d": "D2 A2 F#3 A3 E4", "c": "C2 G2 E3 B3 D4",
    "a": "A1 E3 A3 C#4 F#4", "m": "A1 E3 G3 C4 B4",
    "b": "B1 F#3 B3 D4 F#4", "s": "B1 F#3 A3 B3 E4",
    "v": "B1 F#3 A3 B3 D#4", "x": "F#2 C3 A3 C4 E4",
    "f": "F#2 C#3 A3 C#4 E4", "i": "E2 B2 E3 G#3 F#4",
    "j": "G#2 D#3 G#3 B3 E4", "k": "C#2 G#2 E3 B3 G#4",
    "l": "E2 A2 E3 C#4 F#4", "z": "E2 B2 E3 G#3 B3",
}
# Chord, bow pressure, travel rhythm. 0 leaves the bar unmetered.
BARS = [
    ("e",.94,3),("d",.84,2),("c",.87,2),("e",.76,1),("a",.53,0),("s",.76,2),
    ("e",.81,2),("g",.66,1),("d",.68,1),("b",.75,2),
    ("e",.83,2),("d",.74,2),("g",.78,2),("e",.85,3),
    ("a",.88,3),("f",.77,3),("g",.56,0),("d",.68,2),("e",.82,3),
    ("a",.81,3),("b",.82,3),("g",.51,0),("c",.67,1),("v",.77,2),
    ("e",.86,3),("e",.59,1),("m",.72,2),("d",.76,2),("b",.79,2),
    ("a",.85,3),("c",.62,0),("x",.72,1),
    ("e",.89,3),("d",.91,3),("c",.96,3),("m",.94,3),("d",1,3),("s",.92,1),
    ("e",.52,0),("b",.47,1),("m",.57,1),("e",.62,2),
    ("c",.65,1),("x",.64,1),("s",.74,2),("v",.45,0),
    ("i",1,3),("d",.99,3),("j",.91,2),("k",.87,2),("l",.82,1),("z",.61,0),
]


def chase(at, root, parts, power):
    """Damped low strings and a lighter answering bow on the right."""
    low = transpose(root,1)
    if at in STUDS:
        if at == STUDS[0]:
            s.bass(at,root,1.46,.24)
        return
    pattern = (0,3,6) if at in (28,34,38) else (0,2,5)
    for i,beat in enumerate(pattern):
        offset = at+.25*beat
        g = power*(1,.67,.86)[i]
        skin(offset,1.04*g,-.05)
        s.bass(offset,root,.096,.55*g)
        s.strings(offset-.029,low,.126,.65*g,-.14,.056,.133,1.02)
        lyre(offset,low,.186,.803*g,-.34)
        if at != 40 or i < 2:
            lyre(offset+.252,parts[1+i%2],.148,.43*g,.31)
            skin(offset+.254,.27*g,.25,True)
        if at in (30,36,40):
            s.strings(offset+.211,parts[0],.105,.34*g,.24,.071,.134,.91)
    if at in (34,36):
        s.strings(at,parts[1],1.5,.154,.2,.62,.39,.66)


def ensemble():
    for bar,(chord,power,pace) in enumerate(BARS):
        at = bar*2
        root,*parts = VOICES[chord].split()
        if 28 <= at < 44:
            chase(at,root,parts,power)
            continue
        if 80 <= at < 84:
            # The three mechanisms do the work of percussion here.
            s.bass(at,root,1.29,.227)
            s.strings(at,parts[0],1.5,.181,.19,.32,.58,.47)
            continue
        ending = at >= 100
        duration = 1.79 if at != 102 else .76
        if at == 90:
            duration = .61  # leave room for the camera to breathe
        s.bass(at,root,duration,.537*power)
        for i,(name,pan) in enumerate(zip(parts,(.26,-.31,.04,-.18))):
            start = at+u(-.105,.038)
            attack = .135 if at == 0 else u(.21,.53)
            gain = (.356,.309,.28,.207)[i]*power
            s.strings(start,name,duration,gain,pan,attack,.94 if ending else .58,.44+power*.35)
        if not pace:
            continue
        # The road is grouped 3+3+2 eighth notes, mirrored after the map turns.
        reverse = 50 <= at < 64
        pattern = (0,2,5) if reverse else (0,3,6)
        for i,beat in enumerate(pattern):
            onset = at+beat*.25
            strength = (1,.63,.72)[i]*power
            if pace >= 2 or not i:
                skin(onset,(.58,.89,1.14)[pace-1]*strength,.055*(i-1))
            if pace >= 2:
                pitch = transpose(root,1) if i == 0 else parts[0 if i == 1 else 1]
                s.strings(onset-.023,pitch,.113,.376*strength,.13,.061,.152,.95)
            if pace == 3:
                skin(onset+.244,.257*strength,.31,True)
                s.beat(onset+.256,.059*strength,"sand",-.38)
        if pace == 3 and bar % 2:
            skin(at+1.872,.113,-.27,True)
        arp = (0,2,1,3,2,1,3,2) if bar%2 else (0,1,3,2,1,3,0,2)
        for i,j in enumerate(arp[::-1] if reverse else arp):
            if pace < 3 and i not in (1,3,5,6):
                continue
            if pace == 1 and i%2:
                continue
            pan = -.46 if i%2 else .39
            pitch = transpose(parts[j],1) if s.hz(parts[j]) < 151 else parts[j]
            lyre(at+i*.25+u(.003,.014),pitch,.348,power*(.429 if i in pattern else .304),pan)


def line(at, spec, instrument, gain, pan):
    """One unit is an eighth note. ! marks a bow accent, ~ a short slide."""
    previous = None
    for token in spec.split():
        name,units = token.split("/")
        length = int(units)*.25
        if name != "-":
            pitch = name.strip("!~")
            g = gain*(1.14 if "!" in name else 1)*u(.93,1.035)
            hold = length-min(.071,.19*length)
            if instrument == fiddle:
                bend = 0
                if "~" in name and previous:
                    bend = np.clip(12*np.log2(s.hz(previous)/s.hz(pitch)),-2,2)
                instrument(at,pitch,hold,g,pan,bend)
            else:
                instrument(at,pitch,hold,g,pan)
            previous = pitch
        at += length
    return at


def tune(at, route, lengths, instrument, gain, pan, octave=0, major=False):
    seq = []
    for i,(key,units) in enumerate(zip(route,lengths,strict=True)):
        pitch = transpose(NOTES[key],octave)
        if major and key == "D":
            pitch = pitch.replace("G","G#")
        mark = "!" if i in (0,1,6) else "~" if i == 2 else ""
        seq.append(f"{pitch}{mark}/{units}")
    return line(at," ".join(seq),instrument,gain,pan)


def lamps():
    for kind,(route,frames) in CUES.items():
        for i,(key,frame) in enumerate(zip(route,frames)):
            at = field(frame)
            note = NOTES[key]
            side = -.42+.12*i
            hold = min((field(frames[i+1])-at)-.072 if i < 7 else 1.17,1.44)
            if kind == "sphere":
                pipe(at,note,hold,.346,side*.63)
                lyre(at,note,hold,.77,-side)
            elif kind == "baseline":
                fiddle(at,note,hold,.612,.095)
                lyre(at,transpose(note,-1),hold,.67,side)
            else:
                lyre(at,note,hold,.87,-side)
                fiddle(at,transpose(note,-1),hold,.57,-.15)
                pipe(at,note,hold,.273,.22)
            s.key(at,transpose(note,1),.279 if i not in (0,7) else .366,.71,side,"glass")


def solos():
    route = CUES["baseline"][0]
    hook = (3,3,2,5,2,1,5,8)
    # The same eight notes will later be articulated by the map itself.
    tune(.015,route,hook,fiddle,.691,-.11)
    tune(.018,route,hook,lyre,.808,.29,-1)
    line(.021,"B5/2 -/1 E6/3 F#6/2 D6/5",lyre,.309,.45)
    line(2,"D4/5 E4/3 E4/4 B3/2 D4/2 B3/8",pipe,.27,.25)
    line(7.5,"E4/1 F#4/1 A4/4 C#5~/3 B4/1 F#4/3 E4/3 D#4/1 B3/1",fiddle,.465,.09)
    line(8.5,"E5/2 A5/1 F#5/3 -/2 B4/2 F#5/2",lyre,.512,-.42)
    lamps()
    line(12,"B3/3 G3/1 E3/5 -/3 B3/3 D4/1 A3/5 F#3/3 B3/7",fiddle,.339,-.19)
    line(18.5,"B3/3 D4/2 F#4/1",lyre,.693,.18)
    line(25.5,"D4/1 B3/1 E4/3 B4/2 G4/1 F#4/2 E4/4",pipe,.297,.26)
    line(28,"E3!/3 A3/1 -/2 C#4/2 B3/2 -/1 A3/1 F#3/2 -/2",fiddle,.403,-.14)
    # Only the first pass is doubled. On the repeat, the studs carry the tune.
    line(STUDS[0],"F#4/2 G4/2 A4/2 B4/2",lyre,.667,-.17)
    line(34,"A4/3 E5/2 F#5/1 D5/2 B4/3 -/2 G4/1 B4/2 "
            "C#5/3 -/1 E5/2 F#5/1 -/1 D5/2 B4/1 -/1 F#4/2 -/2",pipe,.344,.16)
    line(36.75,"G3/1 B3/2 A3/3 E4/1 -/1 C#4/2 B3/2 -/1 D4/1 B3/2",fiddle,.301,-.19)
    line(44,"G4/5 E4/2 C4/1 D#4~/5 F#4/2 B4/1",fiddle,.47,.15)
    tune(48,route,(1,1,1,1,1,1,1,1),lyre,.697,-.19)
    line(60,"G4/2 E4/4 C4/2 A3/2 C4/2 E4/2 F#4/1 A4/1",fiddle,.36,.18)
    # The detour keeps the order but stretches the last interval.
    tune(64,route,(3,3,2,5,2,1,5,11),fiddle,.653,-.13)
    line(65,"E4/2 F#4/2 D4/3 B3/1 A3/4 G3/3 B3/3 C4/2 E4/4 G4/4",fiddle,.437,.253)
    line(67.5,"F#5/2 G5/4 E5/2 D5/2 C5/3 B4/3 A4/2 "
              "A4/3 D5/3 E5/2 F#5/4 B4/4",pipe,.388,.213)
    line(72,"F#4!/3 A4/3 D5/2 E5~/4 B4/3 -/1",fiddle,.561,-.14)
    line(76,"B3/1 E4/3 -/3 G4/1 F#4/4 D4/3 -/1 "
            "-/8 B4/4 G4/1 E4/3",lyre,.756,-.21)
    line(78,"B3/4 F#3/3 -/1",fiddle,.371,.23)
    line(84,"E4/3 G4/1 C5/3 B4/1 A4~/3 F#4/2 E4/3 "
            "B3/3 E4/2 F#4/1 B4/2 D#4/3",fiddle,.439,-.21)
    line(86.5,"A4/2 C5/3 E5/1 F#5/2 B4/3 -/1 D#5/3",lyre,.531,.21)
    # Dawn. Turn G natural into G sharp. Let the answer sound in both octaves.
    tune(92,route,hook,fiddle,.726,-.16,major=True)
    tune(92.008,route,hook,pipe,.34,.26,major=True)
    tune(92.017,route,hook,lyre,.754,.02,-1,True)
    line(92,"E3/3 G#3/3 B3/2 A3!/5 D4/3 E4/5 D#4~/3 C#4/5 B3/3",fiddle,.45,.29)
    line(99.25,"B4/1 C#5/1 E5/1 F#5~/3 C#5/2 B4/3 E5/4",fiddle,.431,-.12)
    for i,pitch in enumerate("E3 B3 E4 G#4 B4 E5".split()):
        lyre(101.93+.036*i,pitch,1.27,.543-.032*i,-.45+.166*i)
    s.key(102.151,"E6",.177,1.3,.31,"glass")


def score():
    s.rng = np.random.default_rng(22127676)
    s.FRAMES = N
    s.dry,s.hall,s.echo = np.zeros((3,2,N),dtype="f")
    ensemble()
    solos()
    for at,lead,level in [(4,.88,.094),(12,1.51,.139),(20,1,.119),(28,1.3,.151),
                          (34,.57,.072),(40,1.7,.124),(48,1.48,.139),(50,.6,.078),
                          (64,1.71,.149),(72,1.47,.135),(76,.7,.061),(92,1.2,.184)]:
        s.sweep(at,lead,.79,level,bright=at in (12,28,48,64,92))
    s.space()
    # Clear the reflections too. The street remains audible.
    for start,stop,fade,depth in [(41.92,43.82,.33,.95),(47.75,47.98,.07,1)]:
        a,b = round((start-fade)*SR),round((stop+.02)*SR)
        t = np.arange(a,b)/SR
        s.dry[:,a:b] *= 1-depth*s.ramp((t-start+fade)/fade)*(1-s.ramp((t-stop)/.02))
    return s.dry


def master(path,source,target):
    x = s.band(source,29,17600)
    if target > -20:
        x -= .158*signal.sosfiltfilt(signal.butter(2,(761,3500),"bandpass",fs=SR,output="sos"),x)
        # Stereo-linked, slow levelling. Preserve the bridge and the release.
        rms = np.sqrt(ndimage.gaussian_filter1d((x*x).reshape(2,-1,480).mean(axis=(0,2)),23))
        x *= np.interp(np.arange(N),np.arange(rms.size)*480+240,(1+(rms/.47)**2)**-.19)
    x[:,:960] *= s.ramp(s.clock(.02)/.02)
    x[:,-SR:] *= 1-s.ramp(s.clock(1)/.962)
    meter = pyln.Meter(SR)
    x *= 10**((target-meter.integrated_loudness(x.T))/20)
    peak = abs(x).reshape(2,-1,48).max(axis=(0,2))
    ceiling = .737 if target > -20 else .23
    reduction = np.minimum(1,ceiling/(ndimage.maximum_filter1d(peak,43)+1e-9))
    trim = ndimage.gaussian_filter1d(reduction,5)
    x *= np.interp(np.arange(N),np.arange(len(trim))*48+24,trim)
    x *= 10**((target-meter.integrated_loudness(x.T))/20)
    assert x.shape == (2,N) and np.isfinite(x).all() and np.max(abs(x)) < .86
    path.parent.mkdir(exist_ok=True,parents=True)
    sf.write(path,x.T,SR,subtype="PCM_24")
    out,rate = sf.read(path,dtype="float32")
    assert rate == SR and out.shape == (N,2) and sf.info(path).subtype == "PCM_24"
    tp = max(abs(signal.resample_poly(c,4,1)).max() for c in out.T)
    assert tp < .87
    print(f"{path} {meter.integrated_loudness(out):.2f} LUFS, {20*np.log10(tp):.2f} dBTP, "
          f"peak trim {-20*np.log10(trim.min()):.2f} dB, L/R {np.corrcoef(out.T)[0,1]:.3f}",flush=True)


def check_motion(art):
    from ice_fx import AXLES, LAMP_X

    survey = json.loads((art/"icefield/survey.json").read_text())
    # Positions projected from the animated mesh in the saved Blender
    # file include the beacon's changing height and the camera lens.
    labels = json.loads((art/"icefield/labels.json").read_text())
    assert labels["size"] == [3840,2160] and labels["fps"] == 24
    for kind,(route,frames) in CUES.items():
        mode = "globe" if kind == "sphere" else kind
        path = survey["paths"][mode]
        marker = labels["beats"][mode]
        assert path["order"] == marker["order"] == route
        assert tuple(path["beats"]) == tuple(marker["frames"]) == frames
        for key,frame,x in zip(route,frames,LAMP_X[kind],strict=True):
            i = labels["names"].index(key)
            assert labels["visible"][frame-1][i]
            assert abs(labels["xy"][frame-1][i][0]-x) <= .5
    with np.load(art/"looproad/town.npz") as road:
        for key,at,axles in zip(("first","second"),STUDS,AXLES,strict=True):
            for i,d in enumerate(road[key]):
                times = np.interp(d+np.array([-1.31,0,1.31]),road["drive"][:480],np.arange(480))/24+28
                a,b = axles[i]
                assert np.allclose(times,at+i*.5+np.array([a,0,b]),atol=1/SR,rtol=0)
    print("24 map positions, 8 stud lights, 16 axle contacts OK")


def check():
    sphere = json.loads((ROOT/"data/iceland.json").read_text())
    routes = json.loads((ROOT/"data/iceland-roads/routes.json").read_text())["routes"]
    letters = dict(zip(sphere["nodes"],NOTES,strict=True))
    order = "".join(letters[n] for n in sphere["order"])
    assert order == CUES["sphere"][0]
    for kind,(sequence,frames) in CUES.items():
        if kind != "sphere":
            assert sequence == routes[kind]["order"]
        assert len(frames)==len(NOTES) and set(sequence)==set(NOTES)
        print(kind," ".join(f"{NOTES[key]}@{field(f):g}" for key,f in zip(sequence,frames)))
    assert routes["detour"]["order"] == CUES["baseline"][0]
    assert len(BARS)*2*SR == N


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,nargs="?",default=DEST)
    parser.add_argument("--only",choices=("score","foley"))
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--motion",type=Path,help="Also check against the icefield and looproad rig caches in ART.")
    args = parser.parse_args()
    check()
    if args.motion:
        check_motion(args.motion)
    if not args.check:
        if args.only != "foley":
            master(args.output/"score.wav",score(),-15.5)
        if args.only != "score":
            import ice_fx
            master(args.output/"foley.wav",ice_fx.render(CUES,STUDS,field),-32)
