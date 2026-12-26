"""Inspect the moved edit, isolate each lane, compare chapter cuts and test four subtitle options."""
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import EPISODES, MOVIE, SIZE, mixer


def inspect(plan, folder):
    episode = EPISODES[plan['slug']]
    root = Path(bpy.data.filepath).resolve().parent
    sc = bpy.context.scene
    r, ed = sc.render, sc.sequence_editor
    assert not bpy.data.libraries and r.filepath.startswith('//')
    assert (r.resolution_x, r.resolution_y) == SIZE and r.resolution_percentage == 100
    assert r.fps / r.fps_base == plan['fps'] and (sc.frame_start, sc.frame_end) == (1, plan['length'])
    assert sc.frame_current == plan['title_frames'][0]
    assert r.use_sequencer and r.ffmpeg.audio_codec == 'AAC' and r.ffmpeg.audio_mixrate == 48000
    assert sc.view_settings.view_transform == 'Standard'
    assert sum(area.type == 'SEQUENCE_EDITOR' for area in bpy.context.screen.areas) == 2
    assert any(area.type == 'TEXT_EDITOR' and episode['name'].upper() in area.spaces.active.text.as_string()
               for area in bpy.context.screen.areas)
    paths = set(bpy.utils.blend_paths())
    assert paths == {'//' + MOVIE} | {'//' + row[2] for row in mixer(episode)} | {'//' + row[4] for row in plan['cards']}
    for p in paths:
        f = Path(bpy.path.abspath(p)).resolve()
        assert f.is_relative_to(root) and f.is_file()
    assert [ed.channels[n].mute for n in range(1, 11)] == [True]*4 + [False]*3 + [True]*3
    assert {m.frame: m.name for m in sc.timeline_markers} == dict(plan['markers'])
    assert {c.type for c in ed.strips} == {'MOVIE', 'SOUND', 'IMAGE', 'TEXT'}
    assert all(not c.mute for c in ed.strips)

    def clips(kind):
        return sorted((c for c in ed.strips if c.type == kind), key=lambda c: (c.channel, c.left_handle))

    for strip, (lane, a, b, name, path, _) in zip(clips('SOUND'), plan['sounds'], strict=True):
        assert strip.sound.filepath == '//' + path and strip.channel == lane and strip.volume == 1
        assert (strip.left_handle, strip.right_handle, strip.name) == (a, b, name)
    for strip, (start, end, name, *_rest) in zip(clips('MOVIE'), plan['clips'], strict=True):
        assert (strip.left_handle, strip.right_handle, strip.name) == (start, end, name)
        assert strip.filepath == '//' + MOVIE and strip.channel == 6
        assert strip.content_start == 1 and strip.content_duration == plan['length'] and strip.fps == plan['fps']
        expected = (192, 108) if plan['proof'] else SIZE
        assert (strip.elements[0].orig_width, strip.elements[0].orig_height) == expected
    for plate, text, card in zip(clips('IMAGE'), clips('TEXT'), plan['cards'], strict=True):
        lane, start, end, _, path, words = card
        assert (plate.channel, plate.left_handle, plate.right_handle) == (lane, start, end), card
        assert plate.directory + plate.elements[0].filename == '//' + path
        assert (text.channel, text.left_handle, text.right_handle) == (lane+2, start, end)
        assert text.text == words and plate.blend_type == text.blend_type == 'ALPHA_OVER'
    print(f'{len(ed.strips)} strips, {len(paths)} linked files, {len(sc.timeline_markers)} markers.', flush=True)

    # Check the untouched default mix first. Only change this reopened process.
    folder.mkdir(exist_ok=True)
    for lane in reversed(range(1, 6)):
        if lane != 5:
            ed.channels[lane+1].mute = True
            ed.channels[lane].mute = False
        bpy.ops.sound.mixdown(filepath=str(folder / f'channel-{lane}.wav'), check_existing=False,
                              container='WAV', codec='PCM', format='F32', mixrate=48000,
                              channels='STEREO', accuracy=512)
    r.threads_mode = 'FIXED'
    r.threads = 2
    r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 1
    for lane, name in [(7, 'zh'), (8, 'en'), (9, 'zh-text'), (10, 'en-text'), (0, 'clean')]:
        for n in range(7, 11):
            ed.channels[n].mute = n != lane
        for frame in plan['title_frames'] if lane else plan['frames']:
            sc.frame_set(frame)
            r.filepath = str(folder / f'{name}-{frame:04d}.png')
            bpy.ops.render.render(write_still=True, scene=sc.name)


if __name__ == '__main__':
    inspect(json.loads(Path(sys.argv[-2]).read_text(encoding='utf8')), Path(sys.argv[-1]).resolve())
