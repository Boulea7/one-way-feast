"""The Brazil cut list uses one-based frame numbers and exclusive ends."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOVIE = 'media/picture.mp4'
FPS = 24
FRAMES = 44 * FPS
OPEN = 114
SIZE = 3840, 2160

MIXER = (
    ('拟音', '玻璃珠、计数器与罗盘', 'riopreto/audio/foley.wav', 8),
    ('配乐', '小票背面', 'riopreto/audio/score.wav', 7),
    ('旁白', '普通话干声', 'riopreto/edit/narration.wav', 6),
    ('无旁白', '配乐与拟音', 'riopreto/edit/instrumental.wav', 5),
    ('全混音', '普通话、配乐与拟音', 'riopreto/edit/mandarin.wav', 4),
)
CHAPTERS = {1: '一张小票', 145: '巴西补站', 265: '肯德基的绕行', 433: '一座商场',
            721: '两条路线', 913: '位置偏差'}
EDITS = (
    (1, 145, '01  小票与餐台', 3),
    (145, 433, '02  巴西与圣保罗州', 2),
    (433, 721, '03  伊瓜特米商场', 4),
    (721, 913, '04  二十三颗玻璃珠', 1),
    (913, 1057, '05  西移六十米', 5),
)
TRACKS = {7: 'zh', 8: 'en'}
CUES = json.loads((HERE.parent / 'riopreto/subtitles.json').read_text(encoding='utf8'))


def titles():
    for lane, lang in TRACKS.items():
        for n, (start, end, zh, en) in enumerate(CUES, 1):
            words = (zh if lang == 'zh' else en).replace('\n', ' ')
            left, right = 1 + math.ceil(start * FPS), 1 + math.ceil(end * FPS)
            yield lane, left, right, f'{lang.upper()} {n:02d}  {words[:18]}', f'media/{lang}/{n:02d}.png', words


def probes():
    # On each side of the cuts and of the change from country to regional map.
    return sorted({OPEN, 640, FRAMES, *[i for f in CHAPTERS for i in (f-1, f) if i]})
