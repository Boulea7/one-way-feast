"""Duas respostas. Original 44 s score and Foley for 《一座商场，两个答案》.

From the project root, using the same soundfile / pyloudnorm environment as variations.py:
    env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
        nice -n 18 .venv/bin/python -B studio/score/riopreto.py [output_directory]
"""

import argparse
from pathlib import Path
import re

import numpy as np
import pyloudnorm as pyln
from scipy import ndimage, signal
import soundfile as sf

import foley as fx
import synth as s

DEST = Path.home() / ".cache/one-way-feast/art/riopreto/audio"
BPM = 120
BAR = 4 * 60 / BPM
STEP = BAR / 16
FRAMES = round(22 * BAR * s.RATE)


def nylon(at, note, gain, hold, pan):
    """Nail and flesh. A change of plucking point moves the spectral notches."""
    t = s.clock(hold + .094)
    f = s.hz(note)
    r = s.rng.uniform(.138, .229)
    phase = s.tau * f * (t + .00018 * (1 - np.exp(-t * 68)))
    y = np.zeros_like(t)
    for k in range(1, min(18, int(9800 / f))):
        h = k * f
        bridge = .87 + .38 * np.exp(-((h - 327) / 105)**2)
        partial = np.sin(np.pi * k * r) / k**1.26
        y += (bridge * partial * np.exp(-(1.72 + .72 * k) * (f / 302)**.32 * t)
              * np.sin(k * phase * (1 + k*k*.000022) + .16*k))
    y += .064 * s.air(t, 630, 5100) * np.exp(-112*t)
    y *= s.ramp(t/.0023) * (1 - s.ramp((t - hold)/.094))
    s.mix(at, y, gain, pan, .21, .04)


def tine(at, note, gain, hold, pan):
    """Electric piano reeds, rounded hammer attack and a shallow stereo tremolo."""
    t = s.clock(hold + .25)
    x = s.hz(note) * t * s.tau
    bend = (.38 * np.exp(-9*t) + .105) * np.sin(x * 2.002)
    y = np.sin(x + bend) + .21*np.sin(2*x + .35)*np.exp(-4*t)
    y += .16*np.sin(x*1.003 + .7) + .105*np.sin(x*5.04)*np.exp(-19*t)
    y += .043*s.air(t, 490, 3800) * np.exp(-83*t)
    y *= np.exp(-1.09*t) * s.ramp(t/.006) * (1-s.ramp((t-hold)/.25))
    s.mix(at, y, gain, pan + .17*np.sin((at+t)*s.tau*3.5), .27, .13)


def rosewood(at, note, gain, hold, pan):
    """A soft mallet over tuned wood and a short resonating tube."""
    t = s.clock(hold + .33)
    x = s.hz(note) * t * s.tau
    y = np.sin(x)*np.exp(-3.6*t) + .18*np.sin(2.01*x)*np.exp(-10*t)
    y += .25*np.sin(3.986*x)*np.exp(-18*t) + .088*np.sin(9.92*x)*np.exp(-45*t)
    y += .094*s.air(t, 920, 4600)*np.exp(-107*t)
    s.mix(at, y*s.ramp(t/.0026)*(1-s.ramp((t-hold)/.33)), gain, pan, .38, .21)


def upright(at, note, gain, hold):
    t = s.clock(hold + .12)
    x = s.tau * s.hz(note) * (t + .0007*(1-np.exp(-48*t)))
    y = np.sin(x) + (.32+.25*np.exp(-11*t))*np.sin(2.001*x+.25)
    y += (.21*np.sin(3*x) + .14*np.sin(4.01*x) + .12*np.sin(6*x))*np.exp(-3.2*t)
    y += .115*s.air(t, 200, 1250)*np.exp(-62*t)
    y *= s.ramp(t/.008) * (.32+.72*np.exp(-2.18*t)) * (1-s.ramp((t-hold)/.12))
    s.mix(at, np.tanh(1.24*y), gain, -.025, .071)


