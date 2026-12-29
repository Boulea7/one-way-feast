"""16 s Boracay cue. Usage: python studio/boracay/sound.py score.wav island.wav"""
import argparse

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

SR = 48000
N = SR * 16


def ramp(t, start, end):
    return np.sin(np.clip((t - start) / (end - start), 0, 1) * np.pi / 2) ** 2


def edit(score):
    # Preserve the full felt/glass duet. Cross the barlines just before the
    # next kick, so the panorama and the final D chord keep their original attacks.
    source, rate = sf.read(score, start=53 * SR, frames=30 * SR)
    if rate != SR or source.shape != (30 * SR, 2):
        raise ValueError("Expected the full 48 kHz stereo Meridian master")
    t = np.arange(N) / SR
    fly = ramp(t, 11.61, 11.999)
    resolve = ramp(t, 13.78, 13.999)
    mix = np.zeros((N, 2))
    for offset, gain in [(1, 1 - fly), (9, fly - resolve), (11, resolve)]:
        mix += source[offset * SR:offset * SR + N] * np.sqrt(gain[:, None])
    return mix * (ramp(t, 0, .012) * (1 - ramp(t, 14.93, 15.56)))[:, None]


def island():
    rng = np.random.default_rng(1704)
    bus = np.zeros((N, 2))

    def put(at, x, pan):
        i = round(at * SR)
        bus[i:i + len(x)] += x[:, None] * np.sqrt([1 - pan, 1 + pan])

    def noise(t, lo, hi):
        sos = butter(2, [lo, hi], btype="bandpass", fs=SR, output="sos")
        x = sosfilt(sos, rng.normal(size=t.size))
        return x / x.std()

    # Each small breaker throws off a separate, delayed wash of foam.
    for at, duration, level in [(0, 3.68, .022), (1.75, 3.42, .015),
                                (10.92, 3.28, .013), (12.85, 3.14, .009)]:
        t = np.arange(round(duration * SR)) / SR
        u = t / duration
        for side in [-1, 1]:
            crest = .26 + side * .036
            wave = ramp(u, 0, crest) * (1 - ramp(u, crest, .93))
            foam = ramp(u, crest - .09, crest + .06) * (1 - ramp(u, crest + .06, 1))
            put(at, level * (noise(t, 75, 620) * wave +
                             noise(t, 790, 5800) * foam * .39), side * .85)

    # The two burgers share a small ceramic double strike. A lower note on
    # the opposite side marks the bucket, then trails into the climb.
    for at, hz, pan in [(4, 880, -.32), (8, 880, -.12), (10, 587.33, .38)]:
        t = np.arange(SR) / SR
        for delay, pitch, amp in [(0, hz, .067), (.125, hz * 4 / 3, .041)]:
            bell = sum(g * np.sin(2 * np.pi * r * pitch * t) * np.exp(-k * t)
                       for r, g, k in [(1, 1, 5.8), (2.01, .25, 10), (3.71, .1, 28)])
            bell *= amp * ramp(t, 0, .002) * (1 - ramp(t, .78, 1))
            put(at + delay, bell, pan)
            put(at + delay + .078, .16 * bell, -pan)

    # Wrapping paper, followed by shorter dry crackles on the fried crust.
    for at, duration, pan in [(4.46, .39, -.38), (8.46, .37, -.16), (10.43, .24, .35)]:
        t = np.arange(round(SR * duration)) / SR
        put(at, .012 * noise(t, 680, 3900) * np.sin(np.pi * t / duration) ** 2, pan)
        for _ in range(31):
            offset = rng.beta(2, 3) * duration
            s = np.arange(1440) / SR
            crack = noise(s, 1400, 9000) * np.exp(-s * rng.uniform(180, 700))
            put(at + offset, rng.uniform(.008, .036) * crack, pan + rng.uniform(-.1, .1))
    return bus


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score")
    parser.add_argument("output")
    args = parser.parse_args()
    x = edit(args.score) + island()
    meter = pyln.Meter(SR)
    x *= 10 ** ((-16 - meter.integrated_loudness(x)) / 20)
    peak = np.max(np.abs(resample_poly(x, 4, 1, axis=0)))
    x *= min(1, 10 ** (-1.5 / 20) / peak)
    sf.write(args.output, x, SR, format="WAV", subtype="PCM_24")
    print(f"{meter.integrated_loudness(x):.2f} LUFS, {N} frames")


if __name__ == "__main__":
    main()
