"""Extract restaurant candidates from the pinned AllThePlaces weekly archive."""

import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path
import re
from zipfile import ZipFile

SHA256 = 'afab4e17b73d5de0ad74d741aa469aebafdee6809c77a4f954a7cadbda0e3c59'
COLUMNS = 'source source_id brand lat lon country region city address name confidence updated ref'.split()
BRANDS = {'Q38076': 'mcd', 'Q12061542': 'mcd', 'Q524757': 'kfc'}
SPIDER = re.compile(r'^(?:mcdonalds|kfc)(?:_|$)')
COUNTER = re.compile(r'\b(?:CDP|quiosque|cold kiosk|centro de postres|dessert|mccaf[eé])\b', re.I)
# In this pinned US franchise file, only these refs lack a KFC USA match
# within 200 m or at the same ZIP + first street number, including closed rows.
KBP_EXTRA = {'42-KFC', '71-KFC', '105-KFC', '375-KFC', '395-KFC', '445-KFC', '538-KFC'}
CLOSED = re.compile(r'\b(?:temporarily closed|permanently closed|closed permanently|coming soon|opening soon|fechad[ao]|cerrad[ao])\b|休業中|閉店|已歇業|已歇业', re.I)


NON_STORE = re.compile(r'\b(?:test|testing|uat|(?:mc)?delivery kitchen|dark kitchen|delivery only|lab\d*|lab_\w+|TCPos)\b', re.I)
BAD_POSITIONS = {
    # Locations outside the declared market or shared by unrelated test stores.
    'mcdonalds_fr': {(-0.31737328745364835, 43.75843798598265)},
    'mcdonalds_gt': {(5.0073, -89.6639), (15.035625, 91.1269)},
    'kfc_za': {(34.01686267, 24.88576245), (-18.5714, 34.1354)},
    'kfc_th': {(18.550816, 97.667471), (9.19605, 98.27775), (9.246203550460185, 98.35083969919964)},
    'kfc_nz': {(-36.780665599381365, 174.9956728242761)},
}


def clean(value):
    text = ' '.join(str(value or '').split())
    return re.sub(r'\S+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', '', text).strip()


def read_features(stream, full):
    # ATP emits one feature per line. Interrupted spiders may omit the collection
    # footer, so validate each complete feature independently.
    start = stream.readline()
    if not start:
        return
    head = json.loads(start.split(b'"features":')[0].rstrip(b' ,') + b'}')
    date = head.get('dataset_attributes', {}).get('spider:collection_time', '')[:10]
    for line in stream:
        if not full and not any(token in line for token in (b'Q38076', b'Q524757', b'Q12061542')):
            continue
        raw = line.strip().rstrip(b',')
        if raw.startswith(b'{'):
            yield date, json.loads(raw)


def extract(feature, spider, date, excluded):
    props = feature['properties']
    brand = BRANDS.get(props.get('brand:wikidata'))
    if props.get('brand:wikidata') == 'Q3114287':
        excluded['McCafé'] += 1
        return
    if not brand or props.get('amenity') not in (None, 'fast_food', 'restaurant') or props.get('shop'):
        excluded['other'] += 1
        return
    geom = feature.get('geometry') or {}
    lat = lon = ''
    if geom.get('type') == 'Point':
        lon, lat = geom['coordinates'][:2]
        if not (-90 < lat < 90 and -180 <= lon <= 180 and (lat or lon)):
            excluded['invalid coordinates'] += 1
            return
    ref = clean(props.get('ref'))
    if spider == 'kbp_foods_us' and ref not in KBP_EXTRA:
        excluded['franchise overlap'] += 1
        return
    title = clean(props.get('name')) or clean(props.get('brand'))
    branch = clean(props.get('branch'))
    if branch.casefold().startswith(title.casefold() + ' '):
        title = branch
    elif branch and branch.casefold() not in title.casefold():
        title = clean(f'{title} · {branch}')
    if spider == 'mcdonalds_latin_america' and (
        re.search(r'^CDP-|-(?:DC|CK)(?:[-.0-9]|$)', ref, re.I) or COUNTER.search(title)
    ):
        excluded['satellite counter'] += 1
        return
    if NON_STORE.search(title) or (lat, lon) in BAD_POSITIONS.get(spider, ()):
        excluded['non-store or placeholder coordinates'] += 1
        return
    if CLOSED.search(title) or props.get('opening_hours') in ('closed', 'off', 'Mo-Su closed', 'Mo-Su off') or props.get('disused') == 'yes':
        excluded['closed'] += 1
        return
    address = (
        props.get('addr:street_address') or props.get('@addr:street_address')
        or ' '.join(clean(props.get(k)) for k in ['addr:housenumber', 'addr:street', 'addr:unit']).strip()
        or props.get('addr:full')
    )
    country = clean(props.get('addr:country')).upper()
    if not re.fullmatch('[A-Z]{2}', country):
        country = ''
    # The ref field can be a URL or a text slug instead of a store code.
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,31}', ref):
        ref = ''
    return ('atp', feature['id'], brand, lat, lon, country, clean(props.get('addr:state')),
            clean(props.get('addr:city')), clean(address), title, '', date, ref)


def save(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(COLUMNS)
        writer.writerows(sorted(records))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--scan-all', action='store_true', help='Also inspect all other spiders for brand Wikidata IDs.')
    cli.add_argument('--prior', type=Path, help='Directory produced by recover.py')
    cli.add_argument('--unlocated', type=Path, help='Optional, separate file of listings without coordinates')
    args = cli.parse_args()
    with args.archive.open('rb') as file:
        if file_digest(file, 'sha256').hexdigest() != SHA256:
            cli.error('Use the exact archive listed in the README.')
    rows = {}
    excluded = Counter()
    spiders = Counter()
    seen = set()
    unlocated = []

    def ingest(stream, spider, full):
        for date, feature in read_features(stream, full):
            # A newer closure must also block an older record from returning.
            if feature['id'] in seen:
                excluded['previously observed ATP id'] += 1
                continue
            seen.add(feature['id'])
            row = extract(feature, spider, date, excluded)
            if not row:
                continue
            if row[3] == '':
                unlocated.append(row)
                continue
            rows[row[1]] = row
            spiders[spider] += 1

    with ZipFile(args.archive) as archive:
        for item in sorted(archive.namelist()):
            if not item.startswith('output/') or not item.endswith('.geojson'):
                continue
            spider = Path(item).stem
            full = bool(SPIDER.match(spider)) or spider == 'kbp_foods_us'
            if not full and not args.scan_all:
                continue
            with archive.open(item) as stream:
                ingest(stream, spider, full)
    if args.prior:
        manifest = Path(__file__).with_name('members.txt')
        for line in manifest.read_text().splitlines():
            run, spider, size, checksum = line.split()
            path = args.prior / run / f'{spider}.geojson'
            with path.open('rb') as stream:
                if path.stat().st_size != int(size) or file_digest(stream, 'sha256').hexdigest() != checksum:
                    cli.error(f'Invalid archive member: {path}')
                stream.seek(0)
                ingest(stream, spider, True)
    save(args.output, rows.values())
    if args.unlocated:
        save(args.unlocated, unlocated)
    print('Unlocated', Counter(row[2] for row in unlocated))
    print('Kept', Counter(row[2] for row in rows.values()))
    print('Spiders', dict(spiders))
    print('Excluded', dict(excluded))


if __name__ == '__main__':
    main()
