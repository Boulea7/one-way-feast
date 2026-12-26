"""Build the edit in Blender's Video Editing factory template."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import AUDIO, FPS, FRAMES, MOVIE, captions, edits, sound_path

GUIDE = """单程食旅
ONE WAY FEAST

4K    /    24 FPS    /    01:24

剪辑
把鼠标移到下方时间线。
Home 展开全部片段。
Shift + ← 回到片头。
空格播放或暂停。

画面
07   中文字幕
06   主画面 · 13 段

声音
05   原混音
04   配乐与拟音
03   旁白
02   配乐
01   拟音

只听配乐与拟音？
静音 05，再打开 04。
不要同时开启两条混音。

三维工程
另开 scenes 文件夹。
01   餐点转台
02   片头落桌
03   三桥与小车
04   双品牌地球
05   冰岛地形
06   肯德基地球
07   麦当劳地球
08   太平洋日出
09   地球与餐盘

改动模型后需重新渲染，
再替换时间线中的画面。
素材请与本文件一同移动。

球面示意，不供导航
© OpenStreetMap contributors
ODbL 1.0 · 详见 NOTICE.txt
github.com/Boulea7/one-way-feast
"""


def setup(scene):
    scene.name = "单程食旅  ·  One Way Feast"
    render = scene.render
    render.resolution_x = 3840
    render.resolution_y = 2160
    render.resolution_percentage = 100
    render.fps = FPS
    render.fps_base = 1
    render.use_sequencer = True
    render.use_compositing = False
    render.use_stamp = False
    render.use_stamp_filename = False
    render.filepath = "//renders/One-Way-Feast-"
    render.image_settings.media_type = "VIDEO"
    render.image_settings.file_format = "FFMPEG"
    encoder = render.ffmpeg
    encoder.format = "MPEG4"
    encoder.codec = "H264"
    encoder.constant_rate_factor = "CUSTOM"
    encoder.custom_constant_rate_factor = 17
    encoder.audio_codec = "AAC"
    encoder.audio_channels = "STEREO"
    encoder.audio_mixrate = 48000
    encoder.audio_bitrate = 256
    scene.sync_mode = "AUDIO_SYNC"
    scene.view_settings.view_transform = "Standard"
    scene.sequencer_colorspace_settings.name = "sRGB"
    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.frame_step = 1


def workspace():
    context = bpy.context
    guide = bpy.data.texts.new("开始剪辑 · Start here")
    guide.write(GUIDE)
    guide.current_line_index = 0
    guide.current_character = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
                if space.type == "SEQUENCE_EDITOR":
                    # Fit the preview on open. Frame the timeline with Home in the UI.
                    # In background mode, a region override can pass poll() and crash on view_all().
                    space.use_zoom_to_fit = True
                    space.use_proxies = False
                    space.show_markers = True
                    space.show_seconds = True
                    space.timeline_overlay.show_strip_source = False
                    space.timeline_overlay.show_strip_duration = False
                    space.timeline_overlay.show_fcurves = False
                    space.timeline_overlay.show_thumbnails = False
                    if space.view_type == "PREVIEW":
                        space.show_gizmo = False
                        space.show_overlays = False
            if screen == context.screen and area.type == "FILE_BROWSER":
                area.type = "TEXT_EDITOR"
                space = area.spaces.active
                space.text = guide
                space.show_word_wrap = True
                space.show_region_ui = False
                space.show_line_numbers = False
                space.show_syntax_highlight = False
                space.font_size = 13
                space.top = 0
    context.workspace.name = "剪辑  ·  Edit"


def assemble(destination):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start from a new background Video_Editing template.")
    scene = bpy.context.scene
    setup(scene)
    workspace()
    editor = scene.sequence_editor_create()
    assert not editor.strips and all(o.type == "CAMERA" for o in scene.objects)
    # Assign a relative root before opening media. The process uses factory
    # settings, and this preference only affects its own new scratch file.
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)

    for lane, (label, title, source, color) in enumerate(AUDIO, 1):
        strip = editor.strips.new_sound(title, "//" + sound_path(source), lane, 1)
        strip.color_tag = f"COLOR_{color:02d}"
        strip.show_waveform = True
        strip.select = False
        editor.channels[lane].name = label
        editor.channels[lane].mute = lane != 5
    editor.channels[6].name = "主画面"
    editor.channels[7].name = "中文字幕"
    for left, right, tag, title, color in edits():
        # Keep the original content_start at 1 so either handle can be
        # extended to expose adjacent footage.
        strip = editor.strips.new_movie(title, "//" + MOVIE, 6, 1)
        strip.left_handle = left
        strip.right_handle = right
        strip.blend_type = "REPLACE"
        strip.color_tag = f"COLOR_{color:02d}"
        strip.select = False
        marker = scene.timeline_markers.new(tag, frame=left)
        marker.select = False
        if left == 1:
            editor.active_strip = strip
    for left, right, title, path in captions():
        strip = editor.strips.new_image(title, "//" + path, 7, left)
        strip.right_handle = right
        strip.color_tag = "COLOR_03"
        strip.blend_type = "ALPHA_OVER"
        strip.select = False
        for frame, alpha in [(left, .32), (left+2, 1.), (right-3, 1.), (right-1, .32)]:
            strip.blend_alpha = alpha
            strip.keyframe_insert("blend_alpha", frame=frame)
    scene.frame_set(124)
    assert all(path.startswith("//") for path in bpy.utils.blend_paths())
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)


if __name__ == "__main__":
    assemble(Path(sys.argv[-1]).resolve())