def seeds(at, gain, pan, length):
    t = s.clock(length)
    r = t/length
    # Individual beads hit the shell during the reversal of the wrist.
    bursts = .5 + np.abs(s.air(t, 72, 920))*.54
    shell = s.air(t, 5260, 12700) + .27*s.air(t, 1880, 4900)
    s.mix(at, shell*bursts*s.ramp(r/.23)*(1-s.ramp((r-.19)/.81)), gain, pan, .12)


def stick(at, gain, pan):
    t = s.clock(.158)
    y = .32*s.air(t, 1100, 8100)*np.exp(-216*t)
    for f, amp, decay in [(438, .95, 59), (865, .55, 78), (1564, .41, 118), (2415, .38, 155)]:
        y += amp*np.sin(s.tau*t*f*s.rng.uniform(.98, 1.02))*np.exp(-t*decay)
    s.mix(at, s.ramp(t/.00072)*y, gain, pan, .22)


# Root, alternating bass, then the upper four strings. Enharmonics follow synth.hz.
VOICES = {
    'F6':  'F2 C2 A3 D4 G4 C5',
    'F9':  'F2 C2 A3 C4 E4 G4',
    'F13': 'F2 C2 A3 D4 D#4 G4',
    'Db9': 'C#2 G#1 F3 C4 D#4 G#4',
    'Gm':  'G1 D2 A#3 D4 F4 A4',
    'C13': 'C2 G1 A#3 D4 E4 A4',
    'C7b': 'C2 G1 A#3 C#4 E4 G#4',
    'Eh':  'E2 A#1 G3 A#3 D4 G4',
    'A7b': 'A1 E2 G3 A#3 C#4 E4',
    'Dm':  'D2 A1 F3 C4 E4 A4',
    'G13': 'G1 D2 F3 B3 E4 A4',
    'Eb9': 'D#2 A#1 G3 D4 F4 A#4',
    'Bbm': 'A#1 F2 G#3 C4 C#4 F4',
    'Eb13':'D#2 A#1 G3 C4 C#4 F4',
    'Am':  'A1 E2 G3 B3 C4 E4',
    'D7b': 'D2 A1 F#3 C4 D#4 A4',
    'Bb9': 'A#1 F2 A3 C4 D4 F4',
    'Bb6m':'A#1 F2 G3 C4 C#4 F4',
}
# A slash marks two chords in the same bar, changing on beat three.
CHART = (
    'F6 Db9 Gm/C13 '
    'F9 Eh/A7b Dm/G13 Gm C13/C7b F6 '
    'Eb9 Db9/C13 Bbm/Eb13 Am/D7b Gm/C13 F9/F13 '
    'Bb9 Bb6m Am/D7b Gm C13/C7b F6 F6'
).split()
POWER = (.81,.71,.81, .94,.87,.78,.81,.92,.83, .76,.84,.91,1,.96,.97,
         .71,.76,.84,.95,1,.91,.56)


def comp(bar, chord, power):
    at = bar * BAR
    halves = chord.split('/')
    root, fifth, *notes = VOICES[halves[0]].split()
    alt, _, *answer = VOICES[halves[-1]].split()
    u = s.rng.uniform
    if bar == 21:
        return
    if bar in (0, 1, 9, 10, 15, 16, 20):
        for i, note in enumerate(notes):
            tine(at+.012*i, note, .181*power, .77 if len(halves)>1 else 1.44, .35-.183*i)
    if bar in (0, 1, 15, 16):
        strokes = (3, 8, 11)
    elif bar == 20:
        strokes = (0, 3, 6, 10)
    else:
        strokes = ((0,3,6,10,13), (2,5,8,11,14), (0,3,7,8,12), (0,3,6,9,12,14))[bar%4]
    for j, step in enumerate(strokes):
        hand = (notes if step < 8 else answer)
        if step in (7, 14) or (bar+j)%5 == 2:
            hand = hand[1:3]
        strength = (.61 if step in (7,14) else .82 if j%2 else 1)*power
        pos = at + step*STEP + u(.003,.014)
        hold = .098 if j%2 or step in (6,7,14) else .235
        for i,n in enumerate(hand if j%2 == 0 else hand[::-1]):
            nylon(pos+i*.006, n, strength*u(.32,.417), hold, -.38+.052*i)
    if bar in (0,1,9,15,16,20):
        upright(at+.012, root, power*.91, 1.41 if bar == 20 else .79)
        if bar != 20:
            upright(at+1.012, fifth, power*.67, .51)
        return
    for j, n, v, hold in [(0,root,.92,.54), (6,fifth,.49,.124),
                          (8,alt if len(halves)>1 else fifth,.84,.57), (14,alt,.47,.123)]:
        if j == 14 and bar%3 != 0 or j == 6 and bar in (5,7,11,19):
            continue
        upright(at+j*STEP+u(.004,.016), n, v*power, hold)


