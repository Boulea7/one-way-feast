"""Reopen after moving the kit. Exercise every sound channel and both caption switches."""
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import CHAPTERS, EDITS, FPS, FRAMES, MIXER, MOVIE, OPEN, SIZE, TRACKS, probes, titles


def verify(folder):
    root = Path(bpy.data.filepath).resolve().parent
    sc = bpy.context.scene
    r, ed = sc.render, sc.sequence_editor
    assert not bpy.data.libraries and r.filepath.startswith('//')
    assert (r.resolution_x, r.resolution_y) == SIZE and r.resolution_percentage == 100
    assert r.fps / r.fps_base == FPS and (sc.frame_start, sc.frame_end) == (1, FRAMES)
    assert r.use_sequencer and r.ffmpeg.audio_codec == 'AAC' and r.ffmpeg.audio_mixrate == 48000
    assert sc.view_settings.view_transform == 'Standard'
    assert sum(area.type == 'SEQUENCE_EDITOR' for area in bpy.context.screen.areas) == 2
    assert any(area.type == 'TEXT_EDITOR' and 'BRASIL' in area.spaces.active.text.as_string()
               for area in bpy.context.screen.areas)
    paths = set(bpy.utils.blend_paths())
    assert paths == {'//' + MOVIE} | {'//' + row[2] for row in MIXER} | {'//' + row[4] for row in titles()}
    for p in paths:
        f = Path(bpy.path.abspath(p)).resolve()
        assert f.is_relative_to(root) and f.is_file()
    assert [ed.channels[n].mute for n in range(1, 9)] == [True]*4 + [False]*3 + [True]
    assert {m.frame: m.name for m in sc.timeline_markers} == CHAPTERS
    assert {c.type for c in ed.strips} == {'MOVIE', 'SOUND', 'IMAGE'}
    assert all(not c.mute for c in ed.strips)

    def clips(kind):
        return sorted((c for c in ed.strips if c.type == kind), key=lambda c: (c.channel, c.left_handle))

    for i, (s, row) in enumerate(zip(clips('SOUND'), MIXER, strict=True), 1):
        assert s.sound.filepath == '//' + row[2] and s.channel == i and s.volume == 1
        assert (s.left_handle, s.right_handle) == (1, FRAMES+1)
    for s, (start, end, name, _) in zip(clips('MOVIE'), EDITS, strict=True):
        assert (s.left_handle, s.right_handle, s.name) == (start, end, name)
        assert s.filepath == '//' + MOVIE and s.channel == 6
        assert s.content_start == 1 and s.content_duration == FRAMES and s.fps == FPS
        assert (s.elements[0].orig_width, s.elements[0].orig_height) == SIZE
    for s, (lane, start, end, _, path, _) in zip(clips('IMAGE'), titles(), strict=True):
        assert (s.channel, s.left_handle, s.right_handle) == (lane, start, end)
        assert s.directory + s.elements[0].filename == '//' + path and s.blend_type == 'ALPHA_OVER'
    print(f'{len(ed.strips)} strips, {len(paths)} linked files, {len(CHAPTERS)} chapter markers.')

    # First export the untouched default mix. Then test the remaining lanes in isolation.
    folder.mkdir(exist_ok=True)
    for lane in reversed(range(1, 6)):
        if lane != 5:
            ed.channels[lane+1].mute = True
            ed.channels[lane].mute = False
        bpy.ops.sound.mixdown(filepath=str(folder / f'channel-{lane}.wav'), check_existing=False,
                              container='WAV', codec='PCM', format='F32', mixrate=48000,
                              channels='STEREO', accuracy=512)
    r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 1
    for lane, name in [*TRACKS.items(), (None, 'clean')]:
        for n in TRACKS:
            ed.channels[n].mute = n != lane
        for f in ([OPEN, 640] if lane else probes()):
            sc.frame_set(f)
            r.filepath = str(folder / f'{name}-{f:04d}.png')
            bpy.ops.render.render(write_still=True, scene=sc.name)


if __name__ == '__main__':
    verify(Path(sys.argv[-1]).resolve())
