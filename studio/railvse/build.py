"""Assemble and validate one portable Blender editing project."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
import soundfile as sf

sys.dont_write_bytecode = True
from reel import HERE, ROOT, MOVIE, EPISODES, SIZE, mixer, schedule

sys.path.insert(0, str(HERE.parent / 'timeline'))
from package import audit_scene

CACHE = Path.home() / '.cache/one-way-feast'
FF = ['ffmpeg', '-v', 'error', '-nostdin', '-threads', '2', '-filter_threads', '1']


def picture(path, plan, source=False):
    data = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-show_chapters', '-of', 'json', path]))
    streams = data['streams']
    video, = [s for s in streams if s['codec_type'] == 'video']
    fps = plan['fps']
    assert (video['width'], video['height']) == SIZE and video['codec_name'] == 'h264'
    assert int(video['nb_frames']) == plan['length'] and video['avg_frame_rate'] == f'{fps}/1'
    assert abs(float(video['duration']) - plan['length']/fps) < .001
    assert all(video[k] == 'bt709' for k in ('color_space', 'color_transfer', 'color_primaries'))
    if source:
        if '.rendering.' in path.name:
            raise ValueError('Wait for the completed clean 4K master.')
        for kind, codes in [('audio', ['zho', 'zxx']), ('subtitle', ['zho', 'eng'])]:
            assert [s['tags']['language'] for s in streams if s['codec_type'] == kind] == codes
        assert [(1+round(fps*float(c['start_time'])), c['tags']['title'])
                for c in data['chapters']] == plan['markers']
    else:
        assert len(streams) == 1 and not data['chapters']
    return subprocess.check_output([*FF, '-i', path, '-map', '0:v:0', '-c:v', 'copy', '-f', 'hash', '-'])


def make_leader(work, movie, seconds):
    # A two-second generator for the optional smoke test. This file cannot pass
    # the publishable project's video checks, and never leaves the scratch area.
    leader = work / 'test-only.mp4'
    subprocess.run([*FF, '-n', '-f', 'lavfi', '-i', 'testsrc2=size=192x108:rate=24:duration=2',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-threads:v', '1', leader], check=True)
    subprocess.run([*FF, '-n', '-stream_loop', str(seconds//2 - 1), '-i', leader, '-c:v', 'copy', movie], check=True)


def fill(kit, plan, args):
    from captions import caption
    from graphics import Frame, font

    (kit / 'media').mkdir()
    if args.proof:
        make_leader(kit.parent, kit / MOVIE, EPISODES[plan['slug']]['seconds'])
    else:
        original = picture(args.master, plan, True)
        subprocess.run([*FF, '-n', '-i', args.master, '-map', '0:v:0', '-c:v', 'copy', '-map_metadata', '-1',
                        '-map_chapters', '-1', '-movflags', '+faststart', kit / MOVIE], check=True)
        assert picture(kit / MOVIE, plan) == original, 'Compressed picture stream changed'
        print('Picture', original.decode().strip(), flush=True)
    for lane, (_, _, path, _) in enumerate(mixer(EPISODES[plan['slug']]), 1):
        target = kit / path
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(args.art / path, target)
        info = sf.info(target)
        assert info.samplerate == 48000 and info.frames*plan['fps'] == 48000*plan['length']
        assert info.channels == (1 if lane == 3 else 2)
    for _, _, _, _, path, words in plan['cards']:
        target = kit / path
        target.parent.mkdir(exist_ok=True)
        frame = Frame(args.art)
        frame.c.clear(0)
        assert all(font('medium', 80).textToGlyphs(words)), words
        caption(frame, 1., cues=[(0., 2., words, '')])
        target.write_bytes(bytes(frame.surface.makeImageSnapshot().encodeToData()))


def blender(work, queue, *args):
    env = dict(os.environ, TMPDIR=str(work)+os.sep, PYTHONDONTWRITEBYTECODE='1')
    launcher = [sys.executable, '-B', queue] if queue else []
    subprocess.run([*launcher, 'blender', '-b', '--factory-startup', '--offline-mode', '--disable-autoexec', '-t', '2',
                    '--python-exit-code', '1', *args], env=env, check=True)


def audio_check(kit, qa, plan):
    for lane, (_, _, source, _) in enumerate(mixer(EPISODES[plan['slug']]), 1):
        x, sr = sf.read(kit / source, dtype='float32', always_2d=True)
        y, rate = sf.read(qa / f'channel-{lane}.wav', dtype='float32')
        assert sr == rate == 48000 and len(x) <= len(y) <= len(x)+512
        assert y.shape[1] == 2 and not np.any(np.abs(y[len(x):]) > 1e-5)
        # Centre-panning the mono voice stem reduces each channel by 3.01 dB.
        gain = 2**(-.5) if lane == 3 else 1.
        peak = np.max(np.abs(y[:len(x)] - x*gain))
        print(f'Lane {lane}, {len(x)} samples, gain {gain:.6f}, max delta {peak:.8f}')
        assert peak < 1e-5


def visual_check(kit, qa, plan):
    errors = []
    for n in plan['frames']:
        clean = np.asarray(Image.open(qa / f'clean-{n:04d}.png')).astype(np.int16)
        if not plan['proof']:
            raw = subprocess.check_output([
                *FF, '-ss', f"{(n-1)/plan['fps']:.8f}", '-i', kit / MOVIE, '-frames:v', '1',
                '-pix_fmt', 'rgb24', '-threads', '1', '-f', 'rawvideo', '-'])
            expected = np.frombuffer(raw, np.uint8).reshape((2160, 3840, 3))
            error = np.abs(clean - expected).mean()
            if error > 1.5:
                raise ValueError(f'Frame {n} differs by {error:.3f}/255')
            errors.append(error)
        if n in plan['title_frames']:
            changes = []
            for lang in ('zh', 'en', 'zh-text', 'en-text'):
                title = np.asarray(Image.open(qa / f'{lang}-{n:04d}.png'))
                change = np.abs(clean - title)
                assert change[:1500].max() <= 1
                assert (change[1760:2020] > 50).sum() > 10000, (n, lang)
                changes.append(title.astype(np.int16))
            for a, b in [(0,1), (2,3)]:
                assert (np.abs(changes[a]-changes[b]) > 50).sum() > 10000
    if errors:
        print(f'{len(errors)} visual probes. Max mean RGB error {max(errors):.3f}/255.')


def main():
    if not __debug__:
        raise RuntimeError('Validation requires Python assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--film', choices=EPISODES, default='rail')
    parser.add_argument('--master', type=Path)
    parser.add_argument('--art', type=Path, default=CACHE / 'art')
    parser.add_argument('--output', type=Path)
    queue = CACHE / 'art/blender_queued.py'
    parser.add_argument('--queue', type=Path, default=queue if queue.is_file() else None,
                        help='Python wrapper serializing Blender on a shared renderer')
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument('--check', action='store_true', help='Verify the existing project against the master')
    kind.add_argument('--proof', action='store_true', help='Test the layout on a tiny video in a private work area')
    args = parser.parse_args()
    episode = EPISODES[args.film]
    if not args.master:
        args.master = ROOT / f'.local/deliverables/one-way-feast-{args.film}-4k.mp4'
    out = (args.output or CACHE / (args.film + 'vse')).resolve()
    out.mkdir(exist_ok=True, parents=True)
    names = ('edit.blend', 'media', episode['sound'])
    if not args.check and not args.proof and any((out / name).exists() for name in names):
        raise FileExistsError('Use a fresh output directory or --check.')
    plan = schedule((out if args.check else args.art) / mixer(episode)[2][2], args.film)
    plan['proof'] = args.proof
    if args.proof:
        plan['frames'] = plan['title_frames']
    work = Path(tempfile.mkdtemp(dir=out, prefix='.proof-' if args.proof else '.test-'))
    print('Test directory', work, flush=True)
    manifest = work / 'plan.json'
    manifest.write_text(json.dumps(plan, ensure_ascii=False), encoding='utf8')
    if args.check:
        kit = out
        assert picture(kit / MOVIE, plan) == picture(args.master, plan, True)
    else:
        stage = work / 'stage'
        stage.mkdir()
        fill(stage, plan, args)
        blender(work, args.queue, '--app-template', 'Video_Editing', '-P', HERE / 'cut.py', '--',
                manifest, stage / 'edit.blend')
        kit = work / ('TEST ONLY' if args.proof else episode['name'] + ' assembly')
        stage.rename(kit)
    audit_scene(kit / 'edit.blend', False)
    qa = work / 'qa'
    blender(work, args.queue, kit / 'edit.blend', '-P', HERE / 'verify.py', '--', manifest, qa)
    audio_check(kit, qa, plan)
    visual_check(kit, qa, plan)
    if not args.check and not args.proof:
        for name in names:
            (kit / name).rename(out / name)
        kit = out
    print(('Proof only' if args.proof else 'Verified'), kit / 'edit.blend')


if __name__ == '__main__':
    main()
