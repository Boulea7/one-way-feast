"""Postmarked Moon • performed paper, springs, surf and brass, in frame time."""
import json
from math import pi, sin, tau

import numpy as np

import foley as fx
from ice_fx import gull, metal, weather, wheels

SR=fx.RATE


def sec(clip,frame):
    return clip+(frame-1)/24


def u(a,b):
    return fx.rng.uniform(a,b)


def brake(at,gain,pan):
    fx.contact(at,132,gain,pan,.89)
    fx.contact(at+.025,232,gain*.53,pan,.68)
    fx.fleck(at+.053,gain*.73,pan,2130,.62)
    metal(at+.032,675,gain*.27,-pan,.092)


def ticker(at,end,count,gain,pan,speed=1):
    for j in range(count):
        t=j/count
        f=at+(end-at)*(1-(1-t)**speed)
        place=pan(t) if callable(pan) else pan
        fx.fleck(f,gain*u(.58,1.19),place,u(780,1740),.53)
        if j%4==0:
            fx.contact(f+.003,u(270,370),gain*.57,place,.31)


def servo(at,length,gain,pan,rise=True):
    t=fx.clock(length)
    rate=fx.ease(t/(length*.63))
    if not rise:
        rate=1-rate
    base=(128+rate*97)*(1+.013*np.sin(t*93))
    phase=tau/SR*np.cumsum(base)
    y=.8*np.sin(phase)+.34*np.sin(2*phase+.25)+.18*np.sin(3.02*phase)+.22*fx.air(t,470,1500)
    y*=fx.ease(t/.034)*(1-fx.ease((t-length+.081)/.08))
    fx.put(at,y,gain,pan)


def stamp(at,pan):
    # The striker, paper, rubber and return spring have different decay rates.
    servo(at-.391,.355,.034,pan)
    ticker(at-.311,at-.014,7,.043,pan,.94)
    fx.whoosh(at-.034,.158,.075,.084,pan*.4,pan)
    fx.contact(at,78,.231,pan,1.27)
    fx.contact(at+.015,175,.127,pan,.71)
    fx.rustle(at-.023,.127,.064,pan,17)
    metal(at+.043,1047,.034,-pan,.15)
    for j,level in enumerate((1,.63,.39)):
        fx.fleck(at+.112+.045*j,.058*level,pan,1971,.61)
    servo(at+.141,.274,.019,pan,False)
    fx.contact(at+.413,215,.069,pan,.54)


def register():
    metal(.13,1154,.086,-.14,.313)
    metal(.153,1714,.034,.31,.169)
    fx.rustle(.121,.473,.036,-.17,26)
    stamp(sec(0,25),-.245)
    stamp(sec(0,73),.298)
    fx.rustle(1.48,.425,.019,-.22,18)
    ticker(3.349,3.881,9,.045,-.25)
    brake(sec(0,95),.125,-.2)
    ticker(3.849,4.16,5,.05,.16)
    brake(sec(0,101),.168,.2)
    metal(4.235,1318,.078,.05,.41)
    fx.contact(6.089,201,.089,.21)
    servo(6.104,2.79,.027,-.17)
    ticker(6.012,8.971,49,.052,lambda t:.09-.42*t)
    fx.rustle(6.19,3.442,.052,.1,142)
    fx.whoosh(9.436,1.55,.87,.077,-.37,.51)


def town():
    for j in range(13):
        t=10.019+j*.124+u(-.03,.03)
        side=(-1)**j*min(.68,.49+.017*j)
        fx.rustle(t,.278,.03,side,11)
        fx.contact(t+.212,175+u(-32,27),.071,side,.68)
    metal(sec(10,48),664,.032,-.41,.43)
    metal(sec(10,52),990,.026,-.31,.23)
    servo(12.27,1.45,.018,-.19)
    for j in range(6):
        pan=-.57+.185*j
        a=12.348+j*.211
        for dt in (0,.061):
            fx.contact(a+dt,223,.041,pan,.41)
    metal(12.553,1180,.061,.16,.24)
    metal(12.829,1180,.041,.23,.19)
    fx.whoosh(13.74,.38,.33,.075,.66,-.2)
    fx.rustle(14.,1.179,.031,0,72)
    for f,p in [(122,-.34),(138,.33),(170,-.18),(183,.28)]:
        fx.page(sec(10,f),.081,1 if p>0 else -1)
    fx.rustle(17.563,1.329,.048,-.1,44)
    fx.contact(18.551,172,.12,-.29,.52)
    fx.contact(18.934,214,.092,.29,.59)
    brake(sec(10,227),.168,.07)
    metal(19.492,857,.055,.16,.151)
    ticker(20.04,21.591,23,.037,lambda t:-.47+t*.61)
    fx.rustle(20.13,2.53,.051,-.016,53)


