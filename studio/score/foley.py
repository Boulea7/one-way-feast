"""Dry Foley for the 84-second cut. Independent from score.py and synth.py."""
from math import tau
from pathlib import Path
import wave

import numpy as np
from scipy import signal

RATE = 48_000
FILE = Path.home() / ".cache/one-way-feast/art/music/foley.wav"
rng = np.random.default_rng(841224)
track = np.zeros((2, RATE * 84))


def clock(length):
    return np.arange(round(length * RATE)) / RATE


def ease(x):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))


def path(t, *pairs):
    return np.interp(t, *zip(*pairs))


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, (lo, hi), "bandpass", fs=RATE, output="sos"), x)


def air(t, lo, hi):
    n = bp(rng.standard_normal(t.size), lo, hi)
    return n / n.std()


def put(at, x, volume, pan=0):
    # Mono emitters follow stereo trajectories with constant power.
    start = round(at * RATE)
    x = x * volume
    for i, p in enumerate((-pan, pan)):
        track[i, start:start + x.size] += x * np.sqrt((1 + p) / 2)


def mode(t, freq, decay, bend=0):
    phase = freq * (t + bend * decay * 0.35 * (1 - np.exp(-t / (decay * 0.35))))
    return np.sin(tau * phase) * np.exp(-t / decay)


def contact(at, freq, vol, pan=0, size=1):
    t = clock(0.31 * size)
    body = mode(t, freq, 0.047 * size, 0.4) + 0.52 * mode(t, freq * 1.73, 0.021 * size, 0.14)
    snap = air(t, 250, 1850) * np.exp(-t / (0.012 * size))
    put(at, (body + 0.45 * snap) * ease(t / 0.0019), vol, pan)


def fleck(at, volume, pan, frequency, crisp=0.5):
    t = clock(0.038)
    s = mode(t, frequency, 0.0059, 0.15) + 0.41 * mode(t, frequency * 2.68, 0.0031)
    s = (1 - crisp) * s + air(t, 1400, 10600) * np.exp(-t / 0.0026) * (0.27 + 0.44 * crisp)
    put(at, ease(t / 0.00035) * s, volume, pan)


def rustle(at, duration, vol, pan=0, count=20):
    t = clock(duration)
    env = np.sin(np.pi * t / duration)**1.7
    # A thin plane buckles repeatedly, short cracks riding on a broadband scrape.
    n = 0.43 * air(t, 680, 3100) + 0.44 * air(t, 4600, 12200)
    put(at, n * env * (0.64 + 0.36 * np.sin(114 * t)), vol, pan)
    for _ in range(count):
        u = rng.random()
        fleck(at + duration * u, vol * rng.uniform(0.45, 2.4) * np.sin(np.pi * u),
              pan + rng.uniform(-0.18, 0.18), rng.uniform(1150, 3600), 0.94)


def whoosh(at, lead, tail, vol, a, b):
    t = clock(lead + tail)
    env = ease(t / lead) * (1 - ease((t - lead) / tail))
    travel = ease(t / (lead + tail))
    body = 0.75 * air(t, 76, 318) + 0.45 * air(t, 245, 850)
    surface = 0.26 * air(t, 1140, 2860) + 0.24 * air(t, 5300, 12400)
    put(at - lead, env * (body + surface * env**2), vol, a + (b - a) * travel)


def page(at, vol, direction=1):
    whoosh(at - 0.077, 0.41, 0.236, vol * 0.47, -0.76 * direction, 0.68 * direction)
    rustle(at - 0.275, 0.245, vol * 0.5, -0.29 * direction, 15)
    for offset, strength, freq in [(-0.122, 0.55, 268), (-0.068, 0.61, 210), (0, 1, 144)]:
        contact(at + offset, freq, vol * strength, direction * (0.52 + offset * 7), 0.61)
    rustle(at - 0.022, 0.142, vol * 0.44, 0.45 * direction, 9)


