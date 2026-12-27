"""Derive portable edit decisions for each short. Blender reads the resulting JSON."""
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOVIE = 'media/picture.mp4'
SIZE = (3840, 2160)
TRACKS = {7: 'zh', 8: 'en'}
COLOURS = {'nighttrain': 5, 'switchmap': 2, 'signalbox': 3, 'mileage': 1, 'iquitos': 4,
           'frostcar': 2, 'icefield': 5, 'looproad': 4, 'lastmetres': 1,
           'stamp': 1, 'poptown': 2, 'shore': 5, 'bridges': 3, 'origami': 1, 'passage': 5,
           'brazilmap': 4, 'mall': 2, 'orrery': 3, 'gauges': 1, 'sundial': 2}
EPISODES = {
    'moon': dict(folder='feature', sound='feature', frames=4320, seconds=180, cues=43, chapters=16,
                 takes=33, clips=12, probes=[286, 2176, 4032], title='从零米到月亮', name='Postmarked Moon',
                 music='月亮邮差', fx='齿轮、纸张与海浪', model='球面示意'),
    'rail': dict(folder='railway', sound='signal', frames=2112, seconds=88, cues=24, chapters=11,
                 takes=17, probes=[109, 1461], title='两处换线', name='The Switches',
                 music='灯阵', fx='车轮、道岔与河流', model='球面示意'),
    'ice': dict(folder='aurora', sound='aurora', frames=2496, seconds=104, cues=31, chapters=14,
                takes=31, probes=[59, 1773], title='只差三十九米', name='39 Metres',
                music='晨星下的八个音', fx='路钉、风雪与车轮', model='局部路网'),
}


def mixer(episode):
    base = episode['sound']
    return (
        ('拟音', episode['fx'], f'{base}/audio/foley.wav', 8),
        ('配乐', episode['music'], f'{base}/audio/score.wav', 7),
        ('旁白', '普通话干声', f'{base}/edit/narration.wav', 6),
        ('无旁白', '配乐与拟音', f'{base}/edit/instrumental.wav', 5),
        ('全混音', '普通话、配乐与拟音', f'{base}/edit/mandarin.wav', 4),
    )


def schedule(voice, slug='rail'):
    """Frames in the returned plan are one-based and right-exclusive."""
    import numpy as np
    import soundfile as sf

    episode = EPISODES[slug]
    film = HERE.parent / episode['folder']
    sys.path.insert(0, str(film))
    from artwork import CHAPTERS, CUES, CUTS, FPS, FRAMES, LENGTH, SECONDS

    assert LENGTH == len(FRAMES) == episode['frames'] and SECONDS == episode['seconds'] and FPS == 24
    assert len(CUES) == episode['cues'] and len(CHAPTERS) == episode['chapters']
    markers = {1 + s*FPS: name for s, name in CHAPTERS}
    clips = []
    pos = 1
    timeline = [(c.name, c.first, c.count) for c in CUTS] if slug == 'moon' else CUTS
    for i, (key, first, count) in enumerate(timeline, 1):
        end = pos + count
        assert FRAMES[pos-1:end-1] == [(key, j) for j in range(first, first+count)]
        title = f'{i:02d}  {markers[pos]}'
        clips.append([pos, end, title, COLOURS[key], key, first])
        pos = end
    assert pos == LENGTH+1 and len(clips) == episode.get('clips', 7)

    # Preserve every sample of the processed narration. Locate real gaps in the
    # 48 kHz stem near the locked takes, leaving silence on both handles.
    x, rate = sf.read(voice, dtype='float32')
    assert x.shape == (SECONDS*48000,) and rate == 48000
    step = rate // FPS
    takes = json.loads((film / 'takes.json').read_text())
    first = np.flatnonzero(x)
    breaks = np.flatnonzero(np.diff(first) > 2*step)
    starts, stops = np.r_[first[0], first[breaks+1]], np.r_[first[breaks]+1, first[-1]+1]
    assert len(starts) == len(takes) == episode['takes']
    assert all(abs(start - round(take[1]*rate)) < 100 for start, take in zip(starts, takes))
    boundaries = [1]
    for prev, nxt in zip(stops[:-1], starts[1:]):
        # In Blender an eighth of a second is exactly three frames.
        cut = 3*round(float(prev+nxt) / (6*step))
        # In 5.3.1, Audaspace seek rounding can pull a trimmed phrase one
        # sample early or late. Adjust only boundaries verified in the
        # reopened file, then test all 48 kHz samples against the stem.
        verified = {'rail': (828, 948, 1029), 'ice': (795, 858, 951, 1017), 'moon': (231, 816, 912)}
        if cut in verified[slug]:
            cut += 1
        assert prev + 512 < cut*step < nxt - 512
        boundaries.append(1+cut)
    boundaries.append(LENGTH+1)

    sounds = []
    for lane, (name, title, path, color) in enumerate(mixer(episode), 1):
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
            if cards and cards[-1][0] == lane and left < cards[-1][2]:
                raise ValueError(f'Overlapping {lang} subtitles {n-1} and {n}')
            assert right-left > 5
            cards.append([lane, left, right, f'{lang.upper()} {n:02d}  {words[:17]}',
                          f'media/{lang}/{n:02d}.png', words])
    probes = episode['probes']
    return dict(fps=FPS, length=LENGTH, markers=list(markers.items()), clips=clips, slug=slug,
                sounds=sounds, cards=cards, title_frames=probes,
                frames=sorted({*probes, LENGTH, *[i for f in markers for i in (f-1, f) if i]}))