def groove(bar, power):
    if bar in (0,1,15,21):
        return
    u = s.rng.uniform
    at = bar*BAR
    if bar == 20:
        s.beat(at, .53)
        seeds(at, .068, .31, .22)
        return
    sparse = bar in (2, 5, 9, 10, 16)
    for j in range(16):
        if (sparse and j%2) or (bar in (5,19) and j>=7):
            continue
        v = (.057,.021,.079,.031)[j%4] * u(.83,1.09)
        seeds(at + j*STEP + u(-.012,.001) + .012*(j%2), v*power, .44+.14*np.cos(j), u(.061,.109))
    for j in ((0,8) if sparse else (0,6,8,14)):
        s.beat(at + j*STEP, (.66 if j%8==0 else .31)*power)
    if sparse:
        return
    for j in ((3,6,10,13) if bar%2 else (0,4,7,11,14)):
        stick(at + j*STEP + u(.004,.016), power*(.231 if j in (3,4,10,11) else .107), .22)
    if bar in (4,7,11,12,13,14,18,19):
        s.beat(at+1.508, .114*power, 'brush', -.35)


# Each note has a sixteenth-note start and pitch. Spaces in the part are intentional.
HOOK = '0A4 3F5 5E5 6C5 11D5'
LINES = [
    HOOK, '2C5 5G#4 8F4 12D#4', '0D4 3F4 6A4 10G4 14C5',
    HOOK, '1A#4 4G4 8E4 11C#5 14A#4', '0A4 3F4 6E4 8B3',
    '4D4 7A4 9G4 10F4 14D4', '2E4 5G4 8A#4 11C#5', '2C5 6A4 11G4 14F4',
    '0G4 3D5 5C5 6A#4 11F5', '1D#5 4C5 8A4 11E4',
    '1F4 4G#4 8C5 11F5 13D#5 14C#5',
    '0C5 3E5 6B4 8A4 11F#4 14D#4', '0D4 3A4 5G4 6F4 11E4 14G4',
    '1A4 4C5 6E5 8D5 11A4', '2F4 5C5 7A4 8D5', '3C#5 6G4 10F4',
    '0E4 3C5 5B4 6G4 9F#4 12A4', '0A#4 3F5 5D5 6A4 11G4',
    '2E4 6G4 8G#4 11A#4 14C5', HOOK, '0C5 3A4 6F4',
]


