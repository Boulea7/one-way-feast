"""Original 32 s recording with spot effects synchronised to the physical miniatures."""
import argparse
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt
import soundfile as sf

SR=48_000
N=32*SR


def score(raw):
    """Preserve the original editorial beats and fade only the final room tone."""
    out=raw.copy()
    out[-10240:]*=np.linspace(1,0,10240)[:,None]**2
    return out


def foley():
    mix=np.zeros((N,2))
    rng=np.random.default_rng(67166)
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

    def click(frame,weight=531.,pos=.0,db=-24):
        a=(frame-1)/24
        tap(a,db,pos,weight)
        tap(a+.012,db-6.9,pos,weight*1.94,True)
        tap(a+.062,db-10.7,pos,2791,True)

    def bell(at,db,pos,frequency,decay=.38):
        # Inharmonic resonances of a stamped enamel rim.
        t=times(1.6)
        u=t*np.pi*2*frequency
        q=(np.sin(u)+.57*np.sin(u*2.69+.2)+.16*np.sin(u*4.31+.5))
        q*=np.exp(-t/decay)*np.minimum(1.,360*t)*np.minimum(1.,15*(1.6-t))
        put(at,q,db,pos)
        tap(at,db-5,pos,1800.,True)

    def swoop(at,duration,db,pos,reverse=False):
        t=times(duration)
        a=np.sin(t*np.pi/duration)
        w=a**2*band(t,255,829)+a**4*band(t,1640,4721)*.096
        w*=np.exp((t/duration-.5)*(-1 if reverse else 1))
        put(at,w,db,pos)

    # Thumb the bun down, then two different pieces settle into the bucket.
    paper(.107,.42,-24.,-.275)
    click(13,146,-.235,-18.9)
    click(17,233,-.219,-29.)
    for f,i in ((25,.36),(37,.464)):
        a=(f-1)/24
        paper(a-.179,.348,-23.,i)
        click(f,312,i,-21.5)
        tap(a+.145,-28.5,i,1724,True)
    # The score breathes from 2 to 4 s. Let the unaccompanied pin ring.
    swoop(1.531,.526,-22.1,.0)
    click(50,132,.0,-19.3)
    bell(2.069,-24.1,.01,1007,.35)
    click(59,615,-.035,-32.9)
    swoop(3.65,.357,-27.8,-.195)
    for f,i in ((106,-.26),(116,.183),(157,.043)):
        a=(f-1)/24
        paper(a-.236,.237,-28.8,i)
        click(f,794,i,-18.1)
        click(f+4,1183,i,-31.8)
    swoop(7.952,.789,-28.8,.07)
    for i in range(6):
        tap(9.129+i*.085,-31.+i*.51,i*.097-.223,510+i*27.,True)
    click(234,201,.0,-18.8)
    bell(9.745,-28.5,.032,1007,.36)
    click(244,523,.09,-25.)
    click(248,595,-.11,-26.)
    # Cross the timber slats. Door relay, cables lifting and the projector motor.
    for i in range(8):
        tap(10.546+i*.172,-29.7+(i%2)*1.44,.12-i*.05,276,True)
    bell(12.027,-25.,-.246,1362,.274)
    click(334,337,-.266,-25.)
    swoop(13.879,4.355,-30.1,-.062)
    for f in (366,380,394,409):
        click(f,1203,-.318,-24.)
    for j in range(29):
        t=17.62+j/11.9
        tap(t,-35.3+2.262*np.cos(j*3.07),.147,1032,True)
    click(436,191,-.179,-19.8)
    bell(18.192,-26.,-.278,1362,.298)
    swoop(20.321,1.13,-27.8,.29)
    click(500,317,.39,-20.1)
    click(511,542,.39,-19.6)
    click(553,458,.016,-21.2)
    paper(23.641,.46,-29.1,.04)
    click(582,143,.0,-16.3)
    # All other 48 keys pop according to the same wave as in keys.py.
    for row in range(7):
        for col in range(7):
            if row==col==3:
                continue
            f=578+round(np.hypot(col-3,row-3)*10.49)+col+row
            p=(col-3)*.19+.043
            t=(f-1)/24+rng.uniform(-.024,.024)
            tap(t,rng.uniform(-30,-24.5),p,rng.uniform(480,1019),True)
            tap(t+.087,-34.0,p,361,True)
    click(649,376,.238,-22.3)
    swoop(27.871,.392,-27.,.15)
    for j in range(5):
        tap(28.124+j*.106,-25.9,.207,636+j*107,True)
    click(690,164,.234,-24.)
    swoop(29.206,.611,-27.,.157)
    click(720,262,.145,-21.3)
    bell(29.99,-26.,.193,1007,.418)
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
