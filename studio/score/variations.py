"""Three unbroken flights on the theme of Meridian. Run separately for each film."""
import argparse
import math
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy import signal, ndimage
import soundfile as sf

import synth as s

# Voicing: bass, cello, three inner parts and a high extension. Sharps only.
CHORDS = {
    'd':'D2 A2 D3 F3 A3 E4', 'dm':'D2 D3 F3 A3 C4 F4',
    'D':'D2 A2 F#3 A3 D4 E4', 'D9':'D2 D3 F#3 A3 E4 F#4',
    'D/F':'F#1 D3 A3 D4 E4 A4', 'D/A':'A1 D3 F#3 A3 D4 E4',
    's':'D2 A2 D3 G3 A3 E4', '7':'D2 A2 D3 F#3 C4 A4',
    'b':'B1 F#2 D3 F#3 A3 C#4','b/A':'A1 B2 F#3 B3 D4 F#4',
    'g':'G1 D3 A3 A#3 D4 F4', 'G':'G1 D3 G3 B3 D4 F#4',
    'G9':'G1 G2 D3 A3 B3 D4','G/B':'B1 G2 D3 G3 B3 D4',
    'F':'F2 C3 F3 A3 C4 F4','F/A':'A1 F3 A3 C4 F4 G4',
    'f':'F#1 C#3 F#3 A3 C#4 E4','B':'A#1 F2 D3 F3 A3 D4',
    'A':'A1 E3 A3 C#4 E4 A4', 'a':'A1 E3 G3 A3 C4 E4',
    'A7':'A1 E3 G3 A3 C#4 E4', 'As':'A1 E3 A3 D4 E4 G4',
    'A/C':'C#2 A2 E3 A3 C#4 E4', 'E':'E2 B2 E3 G#3 B3 E4',
    'e':'E2 B2 E3 G3 B3 D4','C':'C2 G2 E3 G3 C4 D4',
    'C/E':'E2 G2 C3 G3 C4 D4','gm':'G1 D3 G3 A#3 D4 G4',
    'B7':'B1 F#2 B2 D#3 A3 F#4','g/B':'A#1 G2 D3 G3 A#3 D4',
}
U = s.rng.uniform
pi = np.pi


def up(n, octaves=1):
    return n[:-1] + str(int(n[-1]) + octaves)


def voice(at, note, duration, gain, pan, kind, previous=None):
    """Monophonic phrasing. A breath jet, bell or string excites different formants."""
    f = s.hz(note)
    wind = kind == 'wind'
    cello = kind == 'cello'
    horn = kind == 'horn'
    attack = min(duration*.55, .064 if wind else .085 if cello else .135)
    tail = .105 if wind else .195
    t = s.clock(duration+tail)
    swell = .84 + .17*np.sin(pi*t/duration) + .04*np.sin(U(7,12)*t)
    env = s.ramp(t/attack)*(1-s.ramp((t-duration)/tail))*swell
    vib = s.ramp(t/.39)*np.sin(s.tau*U(4.75,5.47)*t + U(-.5,.5)*np.sin(6*t))
    slope = -.009 if previous is None else np.clip(s.hz(previous)/f-1,-.085,.085)
    drift = .0023*np.sin(t*U(3,8))+slope*np.exp(-t/(attack*.33))
    x = np.cumsum(1+drift+vib*(.0056 if cello else .0035))*(s.tau*f/s.RATE)
    x += s.air(t,13,110)*(.021 if wind else .033)
    y = np.zeros_like(t)
    for i in range(1,min(26,1+int(10700/f))):
        h = f*i
        if wind:
            amp = [1,.28,.16,.088,.048,.035,.024,.013,.008][i-1] if i<=9 else 0
        elif horn:
            amp = (1.5/i**.65)*np.exp(-h/1120)*(.58+.88*np.exp(-((h-520)/300)**2))
        else:
            amp = (.53+1.18*np.exp(-((h-472)/152)**2)+.47*np.exp(-((h-2200)/705)**2))
            amp *= np.exp(-h/4050)/i**.79
        if amp:
            y += amp*(.52+.55*env)**(i*.38)*np.sin(x*i+U(-2.1,2.1))
    if wind:
        breath = .065*s.air(t,1800,6300)+.045*s.air(t,600,3200)
        y += breath*(.61+np.exp(-t*17)*2.65)
        y *= 1+.035*vib
    else:
        y += s.air(t,950,6800)*(.029 if cello else .013)
    s.mix(at-attack*.47,env*y,gain,pan,.62 if wind else .48,.17 if wind else 0)