def score():
    s.rng = np.random.default_rng(230192)
    s.FRAMES = FRAMES
    s.dry, s.hall, s.echo = np.zeros((3,2,FRAMES), dtype='f')
    assert len(CHART) == len(POWER) == len(LINES) == 22
    for b,(chord,power,line) in enumerate(zip(CHART, POWER, LINES)):
        comp(b, chord, power)
        groove(b, power)
        parts = [(int(step), pitch) for step, pitch in re.findall(r'(\d+)([A-G]#?\d)', line)]
        assert len(parts) == len(line.split()) and all(0 <= step < 16 for step, _ in parts)
        for i,(step,n) in enumerate(parts):
            at = b*BAR + step*STEP + s.rng.uniform(.003, .015)
            next_step = parts[i+1][0] if i+1 < len(parts) else 16
            hold = (next_step - step)*STEP*.76
            g = power * (.94 if step in (0,3,8,11) else .77) * s.rng.uniform(.94,1.04)
            if b in (1,4,5,9,10,15,16,21):
                tine(at, n, .58*g, hold, .135)
                nylon(at+.008, n, .46*g, hold, -.08)
            else:
                rosewood(at, n, .59*g, hold, .084)
                tine(at+.009, n, .275*g, hold, -.19)
            if b in (3,11,13,18,20) and step in (0,3,6,8,11):
                lower = n[:-1]+str(int(n[-1])-1)
                nylon(at+.017, lower, .48*g, hold, .36)
    # A sustained string answer crosses the elevator shot, then returns under the two figures.
    for at, length, notes, gain in [
        (5.67,2.29,'C4 E4 G4',.112), (11.64,2.32,'A#3 F4 A4',.13),
        (15.82,2.12,'A3 D4 G4',.106), (17.79,2.18,'A#3 D4 F4',.174),
        (19.83,1.07,'G#3 C4 D#4',.16), (20.86,1.17,'A#3 D4 E4',.14),
        (21.86,2.04,'G#3 C#4 F4',.123), (27.83,1.12,'A3 C4 E4',.118),
        (28.87,1.08,'A3 D4 D#4',.134), (29.87,2.08,'A3 C4 D4',.125),
        (31.74,2.22,'G3 C4 C#4',.151), (33.8,1.1,'G3 B3 C4',.14),
        (34.86,1.04,'F#3 A3 C4',.14), (35.82,2.09,'F3 A#3 D4',.15),
        (37.87,2.01,'E3 A#3 E4',.179), (39.79,2.77,'F3 A3 D4',.14),
    ]:
        for i,n in enumerate(notes.split()):
            s.strings(at,n,length,gain,(-.31,.27,.09)[i],.35,.46,.71)
    for at,n in [(6.04,'A5'), (16.29,'C6'), (23.02,'C6'), (29,'D6'), (40.38,'F6')]:
        s.key(at,n,.164,.63,.37,'glass')
    for i,n in enumerate('F3 A3 D4 G4 C5'.split()):
        nylon(42.646+i*.025,n,.322,.53,-.4+i*.21)
    s.space()
    return s.dry


def chime(at, note, gain, pan):
    t = fx.clock(1.23)
    f = s.hz(note)
    v = fx.mode(t,f,.189) + .34*fx.mode(t,f*1.004,.212)
    v += .32*fx.mode(t,2.009*f,.128) + .18*fx.mode(t,3.73*f,.051)
    v += .079*fx.air(t,3200,10200)*np.exp(-t*160)
    fx.put(at, fx.ease(t/.0014)*v, gain, pan)


def receipt():
    t = fx.clock(1.45)
    speed = (.76+.24*fx.ease(t/.1)-.37*fx.ease((t-1.33)/.11))
    speed *= 1+.032*np.sin(39*t) + .015*fx.air(t,6,32)
    x = s.tau*np.cumsum(114*speed)/s.RATE
    motor = .24*np.sin(2*x)+.142*np.sin(4*x)+.058*np.sin(11*x)
    paper = .44*fx.air(t,540,2200)+.32*fx.air(t,3100,8800)
    rasp = (1+.24*np.sin(x)+.21*np.cos(x/6)+.16*fx.air(t,5,22))*paper
    env = fx.ease(t/.025)*(1-fx.ease((t-1.394)/.054))
    fx.put(.35, env*(motor+rasp), .029, -.09+.16*t)
    for i in range(25):
        fx.fleck(.38+i*.056,.041, -.15+.012*i, 826+i*7, .25)
    fx.contact(.35,258,.083,-.15,.52)
    fx.rustle(.53,.29,.019,.07,10)
    fx.rustle(1.21,.33,.024,.13,13)
    fx.rustle(1.61,.24,.051,.21,17)
    fx.contact(1.787,305,.081,.15,.43)
    chime(1.85,'C6',.118,-.09)
    chime(4,'D6',.101,.11)


