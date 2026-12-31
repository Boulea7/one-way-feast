"""Materialize the three Blender typefaces from the licensed WOFF2 sources."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FONTS = {
    'display': '@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2',
    'sign': '@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2',
    'ticket': '@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2',
}
# A scene rebuild needs exactly the lettering used in the master.
HASHES = {
    'display': '22b67e0966ecdf71c843936644e760c4570c17f91c9673f427b983c87bc255bc',
    'sign': '1adaa98ab8522a658e03002a27553b69b305cc48cfcd31a686461bab66beb5c5',
    'ticket': 'daa73db8e6f985829ecdd77b1c3af464d3d1e45ffa9053e28487dffa57be53d5',
}


def fonts():
    for face, name in FONTS.items():
        local = ROOT / 'fonts' / Path(name).name
        yield face, local if local.is_file() else ROOT / 'web/node_modules' / name


def typeface(face, path):
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    with TTFont(path, recalcTimestamp=False) as font:
        font.flavor = None
        if 'fvar' in font:
            instantiateVariableFont(font, {'wght': 920}, inplace=True)
        # Preserve the source build timestamp (seconds from the OpenType epoch).
        font['head'].modified = 3881405905
        target = BytesIO()
        font.save(target)
    data = target.getvalue()
    if sha256(data).hexdigest() != HASHES[face]:
        raise ValueError(f'Unexpected {face} lettering. Check the WOFF2 and pinned fonttools version.')
    return data


def prepare(output):
    assets = {face: typeface(face, path) for face, path in fonts()}
    output.mkdir(parents=True, exist_ok=True)
    for face, data in assets.items():
        dest = output / (face + '.ttf')
        dest.write_bytes(data)
        print(HASHES[face], dest)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    prepare(cli.parse_args().output)
