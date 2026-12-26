"""Derive the edit decisions from the locked railway film. Blender reads the resulting JSON."""
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOVIE = 'media/picture.mp4'
OPEN = 109
SIZE = (3840, 2160)
MIXER = (
    ('拟音', '车轮、道岔与河流', 'signal/audio/foley.wav', 8),
    ('配乐', '灯阵', 'signal/audio/score.wav', 7),
    ('旁白', '普通话干声', 'signal/edit/narration.wav', 6),
    ('无旁白', '配乐与拟音', 'signal/edit/instrumental.wav', 5),
    ('全混音', '普通话、配乐与拟音', 'signal/edit/mandarin.wav', 4),
)
TRACKS = {7: 'zh', 8: 'en'}
COLORS = {'nighttrain': 5, 'switchmap': 2, 'signalbox': 3, 'mileage': 1, 'iquitos': 4}


def schedule(voice):
    """Frames in the returned plan are one-based and right-exclusive."""
    import numpy as np
    import soundfile as sf

    film = HERE.parent / 'railway'
    sys.path.insert(0, str(film))
    from artwork import CHAPTERS, CUES, CUTS, FPS, FRAMES, LENGTH, SECONDS

    assert LENGTH == len(FRAMES) == 2112 and SECONDS == 88 and FPS == 24
    assert len(CUES) == 24 and len(CHAPTERS) == 11
    markers = {1 + s*FPS: name for s, name in CHAPTERS}
    clips = []
    pos = 1
    for i, (key, first, count) in enumerate(CUTS, 1):
        end = pos + count
        assert FRAMES[pos-1:end-1] == [(key, j) for j in range(first, first+count)]
        title = f'{i:02d}  {markers[pos]}'
        clips.append([pos, end, title, COLORS[key], key, first])
        pos = end
    assert pos == LENGTH+1 and len(clips) == 7

    # Preserve every sample of the processed narration. Locate real gaps in the
    # 48 kHz stem near the locked takes, leaving silence on both handles.
    x, rate = sf.read(voice, dtype='float32')
    assert x.shape == (SECONDS*48000,) and rate == 48000
    step = rate // FPS
    takes = json.loads((film / 'takes.json').read_text())
    first = np.flatnonzero(x)
    breaks = np.flatnonzero(np.diff(first) > 2*step)
    starts, stops = np.r_[first[0], first[breaks+1]], np.r_[first[breaks]+1, first[-1]+1]
    assert len(starts) == len(takes) == 17
    assert all(abs(start - round(take[1]*rate)) < 100 for start, take in zip(starts, takes))
    boundaries = [1]
    for prev, nxt in zip(stops[:-1], starts[1:]):
        # In Blender an eighth of a second is exactly three frames.
        cut = 3*round(float(prev+nxt) / (6*step))
        # In 5.3.1, Audaspace seek rounding can pull a trimmed phrase one
        # sample early. At these three boundaries an extra silent frame
        # restored exact alignment in the isolated 48 kHz mixdown.
        if cut in (828, 948, 1029):
            cut += 1
        assert prev + 512 < cut*step < nxt - 512
        boundaries.append(1+cut)
    boundaries.append(LENGTH+1)

    sounds = []
    for lane, (name, title, path, color) in enumerate(MIXER, 1):
        parts = [(1, LENGTH+1, title)]
        if lane == 3:
            parts = []
            for i, (a,b,start) in enumerate(zip(boundaries, boundaries[1:], starts), 1):
                nearest = min(CUES, key=lambda row: abs(row[0]-start/rate))
                parts.append((a, b, f'旁白 {i:02d}  {nearest[2][:13]}'))
        for a, b, text in parts:
            sounds.append([lane, a, b, text, path, color])

    cards = []
    for lane, lang in TRACKS.items():
        for n, (start, end, zh, en) in enumerate(CUES, 1):
            words = (zh if lang == 'zh' else en).replace('\n', ' ')
            left, right = 1 + math.ceil(start * FPS), 1 + math.ceil(end * FPS)
            assert right-left > 5
            cards.append([lane, left, right, f'{lang.upper()} {n:02d}  {words[:17]}',
                          f'media/{lang}/{n:02d}.png', words])
    return dict(fps=FPS, length=LENGTH, markers=list(markers.items()), clips=clips,
                sounds=sounds, cards=cards, title_frames=[OPEN, 1461],
                frames=sorted({OPEN, 1461, LENGTH, *[i for f in markers for i in (f-1, f) if i]}))
