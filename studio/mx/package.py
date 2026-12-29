"""Package the independent Mexico scene, sources, measurements and music."""
from argparse import ArgumentParser
import csv
import json
from hashlib import file_digest
from pathlib import Path
import sys
import tempfile
import zipfile

import finish
import survey

ROOT = Path(__file__).resolve().parents[2]
STUDIO = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from package_release import audit, bundle, digest

KIT = 'one-way-feast-mexico-studio.zip'


def excerpt(dest):
    """Preserve the three route stops at release and the original DENUE comparison."""
    wanted = (*survey.M, 'add-9a83db287d504')
    with (ROOT/'data/fieldcheck/stops.csv').open(encoding='utf-8-sig', newline='') as fp:
        rows = {r['id']: r for r in csv.DictReader(fp) if r['id'] in wanted}
    assert len(rows)==len(wanted)
    with dest.open('w', encoding='utf-8', newline='') as fp:
        writer=csv.DictWriter(fp, ('id','brand','country','city','address','lat','lon','both_seq','sources','ref','precision','url'),
                              extrasaction='ignore',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows[key] for key in wanted)


def members(args, tmp):
    notice = (ROOT / 'web/src/type/OFL.txt').read_text()
    noto = tmp / 'NotoSansSC-OFL.txt'
    noto.write_text("Noto Sans SC\n" + notice.split('Feast Wordmark (modified subset of Noto Sans SC)\n', 1)[1])
    finish.register(args.noto)
    raw = json.loads(survey.BOOK.read_text())
    survey.check(raw, current=True)
    assert survey.build(args.streets)==raw
    stops = tmp / 'stops.csv'
    excerpt(stops)
    files = {
        'Una-o-dos.blend': args.scene,
        'audio/original.wav': args.score,
        'audio/mezcla.wav': args.mix,
        'NOTICE.txt': ROOT / 'NOTICE.txt',
        'README.md': STUDIO / 'README.md',
        'fonts/NotoSansSC.ttf': args.noto,
        'fonts/NotoSansSC-OFL.txt': noto,
        'docs/mx.vtt': ROOT / 'docs/mx.vtt',
        'docs/mx.en.vtt': ROOT / 'docs/mx.en.vtt',
        'docs/mx.es.vtt': ROOT / 'docs/mx.es.vtt',
        'data/fieldcheck/stops.csv': stops,
        'sources/field/dec_mexico/map/0.json': args.streets,
        'studio/food/miniatures.blend': ROOT / 'studio/food/miniatures.blend',
    }
    for name in ('observations.csv','review.csv','map/0.ql','map/atlas.json'):
        files['sources/field/dec_mexico/' + name] = survey.STUDY / name
    for src in (finish.SANS, finish.TALL, finish.MONO):
        files['fonts/' + src.name] = src
        files['fonts/' + src.parents[1].name + '-LICENSE.txt'] = src.parents[1] / 'LICENSE'
    for name in ('build.py','calle.py','counter.py','craft.py','mercado.py','paints.py',
                 'prepare.py','relief.py','survey.py','survey.json', 'inspect_scene.py', 'render.py',
                 'finish.py', 'web.py', 'mix.py', 'verify.py', 'requirements.txt'):
        files['studio/mx/' + name] = STUDIO / name
    sums = tmp / 'members.txt'
    sums.write_text(''.join(f'{digest(path)}  {name}\n' for name, path in sorted(files.items())))
    files['SHA256SUMS'] = sums
    return files


def package(args):
    args.output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.output) as td:
        tmp = Path(td)
        source = members(args, tmp)
        dest = (args.output if args.check else tmp) / KIT
        if not args.check:
            bundle(dest, source)
        audit(dest)
        with zipfile.ZipFile(dest) as files:
            assert sorted(files.namelist()) == sorted(source)
            for name, path in source.items():
                with files.open(name) as f:
                    assert file_digest(f, 'sha256').hexdigest() == digest(path), name
        if not args.check:
            dest.replace(args.output / KIT)
        print(digest(args.output / KIT), KIT)


if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    for item in ('scene', 'streets', 'score', 'mix', 'output'):
        ap.add_argument('--' + item, type=Path, required=True)
    ap.add_argument('--noto', type=Path, default=finish.NOTO)
    ap.add_argument('--check', action='store_true')
    package(ap.parse_args())
