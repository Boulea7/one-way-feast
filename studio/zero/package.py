"""Build the Zero metres project archive, compare it or verify an extracted kit."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote, unquote, urlsplit, urlunsplit
from zipfile import ZipFile

import prepare

ROOT = prepare.ROOT
HERE = Path(__file__).resolve().parent
KIT = 'one-way-feast-zero-studio.zip'
PAIRS = 'web/src/pair-records.json'
PINNED = {
    'Zero-metres.blend': '956ce3bfff2f35ee2cd45db76b6c70c1112e500b65080f57af6a06deeaca4352',
    'audio/original.wav': '993597793a69b3c504a955657a1c149459756a985ddbdfc0977f453895fdbefa',
    'audio/mix.wav': 'cacc0524cdadb47b88b3667b424bed91d24369249f148607c4589cd3ceb128bb',
    'fonts/NotoSansSC.ttf': 'a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da',
}
SCRIPTS = ('bench', 'build', 'figures', 'finish', 'inspect_scene', 'keys', 'mix',
           'package', 'prepare', 'render', 'shops', 'supper', 'tower', 'verify', 'web')
CAPTIONS = ('docs/zero.vtt', 'docs/zero.en.vtt', 'docs/zero.th.vtt')


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def research():
    """Keep line numbers meaningful by shipping the cited tables intact."""
    pairs = json.loads((ROOT / PAIRS).read_text(encoding='utf-8'))
    sources = {}
    brands = Counter()
    ids = set()
    points = set()
    for pair in pairs:
        brands[tuple(sorted(s['brand'] for s in pair['stops']))] += 1
        points.add((pair['lat'], pair['lon']))
        for stop in pair['stops']:
            ids.add(stop['id'])
            name = stop['file']
            if not re.fullmatch(r'(sources|data)/[A-Za-z0-9_/]+\.(csv|md)', name):
                raise ValueError(f'Unexpected citation: {name}')
            if name not in sources:
                sources[name] = (ROOT / name).read_text(encoding='utf-8-sig').splitlines()
            number = stop['line']
            if not 1 <= number <= len(sources[name]):
                raise ValueError(f'Absent line: {name} {number}')
            line = sources[name][number - 1]
            if not any(key and key in line for key in [stop['id'], stop.get('key')]):
                raise ValueError(f'Stale citation: {name} {number}')
    if len(ids) != 98 or len(points) != 49 or brands != {('kfc', 'mcd'): 48, ('mcd', 'mcd'): 1}:
        raise ValueError('Expected 49 distinct pairs with 98 unique restaurant IDs')
    return set(sources)


def common():
    return {PAIRS, *research(), *CAPTIONS, 'report/zero.jpg', 'NOTICE.txt',
            'studio/mx/craft.py', 'studio/mx/finish.py', 'tools/package_release.py',
            *('studio/zero/' + name + '.py' for name in SCRIPTS)}


def font_licence(face):
    return 'fonts/' + Path(prepare.FONTS[face]).parents[1].name + '-LICENSE.txt'


def expected():
    return {*common(), *PINNED, 'requirements.txt', 'README.md', 'fonts/NotoSansSC-OFL.txt',
            *('fonts/' + Path(name).name for name in prepare.FONTS.values()),
            *(font_licence(face) for face in prepare.FONTS)}


def check_media(files):
    for name, checksum in PINNED.items():
        if digest(files[name]) != checksum:
            raise ValueError(f'Wrong release master: {name}')
    if '](report/zero.jpg)' not in files['README.md'].read_text(encoding='utf-8'):
        raise ValueError('Packaged poster must be viewable offline')
    timings = [[line for line in files[name].read_text(encoding='utf-8').splitlines()
                if ' --> ' in line] for name in CAPTIONS]
    if len(timings[0]) != 11 or any(t != timings[0] for t in timings[1:]):
        raise ValueError('Subtitle tracks do not match')


def verify():
    """Only Python's standard library is needed to verify an unpacked project."""
    hashes = {}
    for line in (ROOT / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        checksum, name = line.split('  ', 1)
        if name in hashes:
            raise ValueError(f'Duplicate entry: {name}')
        hashes[name] = checksum
    missing = expected() ^ set(hashes)
    if missing:
        raise ValueError(f'Incorrect manifest: {sorted(missing)}')
    files = {name: ROOT / name for name in hashes}
    for name, path in files.items():
        if not path.resolve().is_relative_to(ROOT) or path.is_symlink() or digest(path) != hashes[name]:
            raise ValueError(f'Invalid file: {name}')
    check_media(files)
    print(f'{len(files)} files checked, 49 pairs, 98 IDs, 3 subtitle tracks')


def guide_links(files, tmp):
    """Keep the kit self-contained for reconstruction. Pin optional reading by edition."""
    def rewrite(match):
        url = urlsplit(match[1])
        if url.scheme or url.netloc or not url.path:
            return match[0]
        target = (source.parent / unquote(url.path)).resolve(strict=True)
        name = target.relative_to(ROOT).as_posix()
        if name in files:
            return match[0]
        view = 'tree' if target.is_dir() else 'blob'
        path = f'/Boulea7/one-way-feast/{view}/v1.9.0/{quote(name)}'
        return '](' + urlunsplit(('https', 'github.com', path, url.query, url.fragment))

    for key in sorted(files):
        if key.startswith(('data/', 'sources/')) and key.endswith('.md'):
            source = files[key]
            text = source.read_text(encoding='utf-8')
            fixed = re.sub(r'\]\(([^)\n ]+)', rewrite, text)
            if fixed.count('\n') != text.count('\n'):
                raise ValueError('Changed reference line numbers in ' + key)
            page = tmp / key
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(fixed, encoding='utf-8')
            files[key] = page


def members(args, tmp):
    from mx.finish import NOTO

    files = {name: ROOT / name for name in common()}
    local = (ROOT / 'fonts/NotoSansSC-OFL.txt').is_file()
    files.update({
        'Zero-metres.blend': args.scene,
        'audio/original.wav': args.score,
        'audio/mix.wav': args.mix,
        'README.md': (ROOT if local else HERE) / 'README.md',
        'fonts/NotoSansSC.ttf': args.noto or NOTO,
    })
    if local:
        files['fonts/NotoSansSC-OFL.txt'] = ROOT / 'fonts/NotoSansSC-OFL.txt'
        files['requirements.txt'] = ROOT / 'requirements.txt'
    else:
        guide_links(files, tmp)
        # The README moves two directory levels up in the standalone archive.
        readme = tmp / 'README.md'
        readme.write_text((HERE / 'README.md').read_text(encoding='utf-8').replace(
            '](../../report/zero.jpg)', '](report/zero.jpg)'), encoding='utf-8')
        files['README.md'] = readme
        notice = (ROOT / 'web/src/type/OFL.txt').read_text(encoding='utf-8')
        ofl = tmp / 'NotoSansSC-OFL.txt'
        ofl.write_text('Noto Sans SC\n' + notice.split(
            'Feast Wordmark (modified subset of Noto Sans SC)\n', 1)[1], encoding='utf-8')
        files['fonts/NotoSansSC-OFL.txt'] = ofl
        deps = (HERE.parent / 'mx/requirements.txt').read_text().splitlines()
        req = tmp / 'requirements.txt'
        req.write_text(''.join(line + '\n' for line in deps if not line.startswith('shapely==')))
        files['requirements.txt'] = req
    for face, path in prepare.fonts():
        prepare.typeface(face, path)
        files['fonts/' + path.name] = path
        lic = font_licence(face)
        files[lic] = ROOT / lic if local else path.parents[1] / 'LICENSE'
    if set(files) != expected():
        raise ValueError('Unexpected bundle contents')
    check_media(files)
    sums = tmp / 'SHA256SUMS'
    sums.write_text(''.join(f'{digest(path)}  {name}\n' for name, path in sorted(files.items())),
                    encoding='utf-8', newline='\n')
    files['SHA256SUMS'] = sums
    return files


def package(args):
    sys.path[:0] = [str(ROOT / 'studio'), str(ROOT / 'tools')]
    from package_release import audit, bundle

    args.output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=args.output) as td:
        tmp = Path(td)
        source = members(args, tmp)
        archive = (args.output if args.check else tmp) / KIT
        if not args.check:
            bundle(archive, source)
        audit(archive)
        with ZipFile(archive) as fs:
            if sorted(fs.namelist()) != sorted(source):
                raise ValueError('Archive file list mismatch')
            for name, path in source.items():
                with fs.open(name) as fp:
                    if file_digest(fp, 'sha256').hexdigest() != digest(path):
                        raise ValueError(f'Archive mismatch: {name}')
        if not args.check:
            archive.replace(args.output / KIT)
        print(digest(args.output / KIT), KIT)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('scene', 'score', 'mix', 'output', 'noto'):
        cli.add_argument('--' + name, type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Compare the ZIP to source files')
    mode.add_argument('--verify', action='store_true', help='Check the extracted kit')
    args = cli.parse_args()
    if args.verify:
        verify()
    elif all((args.scene, args.score, args.mix, args.output)):
        package(args)
    else:
        cli.error('Supply --scene, --score, --mix, --output, or run --verify in the extracted kit')
