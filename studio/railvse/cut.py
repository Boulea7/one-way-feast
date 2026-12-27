"""Assemble a short film in Blender's Video Editing workspace."""
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import HERE, MOVIE, EPISODES, mixer

sys.path.insert(0, str(HERE.parent / 'timeline'))
from assemble import setup, workspace

GUIDE = """单程食旅   /   {title}
ONE WAY FEAST   /   {english}

4K   •   24 FPS   •   {running}

鼠标移到下方时间线。
Home 展开，空格播放。
Shift + ← 回到片头。

10   English  ·  Text
09   中文  ·  可改字
08   English  ·  Original
07   中文  ·  原画
06   画面  ·  {picture_count} 段
05   普通话全混音
04   音乐与拟音
03   普通话旁白  ·  {takes} 段
02   {music}  ·  配乐
01   拟音

字幕轨只开一条。
关 07，开 09，选中字幕。
按 N，在片段面板编辑文字。

声音选 05、04 或 01–03 分轨。
切换前请关掉原来的声音。
建议从小音量开始混音。

Toggle tracks on the left.
Use 08 for English captions,
10 to edit the words.
Listen to 05 for Mandarin,
04 for music and effects,
or 01–03 to remix.

移动工程请保留整套目录。
详见 EDIT.md  /  See EDIT.md

{model}，不能用于导航。
© OpenStreetMap contributors
ODbL 1.0  ·  See NOTICE.txt
github.com/Boulea7/one-way-feast
"""


def caption_strip(strip, left, right, color):
    strip.color_tag = f'COLOR_{color:02d}'
    strip.blend_type = 'ALPHA_OVER'
    strip.select = False
    for frame, alpha in [(left, .32), (left+2, 1.), (right-3, 1.), (right-1, .32)]:
        strip.blend_alpha = alpha
        strip.keyframe_insert('blend_alpha', frame=frame)


def create(plan, target):
    if not bpy.app.background or bpy.data.filepath or target.exists():
        raise RuntimeError('Use a clean background Video_Editing template and a fresh output.')
    scene = bpy.context.scene
    setup(scene)
    workspace()
    guide = bpy.data.texts['开始剪辑 · Start here']
    guide.clear()
    episode = EPISODES[plan['slug']]
    running = '%02d:%02d' % divmod(episode['seconds'],60)
    guide.write(GUIDE.format(**episode,english=episode['name'].upper(),running=running,
                             picture_count=len(plan['clips'])))
    opening = plan['title_frames'][0]
    guide.current_line_index = guide.current_character = 0
    scene.name = ('TEST ONLY  /  ' if plan['proof'] else '') + episode['title'] + '  ·  ' + episode['name']
    scene.render.filepath = '//renders/One-Way-Feast-' + plan['slug'].title() + '-'
    scene.frame_end = plan['length']
    ed = scene.sequence_editor_create()
    assert not ed.strips
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)

    labels = [row[0] for row in mixer(episode)] + [episode['title'], '中文原画', 'English', '中文改字', 'Edit EN']
    for lane, name in enumerate(labels, 1):
        ed.channels[lane].name = name
        ed.channels[lane].mute = lane not in (5, 6, 7)
    for lane, left, right, title, path, color in plan['sounds']:
        strip = ed.strips.new_sound(title, '//' + path, lane, 1)
        strip.left_handle, strip.right_handle = left, right
        strip.color_tag = f'COLOR_{color:02d}'
        strip.show_waveform = True
        strip.select = False
    for left, right, title, color, key, first in plan['clips']:
        strip = ed.strips.new_movie(title, '//' + MOVIE, 6, 1)
        strip.left_handle, strip.right_handle = left, right
        strip.blend_type = 'REPLACE'
        strip.color_tag = f'COLOR_{color:02d}'
        strip.select = False
        if left <= opening < right:
            ed.active_strip = strip
    for f, title in plan['markers']:
        scene.timeline_markers.new(title, frame=f).select = False
    for lane, left, right, title, path, words in plan['cards']:
        plate = ed.strips.new_image(title, '//' + path, lane, left)
        plate.right_handle = right
        caption_strip(plate, left, right, 3 if lane == 7 else 6)
        # Native text copies on muted lanes allow immediate editing without
        # requiring any installed system typeface. The plates keep the film look.
        text = ed.strips.new_effect(name='改字 ' + title, type='TEXT', channel=lane+2,
                                    frame_start=left, length=right-left)
        text.text = words
        text.font_size = 82
        text.location = (.5, .112)
        text.color = (1., .968, .916, 1.)
        text.use_shadow = True
        text.use_outline = True
        text.outline_color = (.012, .036, .078, .98)
        text.outline_width = .055
        caption_strip(text, left, right, 4 if lane == 7 else 5)
    scene.frame_set(opening)
    assert all(p.startswith('//') for p in bpy.utils.blend_paths())
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


if __name__ == '__main__':
    create(json.loads(Path(sys.argv[-2]).read_text(encoding='utf8')), Path(sys.argv[-1]).resolve())