def road():
    wheels(22,6.61,.125,[(0,.44,60),(1.48,.657,88),(2.66,.91,106),(3.82,.78,87),
                            (4.6,.86,98),(5.42,.28,103),(6.612,0,71)],
           [(0,.22),(1.58,-.21),(3,.19),(5.19,-.22),(6.6,-.49)])
    for a in (24.484,24.641):
        fx.contact(a,119,.115,-.176,.72)
    weather(22.02,12.18,.075,True)
    gull(26.266,.739,.023,-.42,767)
    gull(27.031,.281,.018,-.19,714)
    fx.whoosh(27.27,.7,.66,.089,.24,-.6)
    for frame,pan,strength in [(190,-.44,.13),(211,.51,.11),(233,.14,.165)]:
        at=sec(22,frame)
        t=fx.clock(1.61)
        crest=fx.ease(t/.086)*(1-fx.ease((t-.048)/1.535))
        noise=fx.air(t,115,430)*.42+fx.air(t,880,3630)*.227+fx.air(t,3900,9950)*.166
        fx.put(at-.066,noise*crest,strength,pan)
        for _ in range(42):
            fx.fleck(at+u(.014,.73),u(.005,.03),pan+u(-.12,.12),u(1054,5478),.89)
    gull(32.253,.81,.032,.24,836)
    for j in range(4):
        fx.whoosh(32.274+.251*j,.086,.183,.031,-.15-j*.08,-.33-j*.08)
    # A miniature crossing. The return has the same arched four-joint rhythm reversed.
    wheels(34.14,9.83,.066,[(0,.25,45),(.57,.84,69),(1.96,.74,94),(4.2,.38,72),(5.4,.32,47),
                              (7.15,.42,86),(8.29,.49,84),(9.57,.28,32),(9.82,0,27)],
           [(0,-.55),(3.29,0),(7.51,.014),(9.83,.59)])
    times=(.137,.248,.412,.658)
    for base,pan,opposite in [(35.44,-.41,False),(37.83,0,False),(40.28,.02,True),(42.32,.43,False)]:
        for j,dt in enumerate(times):
            at=base+(.797-dt if opposite else dt)
            fx.contact(at,137+j*17,.065 if opposite else .055,pan,.51)
            fx.fleck(at+.058,.037,pan,1510,.58)
    metal(43.652,780,.049,.52,.201)


def fold():
    fx.page(44.413,.089,-1)
    for j,(f,d) in enumerate([(36,.44),(46,.41),(87,.38),(93,.32),(135,.52),(153,.28),(156,.25)]):
        at=sec(44,f)
        side=(-1)**j*.43
        fx.rustle(at-d,d,.047 if j<5 else .039,side,23)
        fx.rustle(at-.05,.111,.039,-side*.62,12)
        fx.contact(at,247,.072,side,.49)
        fx.whoosh(at-.061,d*.8,.125,.041,side,-side*.48)
    fx.whoosh(sec(44,178),.58,.98,.087,-.481,.548)
    fx.whoosh(sec(44,241),.826,.462,.082,.54,-.281)
    metal(sec(44,244),1440,.022,.452,.261)
    fx.whoosh(sec(44,286),.62,.317,.187,-.155,.862)
    fx.rustle(55.722,.338,.047,.38,17)


def passage(art):
    frames=json.loads((art/"passage/journey.json").read_text())["frames"]
    assert len(frames)==1056
    def timed(index):
        return sec(56,index+1)
    # Pitches follow the arrival brand, and the drive follows distance rather
    # than row number. A less dense route doesn't become silent over the sea.
    for i,cue in enumerate(frames):
        at=timed(i)
        shot=cue["shot"]
        if i==0 or frames[i-1]["shot"]!=shot:
            if shot=="depart":
                metal(at+.32,654 if cue["brand"]=="kfc" else 975,.072,.24,.21)
                brake(at+.13,.107,.29)
            elif shot in ("pacific","atlantic"):
                fx.whoosh(at,.61,.931,.086,-.188,.31)
                length=sum(1 for c in frames if c["route"]==cue["route"] and c["shot"]==shot)/24
                weather(at-.28,length+.69,.051)
                fx.rustle(at+.05,.291,.025,.155,19)
                fx.whoosh(at+length-.169,.894,.271,.105,.71,-.41)
            elif shot=="spin":
                fx.whoosh(at,.512,.47,.107,-.49,.68)
        if i and frames[i-1]["seq"]==cue["seq"]:
            continue
        if cue["seq"]==cue["total"]:
            brake(at,.108,.27)
            metal(at+.02,874,.062,.22,.281)
        elif shot in ("spin","arrive") and i%3==0:
            fx.fleck(at,u(.016,.029),sin(tau*cue["phase"])*.52,1256 if cue["brand"]=="kfc" else 1856,.58)


