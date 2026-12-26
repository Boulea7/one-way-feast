"""Meridian / 子午线. A miniature for the one-way journey, 120 bpm."""
from synth import bass, beat, key, master, rng, strings, sweep

# Bass, bowed ensemble (low to high), and plucked ostinato voicing.
CHORDS = {
    "Bm9": ("B1", "B2 F#3 A3 D4 F#4", "B3 D4 F#4 A4 C#5"),
    "G":   ("G1", "D3 B3 D4 F#4 A4", "G3 D4 F#4 A4 B4"),
    "D":   ("D2", "A2 F#3 A3 D4 E4", "D3 A3 D4 E4 F#4"),
    "A":   ("A1", "E3 A3 C#4 E4 A4", "A3 C#4 E4 F#4 A4"),
    "D/F": ("F#1", "D3 A3 D4 E4 A4", "A3 D4 E4 F#4 A4"),
    "F#m": ("F#1", "C#3 A3 C#4 E4 F#4", "F#3 C#4 E4 F#4 A4"),
    "Em":  ("E2", "B2 G3 B3 D4 F#4", "E3 B3 D4 F#4 G4"),
    "Es":  ("E2", "B2 E3 G#3 B3 E4", "E3 B3 E4 G#4 B4"),
    "As":  ("A1", "E3 A3 D4 E4 A4", "A3 D4 E4 A4 B4"),
    "C":   ("C2", "G2 E3 B3 D4 G4", "C3 G3 E4 G4 B4"),
    "B":   ("B1", "B2 F#3 B3 D4 F#4", "B3 D4 F#4 B4 D5"),
}


def bed(at, duration, chord, power, bow=1, attack=0.55, bloom=0.62):
    root, parts, _ = CHORDS[chord]
    bass(at, root, duration - 0.18, power * 0.78)
    for i, note in enumerate(parts.split()):
        strings(at - attack * 0.2, note, duration - 0.05, power * bow * [0.61, 0.43, 0.36, 0.31, 0.22][i],
                [-0.28, 0.23, -0.42, 0.47, -0.16][i], attack, bloom, 0.47 + 0.53 * power)


def line(at, notes, level, kind="felt", hold=1.25, pan=0):
    for i, (offset, note, accent) in enumerate(notes):
        key(at + offset, note, level * accent, hold, pan + 0.105 * ((i * 3) % 5 - 2), kind)


def steps(at, chord, level, variant=0, kind="wood"):
    notes = CHORDS[chord][2].split()
    patterns = [
        "0..21.3.0.2..13.",
        "0.12.3.12.4.3.2.",
        "0..13.2.1.2.3.4.",
        "0.12.3.42.3.1.2.",
    ]
    for i, part in enumerate(patterns[variant]):
        if part == ".":
            continue
        pos = i * 0.125 + rng.uniform(-0.008, 0.009) + (i % 2) * 0.009
        accent = 1 if i == 0 else 0.78 if i % 4 == 0 else rng.uniform(0.44, 0.69)
        key(at + pos, notes[int(part)], level * accent, 0.24, rng.uniform(-0.55, 0.55), kind)


def rhythm(at, level, busy=False):
    for offset, vel in [(0, 1), (0.75, 0.44), (1.25, 0.67 if busy else 0.28)]:
        beat(at + offset, vel * level)
    beat(at + 1.009, level * 0.146, "brush", 0.19)
    for i in range(8):
        if not busy and i % 2 == 0:
            continue
        off = i * 0.25 + rng.uniform(0.001, 0.016)
        beat(at + off, level * rng.uniform(0.038, 0.088), "tick", rng.uniform(-0.56, 0.56))
        if busy and i in (3, 6):
            beat(at + off + 0.129, level * 0.046, "tick", 0.44)


def arc(at, notes, level):
    for i, (delay, note, length) in enumerate(notes):
        strings(at + delay - 0.084, note, length, level, 0.12 if i % 2 else -0.1, 0.21, 0.38, 1.13)


# 00–14. Two phrases of fourteen beats. A rising fourth becomes the travelling motif.
beat(0.048, 0.76)
sweep(0.12, 0.12, 1.87, 0.17)
for at, chord, power in [(0, "Bm9", 0.49), (2, "G", 0.48), (4, "D", 0.56),
                         (7, "D", 0.61), (9, "F#m", 0.58), (11, "G", 0.7)]:
    bed(at, 3 if at in (4, 11) else 2, chord, power, attack=0.82)
    if at >= 7:
        steps(at, chord, 0.32, 0)
        rhythm(at, 0.42)
