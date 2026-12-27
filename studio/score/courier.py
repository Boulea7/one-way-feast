"""Postmarked Moon • original 90-bar film score. 120 BPM, stereo, 48 kHz."""
import argparse
from pathlib import Path

import numpy as np

import synth as s
import ice_score

RATE=s.RATE
LENGTH=180
N=RATE*LENGTH
TAU=s.tau
ART=Path.home()/".cache/one-way-feast/art"
# Lowest note is the bass part. The three inner voices are independently placed.
VOICINGS={
    "E":"E2 B3 D4 G4", "C":"C2 B3 E4 G4", "D":"D2 A3 D4 F#4", "F":"F#2 A3 D4 F#4",
    "G":"G2 B3 D4 A4", "A":"A2 B3 C4 E4", "B":"B1 A3 D#4 F#4", "Bm":"B1 A3 D4 F#4",
    "Am":"A1 C4 E4 G4", "C2":"C2 D4 E4 A4", "D2":"D2 C4 E4 A4", "G3":"B1 G3 D4 G4",
    "Eb":"D#2 G3 D4 G4", "A7":"A1 G3 C#4 E4", "E9":"E2 G3 D4 F#4", "B4":"B1 A3 E4 F#4",
    "Cs":"C2 E3 B3 F#4", "Ds":"D2 G3 C4 E4", "G2":"G1 G3 B3 D4",
}
# 00, 10, 22, 34, 44, 56, 70, 84, 100, 116, 142, 150 and 158 seconds.
MOVEMENTS=[
    ("ledger","E C B4 B E",.39),
    ("market","G G3 C2 D E D2",.67),
    ("salt","G C2 E D2 Am B4",.79),
    ("dead ends","E Bm C A7 B",.49),
    ("wings","E9 C G D A7 B4",.85),
    ("red","E C2 G F Am C B",1.02),
    ("gold","G G3 C D E C2 D2",.96),
    ("red and gold","G C2 E D G3 C A7 B4",1.11),
    ("street","E9 Bm C G3 A E9 C2 D2",.67),
    ("orrery","G2 D2 E9 C G3 Am E9 F G C A7 Ds D",1.05),
    ("snow","E9 C E9 A7",.6),
    ("calipers","C2 G3 A7 D",.76),
    ("table","G G3 C D E C Am D2 G2 C2 G2",.87),
]
assert sum(len(v.split()) for _,v,_ in MOVEMENTS)==90


def reset(seed):
    s.rng=np.random.default_rng(seed)
    s.FRAMES=N
    s.dry,s.hall,s.echo=np.zeros((3,2,N),dtype="f")


def u(lo,hi):
    return s.rng.uniform(lo,hi)


def octave(note,step):
    return note[:-1]+str(int(note[-1])+step)


def pick(at,note,length,gain,pan,bridge=.37):
    """Pizzicato with a finger position, string stiffness, a damped bridge and body."""
    f=s.hz(note)
    t=s.clock(length+.63)
    phase=TAU*f*(t+(.0032/f)*(1-np.exp(-t*36)))
    wav=np.zeros_like(t)
    for k in range(1,min(20,int(10500/f))+1):
        amp=np.sin(np.pi*k*bridge)*np.exp(-f*k/5200)/(k**1.14)
        amp*=1+.28*np.exp(-((k*f-567)/157)**2)
        down=(1.4+.23*k**1.33)*(f/270)**.43
        wav+=np.sin(phase*k*np.sqrt(1+.000074*k*k)+u(-.067,.067))*amp*np.exp(-down*t)
    wav+=.127*s.air(t,380,2510)*np.exp(-t*97)
    env=s.ramp(t/.004)*(1-s.ramp((t-length)/.24))
    s.mix(at,np.tanh(1.23*wav)*env,gain,pan,.39,.091)