def atlas():
    fx.whoosh(5.978,.54,.384,.066,-.49,.41)
    fx.contact(6.033,126,.079,.12,.81)
    for i in range(23):
        u = i/22
        at = 6.347 + 3.838*(u*.62+.38*fx.ease(u))
        pos = .54*np.sin(i*2.38)
        fx.contact(at,488+273*u,.018+.026*(i%5==0),pos,fx.rng.uniform(.24,.39))
        fx.fleck(at+.002,.024,pos,1730+838*u)
    fx.whoosh(10.953,.31,.242,.045,.34,-.26)
    # Two pencil strokes. The tip catches on the paper as it changes direction.
    for at, duration, a, b in [(12.5,1.51,-.52,.21), (14.21,1.79,.21,.49)]:
        t = fx.clock(duration)
        v = t/duration
        scrape = fx.air(t,890,4200)*.43 + fx.air(t,4300,8600)*.31
        nib = (.57+.12*np.cos(t*32)+.14*fx.air(t,4,27))*scrape
        nib += .28*fx.air(t,260,690)
        fx.put(at,nib*np.sin(np.pi*v)**.74,.031,a+(b-a)*fx.ease(v))
        fx.contact(at+duration,411,.055,b,.42)
    fx.contact(16.3,157,.134,.2,.88)
    chime(16.305,'A5',.078,.16)


def arcade():
    fx.whoosh(18.02,.55,.56,.051,.37,-.46)
    t = fx.clock(3.89)
    speed = fx.ease(t/.72)*(1-fx.ease((t-2.62)/1.23))
    x = s.tau*np.cumsum((48+72*speed)*(1+.009*fx.air(t,2,6)))/s.RATE
    lift = .46*np.sin(x) + .14*np.sin(3.005*x) + .35*fx.air(t,78,360)
    fx.put(18.365,lift*speed,.029,.04)
    fx.contact(22.195,157,.071,.12,.72)
    fx.whoosh(22.94,.61,.27,.047,-.48,.38)
    for at, side, f, bounce in [(23.3,-.38,1390,.063), (25.72,.36,1670,.045), (28.416,-.14,1170,.092)]:
        fx.rustle(at-.189,.234,.013,side,13)
        fx.contact(at,193,.103,side,.67)
        # The tray slides a little before its edge hits the counter.
        t = fx.clock(bounce*3.67)
        slide = .31*fx.air(t, 610, 2100) + .79*fx.air(t, 170, 530)
        fx.put(at-t[-1],slide*np.sin(np.pi*t/t[-1])**2,.023,side-.115)
        for offset, volume, factor in [(.005,.047,1), (bounce,.033,1.46), (bounce*1.61,.019,1.48)]:
            t = fx.clock(.53)
            h = f*factor
            metal = fx.mode(t,h,.069)+.55*fx.mode(t,h*2.39,.031)+.27*fx.mode(t,h*3.66,.028)
            metal += .47*fx.mode(t, h*.608, .039) + .34*fx.mode(t, h*1.019, .042)
            fx.put(at+offset, fx.ease(t/.0008)*metal,volume,side)
            fx.fleck(at+offset,volume,side,3670,.73)
    for dt, gain in [(0,.026),(.039,.034),(.11,.019),(.137,.013)]:
        fx.fleck(26.04+dt,gain,.29,2683,.32)
        fx.contact(26.04+dt,650,gain,.29,.38)
    fx.whoosh(29.95,.41,.26,.048,.22,-.45)


