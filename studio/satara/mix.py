"""Mix an original 20-second stereo master with quiet, frame-locked Foley."""
import argparse
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, resample_poly, sosfilt
from scipy.ndimage import uniform_filter1d

from measure import plan

SR = 48000
N = SR * 20


def peak(w):
    return float(np.max(abs(resample_poly(w, 4, 1, axis=0))))


def foley():
    rng = np.random.default_rng(31304)
    master = np.zeros((N, 2), dtype=float)

    def clock(length):
        return np.arange(round(length*SR)) / SR

    def band(t, f1, f2):
        sos = butter(2, (f1, f2), fs=SR, btype='bandpass', output='sos')
        return sosfilt(sos, rng.standard_normal(len(t)))

    def put(x, when, db, pan=0.):
        start = round(when*SR)
        v = x * (10**(db/20) / np.max(abs(x)))
        master[start:start+len(v), :] += v[:,None] * np.sqrt([1.-pan, 1.+pan])

    def click(sec, strength, pan, lo):
        t = clock(.086)
        pawl = band(t, lo, lo*2.1)*np.exp(-t*180)
        body = band(t, 460, 910)*np.exp(-t*94)
        put((pawl+.67*body)*np.minimum(1., t*940), sec, strength, pan)

    # Road contact in the first tracking shot. The low irregular pulse
    # decays as the camera lifts, leaving the original plucks in the clear.
    t = clock(4.05)
    tone = 2*np.pi*(39.3*t + .49*np.sin(t*3.1) + .07*np.cos(t*5.5))
    bed = .92*band(t, 87, 320)+.28*band(t, 320, 1800)
    bed += .088*np.sin(2*tone)+.04*np.sin(3*tone + .3)+.019*np.sin(5*tone)
    window = np.minimum(1., t*14) * np.clip((4-t)/.48, 0, 1)**2
    put(bed*window*(.27+.73*np.exp(-t*.77)), .0, -30., -.08)

    # A little card slide and its dry stop at each of the two match cuts.
    for sec, p in ((4, -.36), (7, .36), (10, 0.)):
        t = clock(.31)
        sheet = band(t, 340, 2200)*np.exp(-((t-.135)/.049)**2)
        put(sheet, sec-.145, -32 if p else -34, p)
        if p:
            click(sec+.059, -28., p, 810.)
            click(sec+.082, -35., p, 1400.)

    # One pawl per metre of the same animated tape, with stronger 5 m notches.
    span = plan()['length']
    zero, end = (277-1)/24, (381-1)/24
    t = clock(end-zero)
    hiss = band(t, 1690, 4370)
    put(hiss*np.minimum(1,t*10)*np.minimum(1,(t[-1]-t)*10), zero, -43)
    click(zero, -24., -.48, 650.)
    for j in range(1, int(span)):
        u = j/span
        db = -32.7 if j%5 == 0 else -40.7
        click(zero+(end-zero)*u, db+rng.uniform(-1, .9),
              .96*u-.48, rng.uniform(1450, 1950))
    click(end-.003, -22., .43, 510.)
    click(end+.032, -27., .44, 1950.)
    click(end+.089, -34., .39, 910.)
    return master


def mix(source, dest):
    track, sr = sf.read(source, dtype='float64')
    if sr != SR or track.shape != (N, 2) or not np.all(np.isfinite(track)):
        raise ValueError('Expected exactly 20 seconds of 48 kHz stereo')
    meter = pyln.Meter(SR)
    fx = foley()
    out = track+fx
    # Stereo-linked lookahead, with a short gain dip confined to the peaks.
    for _ in range(2):
        out *= 10**((-16.6-meter.integrated_loudness(out))/20)
        running = maximum_filter1d(abs(out).max(axis=1), size=2401)
        curve = np.minimum(1., 10**(-2.0/20)/np.maximum(1e-8, running))
        out *= uniform_filter1d(curve, size=1921)[:,None]
    top = peak(out)
    level = meter.integrated_loudness(out)
    assert -16.8 <= level <= -16.4 and top < .865
    print(f'Master {level:.2f} LUFS · {20*np.log10(top):.2f} dBTP · '
          f'Foley {meter.integrated_loudness(fx):.2f} LUFS before gain')
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() == source.resolve():
        raise ValueError('Keep the music source separate')
    sf.write(dest, out, SR, subtype='PCM_24')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('score', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    mix(args.score, args.output)