def prologue():
    for t, level, side in [(0.12, 0.012, 0.5), (0.43, 0.02, 0.26), (0.78, 0.015, -0.3)]:
        rustle(t, 0.13, level, side, 8)
    whoosh(1.66, 1.48, 0.55, 0.028, 0.47, -0.36)
    # Main landings and the secondary contacts in prologue/motion.py.
    for at, freq, level, pan in [(2, 137, 0.155, -0.09), (2.25, 245, 0.063, 0.16),
                                 (2.5, 110, 0.165, -0.13), (3, 114, 0.085, 0.13),
                                 (3.22, 228, 0.078, -0.07), (3.5, 279, 0.048, 0.17),
                                 (4, 98, 0.209, 0)]:
        contact(at, freq, level, pan)
        contact(at + 0.064, freq * 1.09, level * 0.22, pan, 0.54)
        whoosh(at - 0.038, 0.18, 0.085, level * 0.19, -pan * 2, pan)
    for at, vol in [(1.97, 0.033), (2.19, 0.058), (2.48, 0.024), (3.18, 0.03),
                    (3.44, 0.043), (3.96, 0.054)]:
        rustle(at, 0.163, vol, rng.uniform(-0.31, 0.31))
    # Scattered sesame rebounds after the crown lands.
    for i in range(8):
        pos = rng.uniform(-0.58, 0.58)
        start = 4.04 + 0.042 * i
        for j in range(3):
            fleck(start + 0.16 * (1 - 0.55**j), 0.022 * 0.6**j, pos, rng.uniform(1380, 2800), 0.88)
    page(7, 0.082)
    for start, end, count, side in ((7.18, 9.52, 17, -0.31), (10, 13.28, 32, 0.31)):
        for i in range(count):
            u = i / count
            at = start + (end - start) * u**0.76 + rng.uniform(-0.018, 0.018)
            pos = side + rng.uniform(-0.35, 0.35)
            fleck(at, rng.uniform(0.019, 0.054), pos, rng.uniform(730, 1030) * (1 + u))
        contact(end, 218, 0.064, side, 0.55)


def miniature():
    # Starter, driveline and wheel bed. Modulate individual exhaust pulses to
    # avoid a sustained synthesizer tone. RPM falls during the gear change.
    for t, f, v in [(14.01, 327, 0.105), (14.084, 238, 0.11), (14.226, 185, 0.107)]:
        contact(t, f, v, -0.1, 0.56)
    t = clock(9.7)
    rpm = path(t, (0, 18), (0.21, 35), (0.45, 31), (1.5, 75), (1.67, 52),
               (2.8, 82), (3.5, 58), (4.87, 47), (5.6, 35), (6.27, 56),
               (7.55, 72), (8.7, 78), (9.27, 43), (9.53, 23))
    power = path(t, (0, 0), (0.24, 0.9), (0.5, 0.61), (1.31, 1), (2.6, 0.38),
                 (3.5, 0.35), (4.88, 0.2), (5.8, 0.22), (7.3, 0.42), (8.6, 0.31),
                 (9.42, 0.18), (9.63, 0))
    pos = path(t, (0, -0.08), (1, -0.12), (2.08, -0.45), (3.52, 0),
               (5.28, 0.13), (5.68, -0.13), (6.2, 0), (7.5, 0), (9.5, 0.64))
    r = tau * np.cumsum(rpm * (1 + 0.073 * air(t, 3, 31))) / RATE
    pulses = (0.5 + 0.5 * np.sin(r))**6 * (1 + 0.36 * np.cos(r / 2))
    exhaust = bp(pulses * (1 + 0.53 * air(t, 45, 920)), 67, 465)
    roll = air(t, 145, 496) * 0.12 + air(t, 650, 2400) * 0.047 + air(t, 4800, 8500) * 0.023
    put(14, (exhaust + roll * ease((t - 0.44) / 0.65)) * power, 0.187, pos)
    whoosh(16.04, 0.66, 1.11, 0.029, -0.53, 0.24)
    for begin, side in [(17.5, -1), (20.03, 1)]:
        # Two axles strike the same joints in opposite succession.
        for u in [0.036, 0.31, 0.56, 0.815, 1.085, 1.365]:
            scale = 0.64 + (u / 1.4 if side == 1 else 1 - u / 1.4) * 0.47
            for offset, volume in [(0, 0.092), (0.097, 0.065)]:
                at = begin + u + offset + rng.uniform(-0.006, 0.006)
                contact(at, rng.uniform(119, 150), volume * scale, 0.11 * side, 0.51)
                fleck(at + 0.006, 0.03 * scale, 0.13 * side, rng.uniform(700, 975))
        whoosh(begin + 0.68, 0.91, 0.86, 0.017, 0.39 * side, -0.39 * side)
    t = clock(0.87)
    scuff = air(t, 685, 1290) + 0.34 * air(t, 2700, 5400)
    put(19.09, scuff * np.sin(t * np.pi / 0.87)**2, 0.010, 0.32 * np.cos(t * 3.8))
    whoosh(23.22, 0.32, 0.36, 0.02, 0.17, 0.64)
    contact(23.5, 168, 0.134, 0.55)
    fleck(23.563, 0.067, 0.58, 1370)