def crossing():
    fx.page(100.156,.11,-1)
    for t,pan in [(101.08,-.32),(103.11,.27),(105.62,.14),(108.24,-.27)]:
        metal(t,1240 if pan<0 else 975,.042,pan,.165)
        fx.contact(t,129,.083,pan,.78)
    ticker(103.596,106.427,24,.021,lambda t:.21-.32*t)
    fx.whoosh(107.393,.592,.427,.079,-.22,.42)
    fx.rustle(109.833,.48,.021,.18,32)
    fx.contact(110.27,268,.091,.28,.69)
    fx.contact(111.28,185,.11,-.19,.85)
    fx.rustle(111.991,.429,.045,-.27,19)
    fx.whoosh(114.33,.574,.52,.071,.182,-.46)
    metal(114.71,1427,.035,.07,.202)


def machine():
    fx.whoosh(116.,.864,1.573,.11,.57,-.34)
    for side in (-.362,.362):
        fx.rustle(116.15,3.96,.029,side,129)
        ticker(116.17,120.04,44,.026,side)
    fx.contact(119.421,134,.085,.12,.92)
    brake(120.043,.091,-.21)
    servo(120.,1.894,.032,-.27)
    ticker(120.08,122.,27,.067,lambda t:.423-t*.66)
    metal(121.992,754,.043,.03,.347)
    fx.whoosh(123.27,1.32,1.227,.065,-.501,.516)
    fx.whoosh(125.97,1.111,1.548,.062,.276,-.019)
    servo(126.212,3.119,.028,.11)
    ticker(126.197,129.99,47,.034,-.08)
    fx.rustle(127.353,4.812,.031,.26,187)
    fx.whoosh(130.256,.676,.571,.069,-.337,.603)
    ticker(130.,132.599,53,.052,.1)
    ticker(132.6,136.452,25,.044,lambda t:.021+.46*t,.62)
    servo(132.91,3.51,.02,.339,False)
    brake(sec(116,493),.169,.42)
    metal(sec(116,493)+.033,491,.061,.382,.44)
    fx.whoosh(138.11,.851,.549,.066,.51,-.33)
    # Silence lets the viewer see that the tape stops before the Moon.
    for j,frame in enumerate((25,61,73,85,97,109,121,157)):
        at=sec(142,frame)
        p=(.331,-.29,.22,-.18,.138,-.102,.312,-.31)[j]
        fx.fleck(at,.046,p,1254+83*j)
        metal(at,661+65*j,.032,p,.115)
    fx.whoosh(150.04,.448,.249,.073,-.4,.26)
    ticker(150.084,152.079,29,.036,-.152)
    brake(152.04,.101,-.26)
    ticker(152.041,154.61,32,.04,.2,.65)
    brake(154.65,.133,.16)
    metal(155.015,1075,.061,.08,.27)


def supper():
    fx.whoosh(158.,.963,1.13,.114,-.5,.61)
    weather(158,7.392,.018)
    fx.rustle(159.338,.367,.026,-.31,21)
    fx.whoosh(160.94,.787,.482,.066,.273,-.24)
    fx.rustle(161.24,.373,.044,.11,14)
    fx.contact(sec(158,84),194,.133,.066,.62)
    metal(sec(158,86),914,.033,.031,.137)
    for j,f in enumerate((104,136,168)):
        t=sec(158,f)
        p=(-.377,.155,.319)[j]
        servo(t-.326,.32,.024,p)
        brake(t,.122,p)
        if j==0:
            metal(t+.031,1450,.06,p,.214)
        else:
            fx.rustle(t-.015,.195,.024,p,12)
    for j in range(13):
        at=sec(158,191+7*j)
        p=.49-.067*j
        fx.rustle(at,.228,.034,p,17)
        fx.contact(at+.211,u(142,197),.071,p,.48)
    metal(sec(158,287),923,.056,.132,.46)
    ticker(170.76,173.61,21,.024,-.12,.69)
    fx.whoosh(173.86,1.26,1.72,.041,-.3,.395)
    metal(176.164,1309,.024,.15,.292)
    fx.fleck(178.04,.016,-.11,1530,.63)


def render(art):
    fx.rng=np.random.default_rng(289642)
    fx.track=np.zeros((2,180*SR),dtype="f")
    register()
    town()
    road()
    fold()
    passage(art)
    crossing()
    machine()
    supper()
    # Very short, wide reflections for the desk and the mechanical chambers.
    direct=fx.track.copy()
    for ch in (0,1):
        for lag,g in ((.016,.081),(.027,-.057),(.041,.049),(.068,.037),(.082,-.026)):
            delay=round((lag+ch*.004)*SR)
            fx.track[ch,delay:]+=g*direct[1-ch,:-delay]
    assert np.isfinite(fx.track).all()
    return fx.track