def flugel(at,note,hold,gain,pan,breath=.28):
    """A quiet tapered brass lead with a slight rise to pitch and changing bore brightness."""
    f=s.hz(note)
    t=s.clock(hold+.48)
    env=s.ramp(t/min(.11,.36*hold))*(1-s.ramp((t-hold)/.29))
    vib=.00275*np.sin(t*TAU*u(4.55,5.27)+u(0,6))*s.ramp((t-.115)/.26)
    phase=TAU*f/RATE*np.cumsum(1+vib-.024*np.exp(-24*t)-.0016*np.sin(4.51*t))
    wav=np.zeros_like(phase)
    for k,amp in enumerate([1,.53,.31,.186,.13,.091,.059,.037,.02],1):
        horn=.8+.41*np.exp(-((k*f-865)/365)**2)
        wav+=np.sin(phase*k+k*.14)*amp*horn*env**(k*.11)
    puff=s.air(t,260,2150)*(.008+breath*.073*np.exp(-14*t))
    s.mix(at,(np.tanh(wav*.78)+puff)*env,gain,pan,.53,.059)


def motor(at,gain,index,mode,steps):
    # The tape has short and long punches. Avoid a steady drum loop.
    for i in steps:
        when=at+i*.125
        if i in (0,10) and mode not in ("market","street"):
            s.beat(when,gain*(.363 if i==0 else .264))
        elif i in (4,12):
            s.beat(when+u(.004,.014),gain*(.104 if i==12 else .081),"brush",.25)
        else:
            s.beat(when+u(-.006,.009),gain*u(.031,.056),"hat",(-1)**index*u(.16,.52))


