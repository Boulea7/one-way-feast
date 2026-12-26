"""Create the five-cut Rio Preto edit in the stock Blender Video Editing layout."""
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import CHAPTERS, EDITS, FRAMES, HERE, MIXER, MOVIE, OPEN, TRACKS, titles

sys.path.insert(0, str(HERE.parent / 'timeline'))
from assemble import setup, workspace

GUIDE = """单程食旅   /   巴西篇
ONE WAY FEAST   /   BRASIL
一座商场，两个答案

4K    •    24 FPS    •    00:44

把鼠标移到下方时间线。
Home 展开全部片段。
Shift + ← 回到开头。
空格播放或暂停。

在轨道左侧开关声音与字幕。
08   English subtitles
07   中文字幕
06   画面  ·  5 段
05   普通话全混音
04   配乐与拟音
03   普通话旁白
02   小票背面  ·  配乐
01   拟音

字幕选 07 或 08。
声音选 05、04 或 01–03 分轨。
切换前请先关掉当前轨道。

Toggle tracks on the left.
Use 07 or 08 for captions.
Listen to 05 for Mandarin,
04 for score and effects,
or 01–03 to remix.
Keep this folder together.

模型单独保存在各镜头目录。
修改后请重新渲染并替换画面。
详见 EDIT.md  /  See EDIT.md

球面示意，不能用于导航。
© OpenStreetMap contributors
ODbL 1.0  ·  See NOTICE.txt
github.com/Boulea7/one-way-feast
"""


def create(target):
    if not bpy.app.background or bpy.data.filepath or target.exists():
        raise RuntimeError('Use a new, empty background Video_Editing template and a fresh output.')
    scene = bpy.context.scene
    setup(scene)
    workspace()
    guide = bpy.data.texts['开始剪辑 · Start here']
    guide.clear()
    guide.write(GUIDE)
    guide.current_line_index = guide.current_character = 0
    scene.name = '一座商场，两个答案  ·  Brasil'
    scene.render.filepath = '//renders/One-Way-Feast-Brasil-'
    scene.frame_end = FRAMES
    ed = scene.sequence_editor_create()
    assert not ed.strips
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    for lane, (label, title, path, color) in enumerate(MIXER, 1):
        strip = ed.strips.new_sound(title, '//' + path, lane, 1)
        strip.color_tag = f'COLOR_{color:02d}'
        strip.show_waveform = True
        strip.select = False
        ed.channels[lane].name = label
        ed.channels[lane].mute = lane != 5
    ed.channels[6].name = '巴西篇'
    ed.channels[7].name = '中文字幕'
    ed.channels[8].name = 'English'
    ed.channels[8].mute = True
    for left, right, title, color in EDITS:
        strip = ed.strips.new_movie(title, '//' + MOVIE, 6, 1)
        strip.left_handle, strip.right_handle = left, right
        strip.blend_type = 'REPLACE'
        strip.color_tag = f'COLOR_{color:02d}'
        strip.select = False
        if left <= OPEN < right:
            ed.active_strip = strip
    for f, title in CHAPTERS.items():
        scene.timeline_markers.new(title, frame=f).select = False
    for lane, left, right, title, path, _ in titles():
        strip = ed.strips.new_image(title, '//' + path, lane, left)
        strip.right_handle = right
        strip.color_tag = 'COLOR_03' if TRACKS[lane] == 'zh' else 'COLOR_06'
        strip.blend_type = 'ALPHA_OVER'
        strip.select = False
        for f, opacity in [(left, .32), (left+2, 1.), (right-3, 1.), (right-1, .32)]:
            strip.blend_alpha = opacity
            strip.keyframe_insert('blend_alpha', frame=f)
    scene.frame_set(OPEN)
    assert all(p.startswith('//') for p in bpy.utils.blend_paths())
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


if __name__ == '__main__':
    create(Path(sys.argv[-1]).resolve())
