"""Re-open the moved VSE project and render one 4K sample from each edit."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import AUDIO, FPS, FRAMES, MOVIE, captions, edits, sound_path


def verify(qa):
    root = Path(bpy.data.filepath).parent
    scene = bpy.context.scene
    r = scene.render
    ed = scene.sequence_editor
    assert not bpy.data.libraries
    assert [r.resolution_x, r.resolution_y, r.resolution_percentage] == [3840, 2160, 100]
    assert r.fps / r.fps_base == FPS and (scene.frame_start, scene.frame_end) == (1, FRAMES)
    assert r.use_sequencer and r.filepath.startswith("//")
    assert r.ffmpeg.audio_codec == "AAC" and r.ffmpeg.audio_mixrate == 48000
    assert scene.view_settings.view_transform == "Standard"
    assert sum(a.type == "SEQUENCE_EDITOR" for a in bpy.context.screen.areas) == 2
    assert any(a.type == "TEXT_EDITOR" and a.spaces.active.text for a in bpy.context.screen.areas)
    paths = set(bpy.utils.blend_paths())
    assert paths == {"//" + MOVIE} | {
        "//" + sound_path(row[2]) for row in AUDIO
    } | {"//" + row[3] for row in captions()}
    for path in paths:
        file = Path(bpy.path.abspath(path)).resolve()
        assert file.is_relative_to(root) and file.is_file()
    assert {s.type for s in ed.strips} == {"SOUND", "MOVIE", "IMAGE"}
    assert all(not strip.mute for strip in ed.strips)
    assert [ed.channels[i].mute for i in range(1, 8)] == [True]*4 + [False]*3

    def clips(kind):
        return sorted((s for s in ed.strips if s.type == kind), key=lambda s: (s.channel, s.left_handle))

    for i, (strip, row) in enumerate(zip(clips("SOUND"), AUDIO, strict=True), 1):
        assert strip.sound.filepath == "//" + sound_path(row[2]) and strip.channel == i
        assert (strip.left_handle, strip.right_handle) == (1, FRAMES + 1)
    frames = []
    for strip, (left, right, tag, name, _) in zip(clips("MOVIE"), edits(), strict=True):
        assert (strip.name, strip.filepath, strip.channel) == (name, "//" + MOVIE, 6)
        assert strip.content_start == 1 and strip.content_duration == FRAMES and strip.fps == FPS
        assert (strip.left_handle, strip.right_handle) == (left, right)
        assert scene.timeline_markers[tag].frame == left
        assert (strip.elements[0].orig_width, strip.elements[0].orig_height) == (3840, 2160)
        frames.append((left + right) // 2)
    for strip, (left, right, _, path) in zip(clips("IMAGE"), captions(), strict=True):
        assert strip.directory + strip.elements[0].filename == "//" + path
        assert (strip.left_handle, strip.right_handle, strip.channel) == (left, right, 7)
        assert strip.blend_type == "ALPHA_OVER"
    print(f"Checked {len(ed.strips)} strips, {len(paths)} media files, {len(frames)} edits.")

    # Only modify the reopened process, never the .blend on disk.
    qa.mkdir(parents=True, exist_ok=True)
    bpy.ops.sound.mixdown(filepath=str(qa / "check.wav"), check_existing=False,
                          container="WAV", codec="PCM", format="F32", mixrate=48000,
                          channels="STEREO", accuracy=512)
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 1
    for number, subtitles in [(124, True), (124, False), *((f, False) for f in frames)]:
        ed.channels[7].mute = not subtitles
        scene.frame_set(number)
        flag = "title" if subtitles else "base"
        r.filepath = str(qa / f"{flag}-{number:04d}.png")
        bpy.ops.render.render(write_still=True, scene=scene.name)


if __name__ == "__main__":
    verify(Path(sys.argv[-1]).resolve())