def section(name,bar,local,count,label,power):
    at=bar*2
    bass,lo,mid,hi=VOICINGS[label].split()
    voices=[lo,mid,hi]
    last=local==count-1
    openair=name in ("red","red and gold","gold","wings","orrery","table","salt")
    if name=="ledger" and local<3:
        pick(at+.013,octave(lo,-1),.61,.16,-.18)
        if local<2:
            s.key(at+.97,mid,.18,.83,(-1)**local*.39,"wood")
            s.key(at+1.261,hi,.119,1.08,.23,"glass")
        return
    if name=="dead ends" and last:
        pick(at,octave(lo,-1),.45,.188,-.03)
        pick(at+.496,mid,.35,.146,.27)
        return
    if name=="orrery" and local>=11:
        power*=.46 if last else .78
        openair=not last
    if name=="table" and local>=8:
        power*=(.83,.65,.75)[local-8]
        openair=False
    if name=="calipers" and last:
        power*=.7
    if name=="wings" and local<2 or name=="table" and local==0:
        power*=.68
    level=power*u(.94,1.04)
    pulse=not last and name in ("ledger","market","salt","wings","street","snow","dead ends")
    sustain=1.71 if openair else .81
    if name=="table" and last:
        sustain=2.8
    s.bass(at+.013,bass,sustain,.332*level)
    if pulse:
        pick(at+1.237,octave(bass,1),.49,.23*level,.09)
    if name=="market" or name=="street":
        pick(at+.761,lo,.29,.25*level,-.42)
        pick(at+1.504,hi,.26,.224*level,.357)
    if name=="table" and last:
        for j,note in enumerate([octave(bass,1),lo,mid,hi,"G4","A4","D5"]):
            s.key(at+.052*j,note,(.34-.024*j)*power,2.4,-.47+.145*j)
        return
    if openair or name in ("calipers","table"):
        for j,note in enumerate(voices):
            level2=[.113,.094,.110][j]*level
            if name=="orrery":
                level2*=1.17
            if name=="wings" and local<2:
                level2*=.5
            s.strings(at+u(-.075,.022),note,u(1.68,1.98),level2,
                      (-.57,.09,.58)[j],attack=u(.23,.47),release=.51,vivid=u(.64,.94))
    if name not in ("dead ends","ledger","calipers") and not (name=="table" and local>=7):
        pattern=[(0,3,4,7,10,12,14),(0,2,4,6,10,11,12,15),(0,4,6,9,10,12,14),
                 (0,3,4,10,12,14,15)][local%4]
        if name in ("market","snow","street"):
            pattern=(0,3,6,10,12,15)
        if name=="orrery" and local in (0,1,9,10,11,12):
            pattern=(0,6,12)
        if last:
            pattern=(0,4,6,10)
        motor(at,level,local,name,pattern)
    if name=="orrery" and local>=11:
        s.key(at,mid,.275*level,2.35,.25,"glass")
        return
    for j,offset in enumerate([0,.75,1.,1.625] if bar%2 else [0,.375,.75,1.25,1.5]):
        if last and offset>1.21 or offset>1.0 and name=="table" and local>=7:
            continue
        voice=voices[(j+bar//2)%3]
        when=at+offset+u(-.008,.006)
        width=(-1)**(j+bar)*u(.28,.61)
        if name in ("street","market","ledger","dead ends","wings","snow"):
            if j%2==1 or bar%4==2:
                pick(when,voice,.323,level*u(.122,.195),width,bridge=u(.24,.41))
            else:
                s.key(when,voice,level*u(.119,.193),.277,width,"wood")
        else:
            if j==1 and local%2==0:
                pick(when,octave(voice,1),.35,level*.11,width)
            else:
                s.key(when,voice,level*(.222 if j==0 else u(.119,.172)),.87,width)
    if openair and not last:
        # Quiet off-beat eighths in high divisi give the long flight forward motion.
        for j in ((2,6,10,14) if (bar+local)%3 else (3,6,11,14)):
            note=voices[(local+j//4)%3]
            if j in (2,11) and local%2:
                note=octave(note,1)
            pick(at+j*.125+u(-.008,.004),note,.16,level*u(.105,.142),.48,bridge=.23)


def melody(at,notes,voice,gain,pan):
    # One unit is a sixteenth note. A dot is a rest.
    tick=0
    for atom in notes.split():
        pitch,duration=atom.split("/")
        n=int(duration)
        duration=n*.125
        p=pan+u(-.05,.05)
        level=gain*u(.9,1.08)
        when=at+tick*.125+u(-.007,.007)
        if pitch!=".":
            if voice=="brass":
                flugel(when,pitch,max(.115,duration-.09),level,p)
            elif voice=="lyre":
                ice_score.lyre(when,pitch,duration*.92,level,p)
            elif voice=="string":
                ice_score.fiddle(when,pitch,max(.16,duration-.088),level,p,slide=.007)
            elif voice=="pluck":
                pick(when,pitch,duration,level,p)
            else:
                s.key(when,pitch,level,duration,p,voice)
        tick+=n
    return tick


def voices():
    # The square stamp is a short, low, syncopated answer. The round stamp
    # gets a bell at the high end. They trade registers at the joint departure.
    red="B3/2 E4/4 D4/1 ./1 G4/5 F#4/3 E4/5 ./1 B3/2 D4/3 E4/5"
    yellow="D5/3 B4/1 ./2 A4/3 G4/7 D4/3 G4/2 B4/3 E5/5 D5/3"
    melody(.12,"B4/2 ./5 E5/2 ./6 D5/2 G4/4","glass",.16,-.19)
    melody(3.96,"A4/2 D#5/2 F#5/4","glass",.188,.19)
    melody(8,"B3/3 E4/3 ./2 D4/2 G4/3 A4/3","pluck",.176,-.27)
    melody(10.05,yellow,"lyre",.224,.22)
    melody(14,"./4 E5/4 G5/2 B4/4 A4/2 F#4/5 ./1 D5/2 E5/2 A4/6","felt",.164,-.27)
    melody(18,"B3/3 E4/3 D4/3 G4/5 ./2 E4/3 C4/3 A3/3 D4/7","brass",.139,.04)
    melody(22,"G4/8 B3/4 D4/4 E4/6 B4/2 G4/4 A4/4","brass",.17,-.14)
    melody(26,"B4/3 G4/4 ./1 E4/2 B3/3 D4/3 A4/6 F#4/4 D4/3 E4/3","lyre",.203,.34)
    melody(30,"C5/5 B4/3 A4/2 ./1 E4/5 F#4/7 D#4/3 ./6","brass",.153,-.12)
    melody(34,"B3/2 G4/3 ./3 E4/2 ./6 B3/2 G4/3 ./3 D4/2 ./6 C4/2 G4/3 ./3 E4/2","wood",.177,.26)
    melody(40,"A3/3 C#4/3 E4/7 ./3 D#4/6","pluck",.265,-.14)
    melody(44,red,"lyre",.196,-.31)
    melody(48,"D4/4 B4/4 G4/3 A4/5 D5/5 A4/3 F#4/3 D4/5","brass",.163,.12)
    melody(51.94,"C#4/3 E4/3 B4/6 A4/4 D#5/4 F#5/4 B5/6","string",.142,-.18)
    melody(56,red,"brass",.291,-.09)
    melody(59.97,"D5/5 B4/3 G4/5 D4/3 F#4/2 A4/2 B4/3 F#4/4 ./2 D5/3","string",.164,.15)
    melody(64,"E4/5 C4/2 A3/5 G3/4 B3/3 E4/4 G4/3 E4/6 B3/6 F#4/3 D#4/2 B3/5","brass",.201,-.1)
    melody(69.97,yellow,"felt",.29,.16)
    melody(70,"G3/7 D4/3 B3/6 D4/5 G3/9","brass",.142,-.34)
    melody(74,"B4/4 ./2 G4/2 E4/5 D4/3 F#4/5 A4/2 E5/5 F#5/4","lyre",.22,.17)
    melody(78,"E5/7 G4/4 B4/5 A4/3 E4/4 G4/5 C5/4 A4/6 D5/5","string",.179,-.21)
    melody(84,yellow,"lyre",.223,.32)
    melody(84,"G3/2 B3/4 A3/1 ./1 D4/5 B3/3 C4/5 ./1 B3/2 E4/3 G4/5","brass",.223,-.21)
    melody(88,red,"brass",.247,-.22)
    melody(88,"G4/6 B4/3 D5/2 E5/5 F#5/5 D5/4 A4/4 F#4/3","glass",.134,.34)
    melody(92,"D5/4 G4/4 B4/5 D5/3 E5/4 B4/3 G4/5 E4/4","string",.175,.12)
    melody(96,"A3/3 E4/3 G4/5 F#4/5 B4/9 ./3 F#4/2 D#4/2","brass",.201,-.18)
    # At 100 the paper atlas becomes an audio close-up of the shopping centre.
    melody(100,"B3/3 G4/3 ./2 E4/2 ./6 D4/3 A3/1 F#4/4 ./4 B4/4","pluck",.182,-.16)
    melody(104,"C5/3 E5/1 B4/6 G4/3 D4/3 G3/2 B3/3 D4/3 B4/8","wood",.184,.12)
    melody(108,"E4/2 C4/3 ./3 A3/4 B3/4 G3/3 B3/1 E4/4 G4/6","felt",.171,.026)
    melody(112,"B4/6 E5/2 G5/6 A4/2 D5/6 ./3 C5/3 A4/4","glass",.155,-.17)
    # The planetarium is a longer crescendo with an independent high counterline.
    melody(116,"G3/11 D4/5 C4/7 E4/4 A3/5 B3/3 E4/3 G4/6 D4/4 C4/5 G3/3 E4/8","brass",.232,-.19)
    melody(118.97,"A5/3 ./5 G5/6 D5/4 B4/6 E5/3 G5/7 E5/5","glass",.133,.34)
    melody(124,"G4/7 D4/4 B3/5 C4/7 A3/3 E4/3 G4/3 E4/6 G4/3 B4/7 A4/7 F#4/6","string",.191,.2)
    melody(132,"G3/6 B3/4 D4/6 E4/5 G4/4 C5/7 B4/5 A4/4 E4/3 G4/3 C#4/1 D4/13","brass",.27,-.11)
    melody(135.50,"G5/4 E5/5 A5/5 E5/3 G5/3 E5/7","lyre",.183,.34)
    s.key(139.79,"D6",.136,2.12,.14,"glass")
    # Eight visits articulated separately, in time with the lamp cabinet.
    melody(142,"E4/2 G4/2 ./1 B4/2 D5/2 ./3 B4/4 G4/3 E5/3 D5/8","wood",.251,.17)
    melody(146,"F#4/5 G4/2 B4/5 D5/4 A4/4 E4/4 C#4/4 E4/4","lyre",.185,-.07)
    melody(150,"C4/4 E4/5 A4/6 ./1 G4/5 B3/4 D4/6","brass",.163,.15)
    melody(154,"E5/6 A4/3 ./2 G4/3 C#5/2 D5/7 ./9","glass",.161,-.25)
    # Three meals on the opening motif. The last note is held through the title.
    melody(158,"D5/3 B4/1 ./2 A4/3 G4/7 D4/3 G4/2 B4/3 E5/5 D5/3","felt",.295,.17)
    melody(162,"E4/3 G4/3 B4/4 C5/6 A4/4 D4/4 F#4/5 A4/3","string",.163,-.2)
    melody(166,red,"brass",.182,-.07)
    melody(170,"A4/5 C5/3 B4/4 G4/4 A4/6 E4/3 C4/3 D4/4","lyre",.202,.27)
    melody(174,"G3/6 B3/4 A3/3 G3/3 C4/7 G3/2 E4/4 B3/3 G3/14","brass",.189,.02)
    melody(174,"D5/6 G4/3 B4/7 E5/5 D5/4 G5/3 A4/4 G4/14","felt",.2,-.22)


def score():
    reset(1226948)
    bar=0
    cues=[]
    for name,chart,level in MOVEMENTS:
        seq=chart.split()
        cues.append((bar*2,name))
        for j,chord in enumerate(seq):
            section(name,bar,j,len(seq),chord,level)
            bar+=1
    assert [t for t,_ in cues]==[0,10,22,34,44,56,70,84,100,116,142,150,158]
    voices()
    for at,pre,post,gain in [
        (5,.7,.6,.069),(10,1.52,.74,.123),(22,1.21,1.07,.152),(31,1.1,1.7,.13),
        (34,.53,.64,.077),(44,1.03,.55,.082),(51.4,.92,.61,.112),(56,2.1,1.47,.197),
        (61,1.16,.7,.147),(70,1.17,.78,.17),(79.05,.89,.51,.131),(84,1.84,.9,.205),
        (89.5,1.29,.68,.154),(100,1.13,.73,.137),(116,1.68,1.1,.169),
        (126,1.45,1.15,.114),(132,2.,.95,.175),(142,.31,.41,.096),(150,1.6,.7,.1),
        (158,1.36,.92,.167),(174,1.7,1.4,.131)]:
        s.sweep(at,pre,post,gain,bright=at in (10,44,56,84,116,132,158,174))
    s.space()
    for at,hold,fade,amount in [(4.45,.31,.14,.72),(31.44,.64,.39,.6),(42.28,.93,.21,.84),
                                 (55.71,.18,.165,.77),(99.69,.21,.14,.78),(139.71,1.42,.61,.77),
                                 (157.52,.24,.19,.73),(179.15,.75,.66,.26)]:
        a,b=round((at-fade)*RATE),min(N,round((at+hold+.17)*RATE))
        t=np.arange(a,b)/RATE
        s.dry[:,a:b]*=1-amount*s.ramp((t-at+fade)/fade)*(1-s.ramp((t-at-hold)/.17))
    return s.dry


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("part",choices=("score","foley","both"))
    cli.add_argument("--art",type=Path,default=ART)
    args=cli.parse_args()
    folder=args.art/"feature/audio"
    ice_score.N=N
    if args.part!="foley":
        ice_score.master(folder/"score.wav",score(),-15.92)
    if args.part!="score":
        import courier_fx
        reset(88253)
        ice_score.master(folder/"foley.wav",courier_fx.render(args.art),-30.95)


if __name__=="__main__":
    main()
