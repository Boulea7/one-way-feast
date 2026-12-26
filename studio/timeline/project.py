"""Edit decision list and portable media layout for the VSE project."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FPS = 24
FRAMES = 84 * FPS
MOVIE = "media/picture.mp4"

# First source frame, zero based. 244 is the nearest frame to the middle
# of the 9.82–10.46 s dissolve. Both sides keep the original transition.
CUTS = (
    (0, "开场", "芝麻与炸鸡", 2),
    (168, "店数", "两个招牌", 3),
    (244, "断路", "夏威夷与美国本土", 5),
    (336, "三桥", "加拿大三条支路", 1),
    (576, "筛选", "四份地图与门店样本", 6),
    (768, "地球", "球面短弧", 5),
    (1056, "冰岛", "八站穷举", 4),
    (1296, "肯德基", "肯德基 · 东南亚", 1),
    (1392, "麦当劳", "麦当劳 · 北美", 3),
    (1488, "合并", "双品牌 · 欧洲", 2),
    (1584, "日出", "太平洋 · 最长一段", 6),
    (1776, "餐盘", "每天三家", 3),
    (1920, "片尾", "鸣谢与数据来源", 8),
)

# Mixer lanes, from the bottom up. Switch at channel level, leaving
# individual strips fully available for additional per-clip mutes.
AUDIO = (
    ("拟音", "车轮、桥缝与气流", "music/foley.wav", 8),
    ("配乐", "子午线", "music/score.wav", 7),
    ("旁白", "普通话干声", "edit/narration.wav", 6),
    ("纯乐混音", "配乐与拟音", "edit/instrumental.wav", 5),
    ("原混音", "普通话、配乐与拟音", "edit/mandarin.wav", 4),
)
SCENES = {
    "01-food": "food/miniatures.blend",
    "02-prologue": "prologue/shot.blend",
    "03-bridges": "bridges/shot.blend",
    "04-globe": "orbit/one-way-feast.blend",
    "05-iceland": "iceland/shot.blend",
    "06-kfc": "orbit/kfc/one-way-feast.blend",
    "07-mcd": "orbit/mcd/one-way-feast.blend",
    "08-pacific": "pacific/shot.blend",
    "09-finale": "finale/shot.blend",
}


def edits():
    for index, (frame, tag, title, color) in enumerate(CUTS):
        end = CUTS[index + 1][0] if index + 1 < len(CUTS) else FRAMES
        yield frame + 1, end + 1, tag, f"{index+1:02d}  {title}", color


def captions():
    rows = json.loads((HERE.parent / "film/subtitles.json").read_text(encoding="utf8"))
    for n, (t0, t1, zh, _) in enumerate(rows, 1):
        start = 1 + math.ceil(t0 * FPS)
        end = 1 + math.ceil(t1 * FPS)
        yield start, end, f"{n:02d}  {zh[:16]}", f"media/zh/{n:02d}.png"


def sound_path(path):
    return "media/" + Path(path).name