def harp(at,note,gain,pan,hold=.44):
    """Nylon harp. Changing the point of excitation shifts the comb notches."""
    f = s.hz(note)
    t = s.clock(hold+.24)
    q = U(.178,.247)
    y = np.zeros_like(t)
    for i in range(1,min(17,round(10800/f))):
        angle = s.tau*f*i*(1+.000032*i*i)*t
        amp = np.sin(pi*i*q)/i**1.23*np.exp(-f*i/5900)
        y += amp*np.cos(angle-.029*i)*np.exp(-(2.52+i*.74)*(f/313)**.37*t)
    y += .072*s.air(t,490,4200)*np.exp(-t*47)
    y *= s.ramp(t/.002)*(1-s.ramp((t-hold)/.24))
    s.mix(at,y,gain,pan,.43,.095)


def mallet(at,note,gain,pan,hold=.72):
    t=s.clock(hold+.46)
    f=s.hz(note)
    y=np.zeros_like(t)
    for mult,amp,decay in [(1,1,2.2),(4.03,.28,13),(10.1,.15,33),(2.007,.16,4)]:
        if f*mult<11300:
            y += np.sin(s.tau*f*mult*t)*np.exp(-t*decay)*amp
    y = y*(.95+.06*np.sin(t*29))+.081*s.air(t,1800,6300)*np.exp(-t*85)
    s.mix(at,y*s.ramp(t/.003)*(1-s.ramp((t-hold)/.46)),gain,pan,.58,.26)


def drum(at,gain,pan,mode=0):
    """Drum skins, including a muted rim tap and a small trail of snares."""
    f=[75,141,192,109][mode]*U(.982,1.018)
    decay=[6,12,20,9][mode]
    t=s.clock(6.8/decay)
    x=s.tau*(f*t+1.38*(1-np.exp(-44*t)))
    y=np.zeros_like(t)
    for r,a,d in [(1,.82,1),(1.61,.42,1.4),(2.14,.41,2.4),(2.61,.23,3.5),(3.54,.16,3.9)]:
        y+=a*np.cos(x*r+U(-1,1))*np.exp(-t*decay*d)
    y+=s.air(t,360,4750)*np.exp(-t*92)*.4
    if mode==2:
        y+=s.air(t,980,8200)*np.exp(-t*16)*.8
    s.mix(at,y*s.ramp(t/.0016),gain,pan,.39)


def strings(bar, chord, weight, body=1, duration=2, attack=.48):
    parts=CHORDS[chord].split()
    at=bar*2.
    s.bass(at,parts[0],duration-.21,weight*.72)
    for i,n in enumerate(parts[1:]):
        s.strings(at-attack*.34,n,duration-.085,body*weight*[.5,.37,.32,.27,.21][i],
                  [.18,-.39,.32,-.27,.43][i],attack,.59,.65+.53*weight)


def phrase(start, score, power, kind='felt', pan=0, tick=1/6, octave=0):
    """A rest is an underscore. Each suffix counts subdivisions of the bar."""
    i=0
    previous=None
    for item in score.split():
        note,count=item.split(':')
        n=int(count)
        at=start*2+tick*i+U(-.009,.009)
        emph=note.endswith('!')
        if note!='_':
            note=up(note.rstrip('!'),octave)
            g=power*(1.08 if emph else 1 if i%12==0 else .89 if n>=3 else .79)*U(.96,1.03)
            dur=n*tick
            if kind in ('wind','horn','cello'):
                voice(at,note,max(.105,dur-.051),g,pan,kind,previous)
            elif kind=='bow':
                s.strings(at-.056,note,dur-.033,g,pan,min(dur*.47,.186),.296,1.32)
            elif kind=='bell':
                mallet(at,note,g,pan,min(1.3,dur+.46))
            elif kind=='harp':
                harp(at,note,g,pan,dur+.16)
            else:
                s.key(at,note,g,min(1.82,dur+.44),pan+U(-.06,.06),kind)
            previous=note
        else:
            previous=None
        i+=n
    return i