line(0, [(0.09, "A4", 0.83), (0.51, "D5", 1), (1.23, "E5", 0.6), (1.51, "F#5", 0.86),
         (2.5, "B4", 0.88), (3.22, "A4", 0.54), (4.04, "F#4", 0.83),
         (4.77, "E4", 0.52), (5.52, "D4", 0.59)], 0.79)
line(0, [(0.04, "B2", 1), (0.29, "F#3", 0.46), (2, "G2", 1), (2.25, "D3", 0.49),
         (4, "D3", 1), (4.21, "A3", 0.53)], 0.47, hold=1.75)
sweep(7, 1.26, 1.15, 0.151)
line(6.5, [(0, "A4", 0.53), (0.5, "D5", 1), (1.25, "E5", 0.63), (1.5, "F#5", 0.74),
           (2.52, "C#5", 0.8), (3.75, "A4", 0.49), (4.5, "B4", 1), (5.25, "D5", 0.6),
           (6, "F#5", 0.72), (6.51, "E5", 0.47)], 0.67)
line(7, [(0, "D6", 0.65), (2.48, "A5", 0.7), (4.25, "B5", 0.64), (5.52, "F#6", 0.45)], 0.32, "glass")
sweep(13.8, 1.2, 0.47, 0.19, False)

# 14–24. Three blocked crossings followed by a short held breath.
for i, chord in enumerate(("B", "G", "Em", "C", "As")):
    at = 14 + i * 2
    bed(at, 1.42 if i == 4 else 1.92, chord, 0.69, bow=0.79, attack=0.28, bloom=0.42)
    if i < 3:
        beat(at, 0.88)
        beat(at + 0.35, 0.245, "brush", (i - 1) * 0.48)
        steps(at, chord, 0.48)
        line(at, [(0, ("F#4", "D4", "B3")[i], 1), (0.75, ("D4", "B3", "G3")[i], 0.65)], 0.49)
    else:
        steps(at, chord, 0.38, 2)
        rhythm(at, 0.61)
arc(20, [(0, "G4", 1.4), (1.5, "B4", 0.45), (2, "A4", 1.35)], 0.33)
sweep(24, 1.56, 1.1, 0.26)

# 24–32. Two interlocking lines assemble. Pickup into the globe reveal.
for i, chord in enumerate(("Bm9", "G", "D/F", "A")):
    at = 24 + i * 2
    bed(at, 2 if i < 3 else 1.59, chord, 0.69 + 0.043 * i, bow=0.88)
    steps(at, chord, 0.4, 1)
    rhythm(at, 0.64 + i * 0.047, i in (1, 2))
    notes = CHORDS[chord][2].split()
    for j in (0, 1, 2):
        n = notes[j + 2]
        key(at + 0.25 + 0.5 * j, n[:-1] + str(int(n[-1]) + 1), 0.20 + 0.047 * i, 0.5, 0.36 - j * 0.37, "glass")
arc(24, [(0, "D4", 1.2), (1.25, "F#4", 0.65), (2, "B4", 1.4), (3.5, "A4", 2.1),
         (6, "C#5", 0.74), (6.75, "E5", 0.61)], 0.38)
sweep(31.89, 2.8, 2.48, 0.36)
line(31.47, [(0, "A4", 0.59), (0.22, "C#5", 0.51)], 0.65)

# 32–44. Open the aperture. Sustain the melody above the half-time percussion.
for i, chord in enumerate(("D", "A", "Bm9", "G", "Em", "As")):
    at = 32 + i * 2
    bed(at, 2 if i < 5 else 1.34, chord, [1.14, 1, 1.11, 1.09, 1, 0.91][i], bow=1.19, attack=0.41)
    if i < 5:
        steps(at, chord, 0.39, 3 if i % 2 else 1, "felt")
        rhythm(at, 0.99, True)
    else:
        beat(at, 0.9)
    if i % 2 == 0:
        beat(at + 0.012, 0.405, "brush", -0.2)
        sweep(at, 0.43, 2.5, 0.19)
    key(at, ["D3", "A2", "B2", "G2", "E3", "A2"][i], 0.58, 1.6)
theme = [(0, "D5", 0.75), (0.75, "E5", 0.25), (1, "F#5", 1.76), (2.75, "E5", 1.2),
         (4, "C#5", 0.47), (4.5, "D5", 1.3), (5.82, "A4", 0.7), (6.5, "B4", 0.98),
         (7.5, "D5", 0.46), (8, "E5", 0.85), (8.88, "F#5", 0.59), (9.5, "B4", 0.48),
         (10, "A4", 1.3)]
arc(32, theme, 0.61)
line(32, [(pos, note, 0.88 if duration > 0.6 else 0.59) for pos, note, duration in theme], 0.83)
line(32, [(0, "D6", 1), (1.5, "A5", 0.6), (4, "F#5", 0.7), (6.5, "B5", 0.6),
          (8, "E6", 0.53), (10, "A5", 0.75)], 0.32, "glass")