def glass(at, hz, vol, pan):
    t = clock(0.91)
    ring = mode(t, hz * 2.003, 0.124) + 0.43 * mode(t, hz * 4.001, 0.074)
    ring += 0.38 * mode(t, hz * 5.39, 0.041) + 0.32 * mode(t, hz * 8.016, 0.019)
    put(at, ring * ease(t / 0.0013), vol, pan)
    fleck(at, vol * 1.36, pan, hz * 4.75)


def globe():
    page(24, 0.086, -1)
    for i in range(162):
        u = (i + rng.random()) / 162
        at = 24.26 + u**0.63 * 7.21
        pos = rng.choice((-1, 1)) * (0.82 - 0.67 * u) + rng.uniform(-0.1, 0.1)
        fleck(at, rng.uniform(0.015, 0.043), pos, rng.uniform(1280, 2850) * (1 - 0.57 * u), 0.66)
    for side in (-1, 1):
        whoosh(31.73, 1.73, 0.89, 0.031, 0.9 * side, 0)
        whoosh(32.39, 0.51, 1.67, 0.042, 0, 0.87 * side)
    t = clock(2.2)
    low = mode(t, 36.708, 0.46, 0.64) + 0.34 * mode(t, 73.416, 0.24, 0.53)
    put(32, low * ease(t / 0.049) * (1 - ease((t - 1.2) / 1)), 0.144)
    for i, midi in enumerate([78, 73, 74, 71, 69, 74, 76, 81]):
        glass(44 + i, 440 * 2**((midi - 69) / 12), 0.038 if i in (0, 7) else 0.028,
              (i - 3.5) * 0.155)
    page(54, 0.088, 1)
    page(58, 0.082, -1)
    page(62, 0.084, 1)
    whoosh(62, 0.41, 0.32, 0.028, 0.69, -0.41)
    # The overflight starts on the left and banks right. Swells below it
    # arrive in alternating channels, like the moving crests of small waves.
    whoosh(66.11, 0.5, 0.81, 0.033, -0.42, -0.84)
    t = clock(7.86)
    near = np.exp(-((t - 3.83) / 1.41)**2)
    travel = np.tanh((t - 4.03) / 1.93)
    wind = air(t, 58, 258) + 0.39 * air(t, 255, 611)
    wind += near * (0.16 * air(t, 3800, 10500) + 0.23 * air(t, 930, 2300))
    jet = (145 - 31 * travel) * (1 + 0.034 * air(t, 1, 8))
    phase = tau * np.cumsum(jet) / RATE
    turbofan = 0.46 * np.sin(phase) + 0.19 * np.sin(phase * 1.977)
    put(66, (wind + turbofan) * (0.23 + near) * np.sin(t / 7.86 * np.pi), 0.037, 0.9 * travel)
    whoosh(68.27, 1.38, 1.24, 0.017, -0.1, -0.78)
    whoosh(71.47, 1.24, 1.64, 0.021, 0.08, 0.79)
    whoosh(74.26, 0.78, 1.52, 0.039, 0.79, -0.37)
    # Porcelain settling on a table with a brief, inharmonic ring.
    contact(74.54, 134, 0.124)
    glass(74.548, 587.33, 0.046, -0.15)
    glass(74.62, 440, 0.023, 0.09)
    page(80, 0.061, -1)


def render():
    prologue()
    miniature()
    globe()
    # Gently clear the speech band and remove subsonic energy. No reverberation.
    audio = bp(track, 31, 14900)
    mid = signal.butter(2, [570, 4010], fs=RATE, btype="band", output="sos")
    audio -= 0.29 * signal.sosfiltfilt(mid, audio)
    assert np.isfinite(audio).all() and abs(audio).max() < 0.9
    FILE.parent.mkdir(exist_ok=True, parents=True)
    with wave.open(str(FILE), "wb") as out:
        out.setparams((2, 3, RATE, RATE * 84, "NONE", "uncompressed"))
        for block in np.split(audio.T, 84):
            pcm = np.rint(block * 8388607).astype("<i4", order="C")
            out.writeframesraw(pcm.view("u1").reshape(-1, 4)[:, :3].tobytes())


if __name__ == "__main__":
    render()