def red():
    """Red Tide. Twelve eighths, skin drums, plucked strings and a wind solo."""
    chords=('d B | d C B g d B As A | F C dm B F/A gm C A | '
            'g d B C a A7 | B C F d gm As | d C B G F C gm A | B C D').replace('|','').split()
    assert len(chords)==41
    powers = ([.46,.55]+[.84,.76,.86,.85,.9,.85,.83,.72]+[.94,.84,.87,.94,.93,.9,.96,.84]
              +[.75,.64,.67,.72,.72,.54]+[.43,.45,.51,.55,.71,.91]
              +[1.13,1,1.08,1.1,1.16,1.06,1.14,.96]+[1.06,.83,.61])
    for b,chord in enumerate(chords):
        at=2*b
        root,*parts=CHORDS[chord].split()
        g=powers[b]
        hush=b in (0,1,9,17,23,24,25,26,27,37,39,40)
        strings(b,chord,g,.74 if b<30 else .88,3.16 if b==40 else 1.96,.32 if not hush else .6)
        s.key(at+.01,up(root),g*.45,1.26,-.13)
        if b<40:
            seq=('0143.212.43.','02.10.32.143','012.432.132.','0.2.3.21.4.2')[b%4]
            for j,p in enumerate(seq):
                if p=='.' or (hush and j not in (0,2,4,6,9)): continue
                n=parts[int(p)]
                t=at+j/6+U(-.011,.011)
                harp(t,n,g*(.76 if j%3==0 else .47),U(-.5,.5))
                if j in (2,5,8,11) and not hush:
                    mallet(t,up(n),.21*g,.37,.23)
        if 2<=b<=22 or 28<=b<=38:
            for j,p,v in [(0,0,.77),(3,1,.41),(5,2,.23),(6,3,.63),(9,2,.27),(11,1,.31)]:
                if hush and j>3 or (j==11 and b%3==1):continue
                drum(at+j/6+U(-.006,.007),v*g*1.26,[-.12,.32,.17,-.36][p],p)
            if not hush:
                for j in range(12):
                    if j%3==1 and b<30:continue
                    s.beat(at+j/6+U(.002,.014),g*(.085 if j%3==0 else .044),'tick',U(-.58,.58))
            if b>=10 and b not in (19,21):
                s.beat(at,.85*g)
                if b>=30 and b<37:s.beat(at+1,.65*g)
        if b in (1,9,17,29,37):
            for j in range(5):
                drum(at+1.51+j/10,g*(.14+j*.061),-.4+j*.2,[2,1,2,1,3][j])
        if b in (2,10,18,24,30,34,38,40):s.sweep(at,1.1,2.35,.237*g)
    lead=[
        'D5!:4 E5:2 F5:4 E5:1 D5:1','C5:3 G4:2 A4:1 C5:4 _:2',
        'D5!:4 A4:2 F4:3 A4:2 C5:1','D5:6 G4:3 _:1 A4:1 C5:1',
        'F5!:4 E5:2 D5:3 _:1 A4:2','D5:3 F5:2 G5:1 F5:5 D5:1',
        'E5:4 D5:2 A4:3 G4:3','A4:7 _:3 C5:1 D5:1',
    ]
    refrain=[
        'A5!:5 G5:1 F5:4 C5:2','G5:4 E5:2 C5:3 D5:2 E5:1',
        'F5:4 A4:2 D5:5 _:1','A#4!:6 D5:3 _:1 F5:1 G5:1',
        'A5!:4 G5:2 F5:3 E5:2 C5:1','D5:4 G4:2 A#4:4 A4:2',
        'G4:3 C5:3 E5:4 D5:1 C5:1','C#5!:6 A4:3 _:2 A3:1',
    ]
    bridge=[
        'A#3:4 A3:1 G3:1 D4:5 _:1','F4:5 E4:1 D4:6',
        'A3:3 A#3:3 D4:4 F4:2','G4:5 E4:1 C4:3 G3:3',
        'A3:3 C4:3 E4:3 A4:3','G4:4 E4:2 C#4:4 _:2'
    ]
    lull=[
        'D5:4 A4:2 F4:3 A4:3','E5:6 G4:4 _:2',
        'A4:4 C5:2 F5:4 E5:2','D5:5 A4:1 F4:6',
        'G4:3 A#4:3 D5:4 F5:2','E5:4 D5:2 A4:3 _:1 A4:2'
    ]
    climax=lead[:3]+['D5:4 B4:2 G4:3 B4:2 D5:1']+refrain[:2]+[
        'A#5:4 A5:2 G5:3 F5:2 D5:1','E5:4 C#5:2 A4:2 C#5:2 E5:2',
        'F5!:5 D5:1 A4:4 F4:2','G4:3 C5:3 E5:4 A4:2','D5!:12']
    for section in (lead,refrain,bridge,lull,climax):
        for bar in section: assert sum(int(x.split(':')[1]) for x in bar.split())==12,bar
    phrase(0,'_:1 A4:3 D5:3 E5:2 F5:3 D5:4 A4:3 _:3 A4:2',.82,'harp')
    phrase(0,'_:4 D5:8 F5:6 _:4 A4:2',.32,'wind')
    phrase(2,' '.join(lead),.58,'wind',-.12)
    phrase(2,' '.join(lead),.39,'harp',.31,octave=-1)
    phrase(10,' '.join(refrain),.61,'bow',-.13)
    phrase(10,' '.join(refrain),.61,'felt',.1)
    phrase(18,' '.join(bridge),.43,'cello',-.14)
    phrase(18,' '.join(bridge),.45,'harp',.27)
    phrase(24,' '.join(lull),.76,'felt',-.16)
    phrase(26,' '.join(lull[2:]),.39,'wind',.17)
    phrase(30,' '.join(climax),.68,'bow',-.12)
    phrase(30,' '.join(climax),.61,'felt',.19)
    phrase(30,' '.join(climax[:4]),.36,'horn',.11,octave=-1)
    phrase(34,' '.join(climax[4:]),.34,'wind',-.15)
    for b,n in [(4,'D6'),(8,'E6'),(10,'A5'),(12,'F6'),(14,'A5'),(18,'D5'),(22,'E5'),
                (25,'G5'),(30,'D6'),(32,'F6'),(36,'A#5'),(38,'F6'),(40,'F#5')]:
        mallet(2*b+.035,n,.37,.31,1.5)
    phrase(40,'D3:1 A3:1 D4:2 F#4:2 A4:6',.51,'harp',-.18)
    s.beat(80,.57)
    # Lift the second half of the statement with a distant answering line.
    phrase(5,'_:6 D5:2 A#4:1 A4:3 _:8 F4:1 A4:1 D5:2 _:8 F5:2 A5:2',.38,'bell',.32)
    phrase(12,'_:9 A4:1 C5:1 D5:1 F5:5 D5:3 _:4 _:9 E5:1 F5:1 G5:1 D5:6 A#4:6',.25,'wind',-.23)
    phrase(19,'_:9 F5:1 E5:1 D5:1 A4:6 D5:3 F5:3 E5:6 G4:3 C5:3',.38,'bell',.27)
    phrase(30,'D4:6 F4:3 A4:3 G4:6 E4:6 F4:6 D4:6 B3:9 D4:3 C4:3 F4:3 A4:6 G4:9 C4:3 D4:6 G4:3 A#4:3 A4:6 E4:6',.36,'bow',.15)
    for b,chord in enumerate(chords):
        if b<2 or b>37 or b in (9,17,23,24,25,26,27,37):continue
        root,*parts=CHORDS[chord].split()
        for j in ([0,2,3,6,8,9] if b%3 else [0,3,5,6,9,11]):
            note=up(root) if j%6==0 else parts[0] if j%3==0 else parts[1]
            s.strings(2*b+j/6-.023,note,.089,.43*powers[b]*(1 if j%3==0 else .6),-.34,.061,.13,1.44)
    s.sweep(4,.88,2,.115)
    drum(.027,.57,.1,0)
    for b in (10,30,38):
        drum(2*b-.043,.54,-.37,0)
        s.beat(2*b+.01,.48,'brush',-.24)
    for j in range(8):
        drum(59.28+j*.087,.11+.026*j,.45-j*.107,2)


