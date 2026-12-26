"""Acoustic models, ambience and mastering for Meridian."""
from pathlib import Path
import wave

import numpy as np
from scipy import signal, ndimage

RATE = 48_000
FRAMES = RATE * 84
DEST = Path.home() / ".cache/one-way-feast/art/music/score.wav"
rng = np.random.default_rng(120032)
dry, hall, echo = np.zeros((3, 2, FRAMES), dtype=np.float32)
tau = np.pi * 2


def clock(length):
    return np.arange(round(length * RATE)) / RATE


def hz(note):
    key = note[:-1]
    midi = 12 * (int(note[-1]) + 1) + "C D EF G A B".index(key[0]) + key.count("#")
    return 440 * 2 ** ((midi - 69) / 12)


def ramp(pos):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(pos, 0, 1))


def band(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=RATE, output="sos")
    return signal.sosfilt(sos, x).astype("f")


def air(t, lo, hi):
    y = band(rng.normal(size=t.size), lo, hi)
    return y / y.std()


def mix(at, sig, gain, pan=0, room=0.3, delay=0):
    pos = round(at * RATE)
    left = max(0, -pos)
    right = min(len(sig), FRAMES - pos)
    if left >= right:
        return
    sl = slice(pos + left, pos + right)
    sig = sig[left:right].astype("f") * gain
    for ch, p in enumerate((-pan, pan)):
        v = sig * np.sqrt((1 + p) * 0.5)
        dry[ch, sl] += v
        if room:
            hall[ch, sl] += v * room
        if delay:
            echo[ch, sl] += v * delay


def key(at, note, level=1, hold=1.3, pan=0, kind="felt"):
    """Triplet strings with inharmonic partials. Damped glass and wood variants."""
    f = hz(note)
    glass, wood = kind == "glass", kind == "wood"
    t = clock(hold + (0.3 if wood else 0.76))
    x = tau * f * t
    out = np.zeros_like(t)
    if glass:
        modes = (1, 2.002, 3.983, 5.37, 8.017, 11.24)
        amplitudes = (0.76, 0.24, 0.13, 0.065, 0.018, 0.01)
    elif wood:
        modes = (1, 1.997, 3.93, 5.14, 7.02, 9.7)
        amplitudes = (1, 0.28, 0.23, 0.075, 0.04, 0.018)
    else:
        stiffness = 0.00019 * (1 + f / 650)
        modes = [i * (1 + stiffness * (i**2 - 1))**0.5 for i in range(1, 12)]
        amplitudes = (0.74, 0.5, 0.31, 0.11, 0.16, 0.074, 0.039, 0.055, 0.016, 0.017, 0.01)
    for i, (ratio, amp) in enumerate(zip(modes, amplitudes)):
        if f * ratio > 11700:
            break
        pluck = (0.14 if wood else 1.55 if glass else 1.2) * (320 / f)**0.47
        fall = np.exp(-(1 + i**1.24 * 0.39) * t / pluck)
        shimmer = 1 + 0.33 * np.cos(0.00142 * ratio * x + rng.uniform(-1.2, 1.2))
        timbre = min(1.22, (level + 0.3)**(0.4 * i)) * np.exp(-f * ratio / 6900)
        out += amp * timbre * fall * shimmer * np.sin(x * ratio + rng.uniform(-1, 1))
    strike = air(t, 700 if glass else 140, 6300 if glass else 3400)
    out += (0.28 if wood else 0.12) * strike * np.exp(-t * 86)
    out *= ramp(t / (0.002 if wood else 0.006)) * (1 - ramp((t - hold) / (t[-1] - hold)))**2
    mix(at, out, level * (0.82 if glass else 1), pan, 0.51 if glass else 0.3, 0.34 if glass else 0.14)


def strings(at, note, length, gain, pan, attack=0.45, release=0.62, vivid=1):
    """Stereo divisi. Each player has independent tuning, bow, and vibrato."""
    f = hz(note)
    for side in (-1, 1, 0):
        t = clock(length + release)
        bow = ramp(t / (attack * rng.uniform(0.85, 1.18))) * (1 - ramp((t - length) / release))
        phase = rng.random(4) * tau
        drift = 0.0018 * np.sin(phase[0] + t * 3.8) + 0.0016 * np.sin(phase[1] + t * 1.34)
        vib = 0.004 * np.sin(tau * rng.uniform(4.6, 5.5) * t + phase[2]) * ramp(t / 0.4)
        speed = 1 + drift + vib + side * rng.uniform(0.0012, 0.004)
        angle = phase[3] + np.cumsum(speed) * (tau * f / RATE)
        angle += 0.04 * air(t, 10, 130)
        # Wave table keeps upper partials locked within the vibrating string.
        grid = np.arange(2049) * tau / 2048
        table = np.zeros_like(grid)
        for k in range(1, min(37, round(11000 / f))):
            freq = k * f
            bridge = 0.7 + 0.44 * np.exp(-((freq - 560) / 240)**2) + 0.28 * np.exp(-((freq - 2300) / 640)**2)
            amp = bridge * np.exp(-freq / (2900 * vivid)) / k**1.16
            table += amp * np.sin(grid * k + rng.uniform(-1.8, 1.8))
        tone = np.interp(angle % tau, grid, table) + air(t, 1200, 6000) * 0.017
        swell = 0.86 + 0.12 * np.sin(phase[0] + t * 4) + 0.09 * np.sin(t * 1.87)
        mix(at + rng.uniform(-0.017, 0.017), bow * swell * tone, gain * 0.59,
            pan + side * 0.32, 0.48)


