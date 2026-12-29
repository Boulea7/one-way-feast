"""Assemble the editable island kit and its companion 4K files."""
import argparse
from hashlib import file_digest
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import finish

ROOT = Path(__file__).resolve().parents[2]
STUDIO = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from package_release import audit, bundle, digest

FILM = 'one-way-feast-boracay-4k.mp4'
PRINT = 'one-way-feast-boracay-4k.png'
KIT = 'feast-boracay.zip'
SUMS = 'BORACAY_SHA256SUMS'


def project(args, staging):
    notice = (ROOT / 'web/src/type/OFL.txt').read_text()
    noto = staging / 'NotoSansSC-OFL.txt'
    noto.write_text("Noto Sans SC\n" + notice.split('Feast Wordmark (modified subset of Noto Sans SC)\n', 1)[1])
    files = {
        'White Beach.blend': args.scene,
        'tile.json': args.tile,
        'audio/score.wav': args.score,
        'audio/island.wav': args.mix,
        'NOTICE.txt': ROOT / 'NOTICE.txt',
        'README.md': STUDIO / 'README.md',
        'fonts/NotoSansSC.ttf': args.noto,
        'fonts/NotoSansSC-OFL.txt': noto,
        'data/fieldcheck/both.csv': ROOT / 'data/fieldcheck/both.csv',
        'sources/field/dec_stores/map/boracay.json': finish.ROOT / 'sources/field/dec_stores/map/boracay.json',
    }
    for src in (finish.SANS, finish.TALL, finish.MONO):
        files['fonts/' + src.name] = src
        files['fonts/' + src.parents[1].name + '-LICENSE.txt'] = src.parents[1] / 'LICENSE'
    for name in ('prepare.py', 'model.py', 'inspect_scene.py', 'render.py', 'finish.py',
                 'web.py', 'sound.py', 'verify.py', 'requirements.txt'):
        files['studio/boracay/' + name] = STUDIO / name
    index = staging / 'member-sums.txt'
    index.write_text(''.join(f'{digest(path)}  {name}\n' for name, path in sorted(files.items())))
    files['SHA256SUMS'] = index
    return files


def release(args):
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out) as td:
        staging = Path(td)
        source = project(args, staging)
        dest = out if args.check else staging
        if not args.check:
            bundle(dest / KIT, source)
        audit(dest / KIT)
        with zipfile.ZipFile(dest / KIT) as files:
            assert set(files.namelist()) == source.keys()
            for name, path in source.items():
                with files.open(name) as f:
                    assert file_digest(f, "sha256").hexdigest() == digest(path), name
        artifacts = [KIT]
        if not args.kit_only:
            for name, src in ((FILM, args.film), (PRINT, args.poster)):
                if not args.check:
                    shutil.copyfile(src, dest / name)
                audit(dest / name)
                assert digest(src) == digest(dest / name)
                artifacts.append(name)
            sums = ''.join(f'{digest(dest / name)}  {name}\n' for name in sorted(artifacts))
            if args.check:
                assert (out / SUMS).read_text() == sums
            else:
                (dest / SUMS).write_text(sums)
            artifacts.append(SUMS)
        if not args.check:
            for name in artifacts:
                (dest / name).replace(out / name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('scene', 'tile', 'score', 'mix', 'output'):
        parser.add_argument('--' + field, type=Path, required=True)
    parser.add_argument('--noto', type=Path, default=finish.NOTO)
    parser.add_argument('--film', type=Path)
    parser.add_argument('--poster', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--kit-only', action='store_true')
    args = parser.parse_args()
    if not args.kit_only and not (args.film and args.poster):
        parser.error('Provide both --film and --poster, or use --kit-only')
    release(args)