def gold():
    """Amber. Three to the bar. Piano statements, with high celesta answers."""
    CHORDS.update({
        'c9':'C2 G2 E3 G3 B3 D4', 'G/D':'D2 B2 D3 G3 B3 D4',
        'a9':'A1 E3 G3 A3 B3 C4', 'c':'C2 G2 D#3 G3 C4 D4',
        'G/F':'F#1 D3 G3 B3 D4 G4', 'Eb':'D#2 A#2 G3 A#3 D4 G4',
        'e/D':'D2 B2 G3 B3 D4 E4', 'C/G':'G1 C3 E3 G3 C4 D4',
        'D7/F':'F#1 D3 F#3 A3 C4 D4',
    })
    chords=('c9 s | G G/F e e/D c9 G/B a 7 | G b e B7 c9 G/B A s | '
            'a b c9 D e G/D | Eb F gm F c Eb s 7 | G D/F e C a 7 | G C/G G9').replace('|','').split()
    assert len(chords)==41
    powers=[.33,.47,.51,.43,.45,.4,.44,.43,.54,.49,.62,.61,.63,.57,.67,.64,.71,.68,
            .69,.67,.72,.76,.69,.66,.49,.52,.57,.54,.53,.59,.69,.78,.93,.85,.94,.83,.81,.71,.58,.47,.37]
    for b,chord in enumerate(chords):
        at=2*b
        root,*parts=CHORDS[chord].split()
        g=powers[b]
        strings(b,chord,g,.49 if b<9 else 1.11 if b>=26 else .94,3.46 if b==40 else 2,.6)
        s.key(at+.012,up(root),.48+.23*g,1.37,-.17)
        if b<40:
            # Small agogic delay on three. The two hands never land quite together.
            for j in range(2):
                t=at+(.624 if j==0 else 1.345)+U(-.012,.012)
                idx=(1,2,3) if (b+j)%3 else (0,2,4)
                for i,p in enumerate(idx):
                    s.key(t+.016*i,parts[p],(.26+.21*g)*(1 if j==0 else .79)*U(.8,1),.44,[-.21,.13,-.1][i])
            for j,p in enumerate((0,2,1,3,2,4)):
                harp(at+j/3+U(-.011,.011),parts[p],.37*g,.38)
        if b in range(10,24) or b in range(30,38):
            s.beat(at+.006,.62*g)
            for j in [2,4]:
                s.beat(at+j/3+U(.001,.02),(.144 if j==2 else .083)*g,'brush',.16)
            for j in range(6):
                s.beat(at+j/3+U(.001,.016),(.081 if j==1 else .046)*g,'tick',U(-.44,.44))
            # Low pizzicato scoops up to the change of bass.
            s.key(at+1.68,parts[0],.52*g,.12,-.35,'wood')
        if b in (2,10,18,24,32,38,40):
            s.sweep(at,1.51,2.7,.195 if b in (18,32) else .113)
    song=[
        'G4!:4 A4:2 B4:4 D5:2','A4:6 F#4:3 _:1 D4:2',
        'E4:3 G4:1 B4!:4 A4:2 G4:2','F#4:4 E4:6 D4:2',
        'E4:4 G4:2 C5:4 B4:2','D5!:6 B4:4 G4:2',
        'A4:4 C5:2 E5:4 D5:2','C5:3 B4:1 A4:4 _:2 D5:2']
    reply=[
        'G5:4 A5:2 B5:4 D6:2','A5:6 D5:4 F#5:2',
        'G5:3 B5:1 A5:4 G5:2 F#5:2','D#5:6 B4:4 D#5:2',
        'E5:4 G5:2 B5!:4 G5:2','D5:6 B4:4 G4:2',
        'A4:4 C#5:2 E5:4 G5:2','F#5!:4 E5:4 D5:2 G4:2']
    wave=[
        'A4:6 E5:4 C5:2','B4:6 F#5:4 D5:2',
        'C5:4 E5:2 G5:4 E5:2','A5!:6 F#5:2 D5:4',
        'G5:4 F#5:2 E5:4 B4:2','D5:4 B4:2 G4:4 D4:2',
        'E4:4 A4:2 C#5:4 B4:2','A4:7 _:3 A4:2']
    shade=[
        'A#4:4 G4:2 D5:5 A#4:1','C5:6 A4:4 F4:2',
        'G4:3 A4:1 A#4:4 D5:2 G5:2','F5:6 C5:4 F4:2',
        'G4:3 D#4:1 G4:4 C5:2 D5:2','D#5:6 D5:2 A#4:4',
        'A4:4 G4:4 E4:4','F#4:6 D4:4 D5:2']
    sunrise=[
        'G5!:4 A5:2 B5:4 D6:2','A5:5 F#5:1 D5:4 F#5:2',
        'G5:4 B4:2 E5:4 F#5:2','G5!:4 D5:2 E5:4 C5:2',
        'A4:3 B4:1 C5:4 E5:4','D5:4 C5:2 A4:4 D4:2',
        'G4:4 A4:2 B4:4 D5:2','E5:6 C5:4 A4:2','G4!:13']
    for section in (song,reply,wave,shade,sunrise[:-1]):
        for bar in section: assert sum(int(x.split(':')[1]) for x in bar.split())==12,bar
    phrase(0,'_:1 D5:3 G5!:3 A5:1 B5:4 A5:4 G5:2 D5:4 D4:2',.73,'bell',.12)
    phrase(0,'_:1 D4:3 G4!:3 A4:1 B4:4 A4:4 G4:2 D4:4 D4:2',.58,'felt',-.16)
    phrase(2,' '.join(song),.94,'felt',.075)
    phrase(2,' '.join(song),.29,'bell',.27,octave=1)
    phrase(5,'_:6 B3:2 D4:2 G4:2 A4:6 E4:6 D4:6 G4:6 E4:6 C4:6 D4:9 _:3',.27,'cello',-.28)
    phrase(10,' '.join(reply),.78,'felt',.115)
    phrase(10,' '.join(reply),.39,'bell',-.23)
    phrase(10,' '.join(reply),.44,'bow',-.18,octave=-1)
    phrase(18,' '.join(wave[:6]),.67,'bow',-.11)
    phrase(18,' '.join(wave[:6]),.72,'felt',.16)
    phrase(18,' '.join(wave[:6]),.42,'harp',-.36,octave=-1)
    phrase(24,' '.join(shade),.8,'felt',.13)
    phrase(24,' '.join(shade),.37,'cello',-.22,octave=-1)
    phrase(28,' '.join(shade[4:]),.27,'glass',.29,octave=1)
    phrase(32,' '.join(sunrise),.87,'felt',.045)
    phrase(32,' '.join(sunrise),.62,'bow',-.14)
    phrase(32,' '.join(sunrise[:6]),.37,'bell',.16)
    phrase(38,' '.join(sunrise[6:]),.35,'bell',.29,octave=1)
    for b in [1,5,9,13,17,21,23,31,37,39]:
        notes=CHORDS[chords[b]].split()
        for i,n in enumerate(notes[1:]):
            harp(2*b+1.165+i/6,up(n),.34+.039*i,-.47+.2*i,.57)
    for b in [2,4,8,10,16,20,24,26,30,32,34,36,38,40]:
        note=CHORDS[chords[b]].split()[4]
        mallet(b*2+.047,up(note,2),.17,.39,1.88)
    for i,n in enumerate('D3 G3 B3 D4 A4 B4 D5 G5'.split()):
        s.key(80+i**1.15*.108,n,.38,.95+i*.14,-.39+.11*i)
    s.beat(76,.43)


