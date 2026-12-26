"""Build the 44-second film edit. Reopen and compare media after moving the files."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
import soundfile as sf

sys.dont_write_bytecode = True
from reel import CHAPTERS, CUES, EDITS, FPS, FRAMES, HERE, MIXER, MOVIE, OPEN, ROOT, SIZE, probes, titles

sys.path.insert(0, str(HERE.parent / 'timeline'))
from package import audit_scene, blender

MASTER = ROOT / '.local/deliverables/one-way-feast-brazil-4k.mp4'
CACHE = Path.home() / '.cache/one-way-feast'


def picture(path, with_audio):
    data = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-show_chapters', '-of', 'json', path]))
    streams = data['streams']
    video, = [s for s in streams if s['codec_type'] == 'video']
    assert (video['width'], video['height']) == SIZE and video['codec_name'] == 'h264'
    assert int(video['nb_frames']) == FRAMES and video['avg_frame_rate'] == f'{FPS}/1'
    assert abs(float(video['duration']) - FRAMES/FPS) < .001
    assert all(video[k] == 'bt709' for k in ('color_space', 'color_transfer', 'color_primaries'))
    if with_audio:
        for kind in ('audio', 'subtitle'):
            assert sum(s['codec_type'] == kind for s in streams) == 2
        assert {1 + round(FPS*float(c['start_time'])): c['tags']['title'] for c in data['chapters']} == CHAPTERS
    else:
        assert len(streams) == 1 and not data['chapters']
    return subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-map', '0:v:0',
        '-c:v', 'copy', '-f', 'hash', '-'])


def fill(kit, art, source):
    sys.path.insert(0, str(HERE.parent / 'film'))
    from captions import caption
    from graphics import Frame, font

    if '.rendering.' in source.name:
        raise ValueError('Use the final dual-audio 4K export.')
    packet_hash = picture(source, True)
    (kit / 'media').mkdir()
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-i', source, '-map', '0:v:0',
                    '-c:v', 'copy', '-map_metadata', '-1', '-map_chapters', '-1',
                    '-movflags', '+faststart', kit / MOVIE], check=True)
    assert picture(kit / MOVIE, False) == packet_hash, 'Compressed video packets differ'
    print('Picture', packet_hash.decode().strip())
    for _, _, path, _ in MIXER:
        target = kit / path
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(art / path, target)
        info = sf.info(target)
        assert info.samplerate == 48000 and info.frames * FPS == 48000 * FRAMES
    for _, _, _, _, path, words in titles():
        target = kit / path
        target.parent.mkdir(exist_ok=True)
        frame = Frame(art)
        frame.c.clear(0)
        assert all(font('medium', 80).textToGlyphs(words)), words
        caption(frame, 1., cues=[(0., 2., words, '')])
        target.write_bytes(bytes(frame.surface.makeImageSnapshot().encodeToData()))


def audio_check(kit, qa):
    for lane, (_, _, source, _) in enumerate(MIXER, 1):
        x, sr = sf.read(kit / source, dtype='float32', always_2d=True)
        y, rate = sf.read(qa / f'channel-{lane}.wav', dtype='float32')
        assert sr == rate == 48000 and len(x) <= len(y) <= len(x)+512
        assert y.shape[1] == 2 and not np.any(np.abs(y[len(x):]) > 1e-5)
        # A centred mono stem is panned by Audaspace. Compare both channels to
        # the original samples, allowing a common constant power gain.
        gain = 1.
        if x.shape[1] == 1:
            gain = np.sum(x[:, 0] * y[:len(x), 0], dtype=np.float64) / np.sum(x*x, dtype=np.float64)
            assert .70 < gain < 1.001
        peak = np.max(np.abs(y[:len(x)] - x*gain))
        print(f'Lane {lane}, {len(x)} samples, gain {gain:.6f}, max delta {peak:.8f}')
        assert peak < 1e-5


def visual_check(kit, qa):
    errors = []
    for n in probes():
        raw = subprocess.check_output([
            'ffmpeg', '-v', 'error', '-nostdin', '-threads', '2', '-filter_threads', '1',
            '-ss', f'{(n-1)/FPS:.8f}', '-i', kit / MOVIE, '-frames:v', '1',
            '-pix_fmt', 'rgb24', '-threads', '1', '-f', 'rawvideo', '-'])
        expected = np.frombuffer(raw, np.uint8).reshape((2160, 3840, 3))
        clean = np.asarray(Image.open(qa / f'clean-{n:04d}.png')).astype(np.int16)
        error = np.abs(clean - expected).mean()
        if error > 1.5:
            raise ValueError(f'Frame {n} differs by {error:.3f}/255')
        errors.append(error)
        if n in (OPEN, 640):
            zh, en = [np.asarray(Image.open(qa / f'{language}-{n:04d}.png')) for language in ('zh', 'en')]
            for change in [clean - zh, clean - en, zh.astype(np.int16) - en]:
                assert np.abs(change[:1500]).max() <= 1
                assert (np.abs(change[1820:2010]) > 50).sum() > 10000
    print(f'{len(errors)} visual probes. Max mean RGB error {max(errors):.3f}/255.')


def main():
    if not __debug__:
        raise RuntimeError('Run validation with Python assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--master', type=Path, default=MASTER)
    parser.add_argument('--art', type=Path, default=CACHE / 'art')
    parser.add_argument('--output', type=Path, default=CACHE / 'riovse')
    parser.add_argument('--check', action='store_true', help='Verify an already assembled or unpacked project')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=out, prefix='.test-'))
    print('Test files', work, flush=True)
    if not args.check:
        names = ('edit.blend', 'media', 'riopreto')
        if any((out / name).exists() for name in names):
            raise FileExistsError('Choose a new output directory.')
        stage = work / 'stage'
        stage.mkdir()
        fill(stage, args.art, args.master)
        blender(work, '--app-template', 'Video_Editing', '-P', HERE / 'cut.py', '--', stage / 'edit.blend')
        for name in names:
            (stage / name).rename(out / name)
        stage.rmdir()
    else:
        assert picture(out / MOVIE, False) == picture(args.master, True)
    audit_scene(out / 'edit.blend', False)
    qa = work / 'qa'
    blender(work, out / 'edit.blend', '-P', HERE / 'verify.py', '--', qa)
    audio_check(out, qa)
    visual_check(out, qa)
    print(f'Passed {len(EDITS)} shots, {len(CUES)} cues in two languages. {out / "edit.blend"}')


if __name__ == '__main__':
    main()