def instruments():
    # f8 + 4*n at 24 fps. Each glass counter meets brass, then rebounds twice.
    for n in range(23):
        at=30+(7+4*n)/24
        pan=.08+.135*(n%5+(1 if n>=20 else 0))
        tone=1560+38*(n%5)+fx.rng.uniform(-40.,40.)
        fx.contact(at,368+10*(n%5),.043,pan,.31)
        t=fx.clock(.14)
        bead=fx.mode(t,tone,.019)+.41*fx.mode(t,tone*2.306,.011)+.14*fx.mode(t,tone*3.87,.006)
        for dt,power in [(0,.033),(.065,.009),(.098,.003)]:
            fx.put(at+dt,bead*fx.ease(t/.00036),power,pan)
        # A pair of switch contacts with a different mechanical sound on the last one.
        click=30+(100+2*n)/24
        fx.fleck(click,.023,pan-.024,1860,.66)
        fx.fleck(click+.012,.018,pan+.024,2240,.6)
        if n==22:
            fx.contact(click+.014,188,.072,pan,.54)
    # Same fifth-degree easing and travel times as the two-pin surveyor's dial.
    fx.whoosh(37.966,.401,.197,.034,.11,.4)
    t=np.linspace(0,1,6001)
    phase=t**3*(t*(6*t-15)+10)
    for m in range(0,61,5):
        at=38+(19+62*np.interp(m/60,phase,t))/24
        fx.fleck(at,.014 if m%10 else .031,.57-.34*m/60,1450+m*12,.38)
        if m==60:
            fx.contact(at,253,.061,.23,.51)


def foley():
    fx.rng = np.random.default_rng(40564)
    fx.track = np.zeros((2,FRAMES))
    receipt()
    atlas()
    arcade()
    for at, note, side in [(32,'F5',-.25), (35,'A5',.25)]:
        fx.whoosh(at-.047,.295,.143,.034,-side,side)
        fx.contact(at,147,.113,side,.92)
        chime(at+.008,note,.092,side)
        fx.fleck(at+.054,.047,side,1806,.39)
    fx.whoosh(40.08,.56,.47,.033,.57,.19)
    fx.rustle(40.74,.49,.015,.27,11)
    chime(42.754,'F6',.046,.13)
    instruments()
    return fx.track


def master(path, track, target, ceiling):
    stereo = s.band(track, 30, 17200)
    # Leave the speech formants open. Dynamics are linked between channels.
    sos = signal.butter(2, [760,3670], btype='bandpass', fs=s.RATE, output='sos')
    stereo -= .235*signal.sosfiltfilt(sos, stereo)
    stereo[:,:960] *= s.ramp(s.clock(.02)/.02)
    stereo[:,-s.RATE:] *= 1-s.ramp(s.clock(1)/.973)
    meter = pyln.Meter(s.RATE)
    stereo *= 10**((target-meter.integrated_loudness(stereo.T))/20)
    peak = abs(stereo).reshape(2,-1,48).max(axis=(0,2))
    limit = np.minimum(1,ceiling/(ndimage.maximum_filter1d(peak,47)+1e-9))
    trim = ndimage.gaussian_filter1d(limit,6)
    stereo *= np.interp(np.arange(FRAMES),np.arange(len(trim))*48+24,trim)
    stereo *= 10**((target-meter.integrated_loudness(stereo.T))/20)
    tp = max(abs(signal.resample_poly(ch,4,1)).max() for ch in stereo)
    assert stereo.shape == (2,FRAMES) and np.isfinite(stereo).all() and tp<.85
    path.parent.mkdir(exist_ok=True,parents=True)
    sf.write(path,stereo.T,s.RATE,subtype='PCM_24')
    print(f'{path} {meter.integrated_loudness(stereo.T):.1f} LUFS, {20*np.log10(tp):.2f} dBTP, '
          f'limiter {-20*np.log10(trim.min()):.2f} dB, L/R {np.corrcoef(stereo)[0,1]:.3f}',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, nargs='?', default=DEST)
    args = parser.parse_args()
    master(args.output/'score.wav', score(), -15.5, .749)
    master(args.output/'foley.wav', foley(), -32., .219)