def bass(at, note, length, gain):
    t = clock(length + 0.4)
    x = tau * hz(note) * t
    onset = np.exp(-t * 3.5)
    tone = np.sin(x) + (0.32 + 0.23 * onset) * np.sin(2 * x)
    tone += (0.1 + 0.25 * onset) * np.sin(3 * x + 0.21) + 0.17 * onset * np.sin(5 * x)
    env = ramp(t / 0.037) * (1 - ramp((t - length) / 0.4))
    mix(at, np.tanh(tone * 1.1) * env * (0.85 + 0.28 * onset), gain, 0, 0.05)


def beat(at, level, kind="low", pan=0):
    if kind == "low":
        t = clock(1.2)
        sweep = 48 * t + 1.6 * (1 - np.exp(-t * 36)) + 0.35 * (1 - np.exp(-t * 180))
        y = np.sin(tau * sweep) + 0.13 * np.sin(tau * 2.02 * sweep)
        y = y * np.exp(-t * 7) + 0.21 * air(t, 95, 1700) * np.exp(-t * 62)
        mix(at, y * ramp(t / 0.003), level, pan, 0.13)
    elif kind == "brush":
        t = clock(0.55)
        y = air(t, 580, 6400) * (0.5 + 0.5 * np.sin(108 * t)) + air(t, 160, 460) * 0.85
        y += 1.5 * np.sin(205 * tau * t) * np.exp(-t * 22)
        mix(at, y * np.exp(-t * 16) * ramp(t / 0.004), level, pan, 0.44)
    else:
        t = clock(0.2)
        y = air(t, 5800, 12600) + 0.46 * air(t, 2000, 4100)
        mix(at, y * np.exp(-t * rng.uniform(32, 56)) * ramp(t / 0.004), level, pan, 0.26, 0.18)


def sweep(at, pre, post, gain, bright=True):
    t = clock(pre + post)
    env = ramp(t / pre)**2 * (1 - ramp((t - pre) / post))**3
    for side in (-1, 1):
        low = air(t, 70, 670) * 0.48
        high = air(t, 3100, 13500) * 0.14 if bright else 0
        y = low + air(t, 660, 3400) * 0.26 + high * env
        mix(at - pre, y * env, gain, side * 0.76, 0.74)


def space():
    for ch in range(2):
        taps = np.zeros(FRAMES, dtype="f")
        for repeat in range(1, 5):
            lag = round((0.375 * repeat + 0.009 * ch) * RATE)
            taps[lag:] += echo[(ch + repeat) % 2, :-lag] * 0.49**repeat
        taps = band(taps, 270, 4700)
        dry[ch] += taps
        hall[ch] += taps * 0.85
    middle = hall.mean(axis=0)
    for ch in range(2):
        t = clock(4.5)
        ir = np.zeros_like(t)
        # Frequency dependent decay and irregular early reflections.
        for lo, hi, rt, weight in [(95, 510, 3.4, 0.148), (510, 3700, 3.2, 0.56), (3700, 12000, 1.8, 0.43)]:
            ir += weight * air(t, lo, hi) * np.exp(-6.91 * t / rt)
        ir *= ramp((t - 0.027) / 0.067)
        ir *= 0.88 / np.linalg.norm(ir)
        for lag in [0.023, 0.031, 0.047, 0.064, 0.098, 0.139]:
            ir[int((lag + rng.uniform(-0.005, 0.005)) * RATE)] += rng.uniform(-0.22, 0.24)
        wet = signal.oaconvolve(hall[ch] * 0.51 + middle * 0.49, ir.astype("f"))[:FRAMES]
        dry[ch] += band(wet, 195, 8100)


def master():
    space()
    mixdown = band(dry, 26, 18200)
    # Linked slow compression. Keep the breaks quiet and soften high transients.
    energy = (mixdown ** 2).mean(axis=0).reshape(-1, 480).mean(axis=1)
    rms = ndimage.gaussian_filter1d(energy, 17)**0.5
    ratio = (1 + (rms / 0.48)**2)**-0.21
    mixdown *= np.interp(np.arange(FRAMES), np.arange(ratio.size) * 480 + 240, ratio)
    mixdown *= ramp(clock(FRAMES / RATE) / 0.016)
    mixdown[:, -RATE*4:] *= 1 - ramp(clock(4) / 3.95)
    mixdown *= 0.302
    # Smooth stereo lookahead limiter using a common 1 ms peak envelope.
    peak = np.abs(mixdown).reshape(2, -1, 48).max(axis=(0, 2))
    maximum = ndimage.maximum_filter1d(peak, 41)
    trim = ndimage.gaussian_filter1d(np.minimum(1, 0.824 / (maximum + 1e-8)), 5)
    mixdown *= np.interp(np.arange(FRAMES), np.arange(trim.size) * 48 + 24, trim)
    assert np.isfinite(mixdown).all() and np.max(np.abs(mixdown)) < 0.9
    DEST.parent.mkdir(exist_ok=True, parents=True)
    with wave.open(str(DEST), "wb") as wav:
        wav.setparams((2, 3, RATE, FRAMES, "NONE", "uncompressed"))
        for block in np.split(mixdown.T, 84):
            pcm = np.rint(block * 8388607).astype("<i4", order="C")
            wav.writeframesraw(pcm.view("u1").reshape(-1, 4)[:, :3].tobytes())
    print(f"{DEST}: peak {np.abs(mixdown).max():.3f}, max reduction {-20*np.log10(trim.min()):.1f} dB")