sweep(43.42, 0.45, 0.67, 0.13, False)

# 44–54. Iceland. Eight isolated glass notes answer the bass pizzicato.
for i, chord in enumerate(("Bm9", "G", "D", "A", "As")):
    at = 44 + i * 2
    bed(at, 2, chord, 0.43 + i * 0.038, bow=0.65, attack=0.91)
    notes = CHORDS[chord][2].split()
    key(at + 0.5, notes[0], 0.43, 0.33, -0.4, "wood")
    key(at + 1.25, notes[1], 0.29, 0.24, 0.31, "wood")
    if i == 4:
        steps(at, chord, 0.32, 2)
for i, note in enumerate("F#5 C#5 D5 B4 A4 D5 E5 A5".split()):
    key(44 + i, note, 0.66 if i % 2 == 0 else 0.52, 0.9, (i - 3.5) * 0.155, "glass")
sweep(54, 1.68, 0.93, 0.22)

# 54–66. The two instruments trade a route, then meet in counterpoint.
for i, chord in enumerate(("Bm9", "G", "D", "A", "Em", "G")):
    at = 54 + i * 2
    bed(at, 2, chord, 0.76 + i * 0.046, attack=0.37)
    steps(at, chord, 0.46, (1, 0, 2, 3, 2, 1)[i])
    rhythm(at, 0.77 + 0.036 * i, i >= 2)
    if i % 2 == 0:
        sweep(at, 0.64, 1.31, 0.16)
phrase = [(0, "D5", 1), (0.375, "A4", 0.48), (0.74, "B4", 0.61), (1.51, "F#5", 0.83),
          (2.25, "D5", 0.67), (2.74, "B4", 0.55), (3.25, "A4", 0.5)]
answer = [(0, "F#4", 1), (0.76, "A4", 0.72), (1.25, "D5", 0.92),
          (2, "C#5", 0.78), (2.5, "E5", 0.56), (3, "A5", 0.51)]
line(54, phrase, 0.74, "felt", 0.8, -0.21)
line(58, answer, 0.768, "glass", 0.83, 0.24)
line(62, phrase, 0.68, "felt", 0.8, -0.24)
line(62, [(0.18, "G4", 1), (0.86, "B4", 0.78), (1.25, "E5", 0.72),
          (2, "D5", 0.82), (2.5, "F#5", 0.61), (3, "A5", 0.59)], 0.628, "glass", 0.85, 0.28)
arc(62, [(0, "G4", 1.63), (2, "B4", 1), (3, "D5", 0.94)], 0.46)
sweep(66, 1.39, 2.52, 0.33)

# 66–84. Flight, Lydian light, cadence, a last unaccompanied echo on the credits.
for i, chord in enumerate(("D/F", "Es", "G", "As", "D", "G", "D")):
    at = 66 + i * 2
    bed(at, 2.1 if i < 6 else 3.4, chord, [0.97, 0.92, 1, 0.86, 0.87, 0.69, 0.54][i],
        attack=0.52, bloom=0.8 if i < 6 else 1.52)
    if i < 4:
        beat(at, 0.75)
        for j in range(8 if i != 3 else 5):
            beat(at + j * 0.25, 0.069 if j % 2 == 0 else 0.049, "tick", (-1)**j * 0.3)
    key(at + 0.01, CHORDS[chord][2].split()[0], 0.46, 1.66)
arc(66, [(0, "A4", 0.94), (1, "D5", 0.9), (2, "E5", 1.5), (3.5, "G#5", 0.5),
         (4, "F#5", 0.93), (5, "D5", 0.86), (6, "E5", 1.24), (8, "D5", 2),
         (10, "B4", 1.38), (11.4, "A4", 1.8)], 0.47)
line(66, [(0, "A4", 1), (1, "D5", 0.68), (2, "E5", 1), (3, "B4", 0.56),
          (4, "F#5", 0.86), (4.75, "B4", 0.64), (5.5, "D5", 0.68), (6, "E5", 0.76)], 0.75)
sweep(74, 1.53, 2.8, 0.24)
beat(74, 0.65)
line(74, [(0, "D5", 1), (0.74, "E5", 0.58), (1.01, "F#5", 0.84), (2, "B4", 0.78),
          (2.75, "A4", 0.6), (3.5, "F#4", 0.58), (4, "D4", 0.74), (4.12, "A4", 0.42)], 0.78, hold=1.95)
line(74, [(0.02, "A5", 0.84), (2.01, "D5", 0.72), (4.31, "F#5", 0.62),
          (5.56, "A4", 0.55), (6.04, "D5", 0.81)], 0.43, "glass", 1.93)
master()
