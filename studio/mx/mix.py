"""Original commission plus the scale, tissue, street pins and two stamp hits."""
import argparse
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt
import soundfile as sf

SR=48_000
N=24*SR


def score(raw):
    """Repeat one bar of the original take for an on-beat last stamp at 22 s."""
    lead=18*SR
    bar=2*SR
    fade=round(SR*.023)
    out=raw.copy()
    start=lead-round(SR*.007)
    w=np.linspace(0.,1.,fade)[:,None]
    out[start-fade:start]=raw[start-fade:start]*(1-w)+raw[start-bar-fade:start-bar]*w
    out[start:]=raw[start-bar:N-bar]
    out[-6000:]*=np.linspace(1,0,6000)[:,None]**2
    return out


def foley():
    mix=np.zeros((N,2))
    rng=np.random.default_rng(67476)
    def times(duration):
        return np.arange(round(duration*SR))/SR

    def band(t,a,b):
        return sosfilt(butter(2,(a,b),fs=SR,btype='bandpass',output='sos'),rng.normal(size=len(t)))

    def put(at, wave, db, pos):
        begin=round(SR*at)
        wave=wave*(10**(db/20)/np.max(np.abs(wave)))
        mix[begin:begin+len(wave)]+=wave[:,None]*np.sqrt([1-pos,1+pos])

    def tap(at, db, pos, weight, short=False):
        t=times(.118 if short else .261)
        a=np.exp(-t*(102 if short else 51))
        w=band(t,weight,weight*2.47)*a+band(t,1909,7200)*a**3*.16
        put(at,w*np.minimum(1.,1548*t),db,pos)

    def paper(at,duration,db,pos):
        t=times(duration)
        w=band(t,910,5850)+.51*band(t,306,891)
        w*=np.sin(t*(np.pi/duration))**2
        w*=.81+.19*np.sin(53*t+.3*np.sin(140*t))
        put(at,w,db,pos)

    # Four progressively heavier ticks driven by the market-scale pointer.
    for idx,f in enumerate((1,13,25,37)):
        tap((f-1)/24+.009,-27.+idx*.8,-.06,593.-43*idx,True)
        tap((f-1)/24+.058,-35.,.08,2020.,True)
    paper(1.58,.923,-32.,-.22)
    paper(2.817,.34,-34.,.56)
    paper(5.813,.381,-32.,-.4)
    paper(8.246,.508,-30.,.1)
    paper(12.49,1.31,-33.,-.45)
    # The main stops and survey reference land on different materials.
    for f,x in ((214,-.46),(252,.54),(302,-.31),(330,.32)):
        at=(f-3)/24
        tap(at,-19.,x,198.)
        tap(at+.037,-25.,x,793.,True)
        tap(at+.139,-30.,x,1126.,True)
    for j in range(13):
        tap(9.29+j*.081,-35+j*.296,-.4+j*.066,1042.,True)
    paper(15.805,.387,-30.,.39)
    tap(16.017,-24.,-.07,482.,True)
    for f,x in ((484,-.37),(490,.37)):
        paper(max(20.,(f-9)/24),.333,-24.7,x)
    # Slightly asymmetric wood, metal and rubber transients.
    for f,pos in ((505,-.426),(529,.412)):
        at=(f-1)/24
        paper(at-.255,.236,-33.,pos)
        tap(at-.003,-14.9,pos,122.)
        tap(at+.005,-21.9,pos,2800.,True)
        tap(at+.025,-22.,pos,490.,True)
        tap(at+.132,-28.1,pos,1320.,True)
        paper(at+.098,.29,-31.,pos)
    return mix


def mix(src, out):
    track,sr=sf.read(src,dtype='float64')
    assert sr==SR and track.shape==(N,2) and np.isfinite(track).all()
    meter=pyln.Meter(SR)
    effects=foley()
    final=score(track)+effects
    for i in range(2):
        final*=10**((-16.6-meter.integrated_loudness(final))/20)
        local=maximum_filter1d(abs(final).max(axis=1),size=2401)
        adjust=np.minimum(1.,10**(-2./20)/np.maximum(local,1e-8))
        final*=uniform_filter1d(adjust,size=1921)[:,None]
    top=np.max(abs(resample_poly(final,4,1,axis=0)))
    level=meter.integrated_loudness(final)
    assert -16.78<=level<=-16.4 and top<.864 and out.resolve()!=src.resolve()
    print(f'Master {level:.2f} LUFS · {20*np.log10(top):.2f} dBTP · FX {meter.integrated_loudness(effects):.2f} LUFS')
    out.parent.mkdir(parents=True,exist_ok=True)
    sf.write(out,final,SR,subtype='PCM_24')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('original',type=Path)
    parser.add_argument('out',type=Path)
    a=parser.parse_args()
    mix(a.original,a.out)