def flare(at,note,gain,pan,shine=1):
    """Two detuned plucks through an opening low pass. Eight dotted echoes drift across the atlas."""
    f=s.hz(note)
    t=s.clock(.96)
    fade=s.ramp(t/.006)*np.exp(-5*t)*(1-s.ramp((t-.65)/.30))
    angle=t*f*s.tau
    x=np.zeros_like(t)
    for partial in range(1,10):
        cut=np.exp(-(partial-1)**.9*t*5.4)
        x+=np.sin(angle*partial+.08*np.sin(angle*3))*cut*shine**(partial*.25)/partial
    x+=np.sin(angle*.997+U(-.28,.28))*.56+.62*np.sin(angle*1.003+.4)
    s.mix(at,x*fade,gain,pan,.5,.48)


def uplight(at,chord,level):
    """A breathing bed of band-limited, drifting saws, keyed to the four onsets in each bar."""
    t=s.clock(2.54)
    envelope=s.ramp(t/.32)*(1-s.ramp((t-1.99)/.52))
    pressure=1-.47*np.exp(-((t+.18)%.5)/.134)
    for i,note in enumerate(CHORDS[chord].split()[1:5]):
        f=s.hz(note)
        r=s.tau*f*t
        amp=(.85+.15*np.sin(t*3.2+U(0,pi))) / (1+i*.103)
        y=np.zeros_like(t)
        for j in range(1,min(20,int(5500/f))):
            harm=np.exp(-f*j/1660)/j**1.1
            y+=harm*(np.sin(j*(r*.9965+.07*np.sin(2*t)+.8))+np.sin(j*r*1.0027+1.2))
        s.mix(at-.18,y*envelope*amp*pressure,level,(-.63,.64,-.29,.32)[i],.46)


def lights():
    """City Lights. A duet in D. 42 two-second bars, a contrasting half-time passage and a shared coda."""
    chords=('b s | D9 A/C b G D/F e G As | b D/A G A e b G A | '
            'C G/B a e G D/F e As | b A G D/F e s | D9 A/C b G D/A A7 | G A D9').replace('|','').split()
    gain=([.39,.53]+[.68,.58,.62,.73,.67,.70,.81,.73]+[.90,.81,.91,.86,.90,.81,.96,.74]
          +[.48,.45,.54,.51,.63,.59,.72,.66]+[.73,.78,.82,.82,.93,.91]
          +[1.12,1.05,1.09,1.05,1,.88]+[.84,.74,.56])
    assert len(gain)==len(chords)==41
    for b,(chord,g) in enumerate(zip(chords,gain)):
        at=2*b
        root,*parts=CHORDS[chord].split()
        high=32<=b<=37
        hushed=b<2 or b in (9,17,18,19,20,21,31,37) or b>=38
        # Bass changes from long bowed notes to syncopated octaves as cities accumulate.
        if b<2 or 18<=b<=25 or b>=38:
            strings(b,chord,g,.79 if b<38 else 1.04,3.5 if b==40 else 2,.44)
            s.key(at+.04,up(root),.47*g,1.42,-.12)
        else:
            for j,level in ((0,.85),(6,.57),(9,.79),(14,.63)):
                if j==14 and (hushed or b%4==1):continue
                s.bass(at+j/8,root if j!=6 else up(root),.32 if not j else .147,g*level)
            uplight(at,chord,g*(.196 if high else .15))
            for j in (0,2,4):
                s.strings(at-.054,parts[j],1.92,(.29 if high else .18)*g,(-.31,.15,.37)[j//2],.33,.47,1.34)
        if b==40:continue
        # Two moving pulse trains: one played by the left hand, the other by the right.
        if 17<b<26:
            for j,q in enumerate('03142.13'):
                if q=='.':continue
                harp(at+j*.25+U(-.012,.012),parts[int(q)],g*.61,U(-.49,-.08))
        else:
            seq=('0..2.1.3..24.12.','..2.1..3.2.04.2.','0..2.1..324..312','..3..1.2..4..3.1')[b%4]
            for j,q in enumerate(seq):
                if q=='.' or (hushed and j%2): continue
                pan=.56*math.sin(.83*b+.951*j)
                offset=at+j*.125+U(-.004,.004)
                rising=1 if j%3==0 and int(q)<=3 else 0
                flare(offset,up(parts[int(q)],rising),(.285 if rising else .192)*g,pan,1.24 if high else .95)
                if (j+b)%3==1:
                    s.key(offset+.006,parts[int(q)],.38*g,.27,-pan*.6,'wood')
        if not hushed and (b>=6 or b in (2,4)):
            for j in range(4):
                if j and b<6: continue
                if 22<=b<26 and j in (1,3):continue
                pos=at+.5*j
                s.beat(pos,(1.23 if j==0 else .98)*g)
                if j in (1,3):
                    s.beat(pos+.012,g*.42,'brush',.14)
                    drum(pos-.008,g*.32,-.15,2)
                s.beat(pos+.252,g*(.131 if high else .089),'tick',(-.38,.25)[j%2])
                if b>25:
                    s.beat(pos+.382,g*.047,'tick',.38)
            if b in (8,12,16,26,30,34,36):
                drum(at+1.741,g*.56,-.37,3)
                drum(at+1.863,g*.44,.23,0)
        # The two colours of the map answer in different registers.
        if b in (0,1,5,9,13,17,19,21,25,29,31,35,37,38,39):
            for j,q in enumerate((1,2,4,2)):
                mallet(at+1.21+j*.174,up(parts[q]),g*.32,-.55+j*.32,.58)
    point=[
        'A4:2 D5!:3 E5:1 F#5:2 _:2 E5:2 D5:4', 'C#5:5 E5:2 A4:3 _:2 E4:2 A4:2',
        'B4:2 D5:4 F#5:2 A5!:3 F#5:2 E5:3', 'D5:6 B4:2 G4:3 D5:3 E5:2',
        'F#5:4 E5:2 D5:2 _:1 A4:3 D5:2 A4:2','B4:3 G4:3 E4:2 G4:4 D5:4',
        'B4:2 D5:2 G5:3 F#5:1 E5:4 D5:2 B4:2','A4:7 _:1 E5:3 D5:2 E5:3']
    opposite=[
        'F#5!:6 D5:2 B4:5 D5:3','E5:2 A4:2 F#5:6 E5:4 D5:2',
        'B4:4 D5:3 G5:2 A5:3 F#5:2 E5:2','E5:4 C#5:2 A4:3 _:3 E5:4',
        'G5:5 E5:3 D5:4 B4:4','F#5:4 D5:2 A4:2 B4:4 F#4:4',
        'G4:3 B4:3 D5:2 E5:2 F#5:3 G5:3','E5:6 C#5:2 A4:5 _:3']
    hush=[
        'G4:6 E4:2 D4:4 C4:4','B3:4 D4:3 G4:3 B4:4 A4:2',
        'A4!:5 E4:3 C4:2 D4:2 E4:4','G4:5 F#4:3 E4:4 D4:4',
        'B4:6 A4:2 G4:4 D5:4','A4:5 D4:3 F#4:4 A4:2 D5:2',
        'G4:3 B4:3 E5:4 F#5:2 G5:4','E5:4 D5:2 A4:4 _:2 E4:2 A4:2']
    bridge=[
        'B4:4 D5:3 E5:1 F#5:2 D5:3 B4:3','C#5:4 E5:3 F#5:1 A5:4 E5:4',
        'D5:3 G5:3 F#5:2 E5:4 B4:2 G4:2','A4:6 D5:2 A4:3 D5:3 E5:2',
        'G5:4 F#5:2 E5:2 B4:4 G4:2 B4:2','D5:6 E5:2 A5:4 _:4']
    coda=point[:4]+[
        'F#5:4 E5:2 D5:2 A5!:4 E5:2 D5:2','C#5:3 D5:1 E5:2 G5:2 A5!:6 _:2',
        'B5:6 A5:2 G5:4 E5:2 D5:2','E5:6 C#5:2 A4:4 E4:2 A4:2',
        'D5!:16']
    for section in (point,opposite,hush,bridge,coda):
        for line in section:assert sum(int(n.split(':')[1]) for n in line.split())==16,line
    def tune(start,notes,level,kind,x,octave=0):
        return phrase(start,' '.join(notes),level,kind,x,tick=.125,octave=octave)
    opening=['_:1 A4:3 D5!:5 E5:3 F#5:4','E5:7 D5:1 A4:5 _:3']
    tune(0,opening,.69,'glass',.21)
    tune(0,opening,.52,'felt',-.17,-1)
    tune(2,point,.84,'felt',-.04)
    tune(2,point,.46,'bell',.22)
    tune(6,point[4:],.34,'horn',-.23,-1)
    tune(10,opposite,.63,'bow',-.11)
    tune(10,opposite,.43,'wind',.25,-1)
    tune(10,opposite,.47,'glass',.17)
    tune(18,hush,.63,'cello',-.09)
    tune(18,hush,.45,'felt',.32,1)
    tune(22,hush[4:],.29,'bell',.26,1)
    tune(26,bridge,.78,'felt',.05)
    tune(26,bridge,.43,'bow',-.17)
    tune(28,bridge[2:],.43,'horn',.24,-1)
    tune(32,coda,.8,'bow',.04)
    tune(32,coda,.64,'glass',.13)
    tune(32,coda,.53,'felt',-.23,-1)
    tune(35,coda[3:],.4,'horn',-.16,-1)
    for b in (2,6,10,18,22,26,32,38,40):
        s.sweep(2*b,1.25 if b!=32 else 2.21,1.86,.225 if b in (10,32,38) else .14,b in (2,10,32,40))
        s.beat(2*b,.68)
    for j in range(10):
        drum(62.02+j*.143,.12+j*.032,.39-j*.086,2 if j<8 else 3)
    for i,n in enumerate('D3 A3 F#4 A4 D5 E5 F#5 A5 D6'.split()):
        s.key(80+i**1.12*.116,n,.38,1.3,-.41+.1*i,'glass' if i>=6 else 'felt')


def master(path):
    s.space()
    stereo=s.band(s.dry,26,18650)
    rms=np.sqrt(ndimage.gaussian_filter1d(np.mean(stereo**2,axis=0).reshape(-1,480).mean(axis=1),19))
    ratio=(1+(rms/.53)**2)**-.2
    stereo*=np.interp(np.arange(s.FRAMES),np.arange(len(ratio))*480+240,ratio)
    stereo*=s.ramp(s.clock(84)/.035)
    stereo[:,-s.RATE*4:]*=1-s.ramp(s.clock(4)/3.96)
    meter=pyln.Meter(s.RATE)
    stereo=stereo.T
    stereo*=10**((-15.5-meter.integrated_loudness(stereo))/20)
    ceiling=.752
    env=np.abs(stereo).max(axis=1).reshape(-1,48).max(axis=1)
    limits=ndimage.maximum_filter1d(env,45)
    gain=ndimage.gaussian_filter1d(np.minimum(1,ceiling/(limits+1e-9)),6)
    stereo*=np.interp(np.arange(s.FRAMES),np.arange(len(gain))*48+24,gain)[:,None]
    stereo*=10**((-15.5-meter.integrated_loudness(stereo))/20)
    tp=max(np.max(np.abs(signal.resample_poly(v,4,1))) for v in stereo.T)
    mono=stereo.mean(axis=1)
    print(path,round(meter.integrated_loudness(stereo),2),'LUFS',round(20*np.log10(tp),2),'dBTP',
          'limiter',round(-20*np.log10(gain.min()),2),'dB',
          'mono',round(meter.integrated_loudness(mono),2),'LUFS',
          'L/R',round(np.corrcoef(stereo.T)[0,1],3),flush=True)
    assert stereo.shape==(4032000,2) and np.isfinite(stereo).all() and tp<.83
    path.parent.mkdir(exist_ok=True, parents=True)
    sf.write(path,stereo,s.RATE,subtype='PCM_24')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('brand',choices=['kfc','mcd','both'])
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    {'kfc':red,'mcd':gold,'both':lights}[args.brand]()
    master(args.output)
