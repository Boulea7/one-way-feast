"""Offline checks for the Korean review. Optionally verify the full September SEMAS ZIP."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SEMAS = ROOT / 'sources/semas'
sys.path.insert(0, str(ROOT))
from sources.field.peers import review_files


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def km(a, b):
    p, q, x, y = map(math.radians, map(float, (a['lat'], b['lat'], a['lon'], b['lon'])))
    return 12742.0176 * math.asin(math.sqrt(
        math.sin((p-q)/2)**2 + math.cos(p)*math.cos(q)*math.sin((x-y)/2)**2))


def original(path, anchors, far):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    assert digest.hexdigest() == json.loads((SEMAS / 'source.json').read_text())['sha256']
    addresses = {r['semas_id']: r['address'] for r in far}
    pending = set(anchors)
    with ZipFile(path) as archive:
        for file in archive.namelist():
            if file.endswith('.csv'):
                with io.TextIOWrapper(archive.open(file), encoding='utf-8-sig') as stream:
                    for r in csv.reader(stream):
                        key = r[0]
                        if key in addresses:
                            assert addresses.pop(key) == r[31], key
                        if key in pending:
                            pending.remove(key)
                            a = anchors[key]
                            assert [r[29], r[24], r[31], r[38], r[37]] == [
                                a[k] for k in ('building_id', 'lot', 'address', 'lat', 'lon')], key
    assert not pending and not addresses


def main(archive):
    old = {}
    for file in ('stores.csv', 'updates/extra.csv', 'records/extra.csv'):
        for row in rows(ROOT / 'data' / file):
            assert row['id'] not in old
            old[row['id']] = row
    assert len(old) == 66203
    area = [q for q in old.values() if 32 < float(q['lat']) < 40 and 123 < float(q['lon']) < 133]
    changes = list(rows(HERE / 'review.csv'))
    anchors = {a['source_id']: a for a in rows(HERE / 'anchors.csv')}
    by_ref = {r['review_id']: r for r in changes}
    assert len(anchors) == len(changes) == len(by_ref) == 96
    assert set(anchors) == {r['source_id'] for r in changes}
    assert len({(r['brand'], r['locator_id']) for r in changes}) == len(changes)
    assert len({a['building_id'] for a in anchors.values()}) == len(changes)
    assert not set(anchors).intersection(q.get('source_id') for q in old.values())
    branded = {sid: r for r in rows(SEMAS / 'kr.csv') for sid in r['semas_ids'].split('|')}
    for r in changes:
        key = r['source_id']
        a = anchors[key]
        assert all(a[f] == r[f] for f in ['address', 'lat', 'lon'])
        assert (a['match'] == 'brand') == (key in branded)
        if key in branded:
            assert km(r, branded[key]) < 1e-8 and branded[key]['brand'] == r['brand']
        assert r['country'] == 'KR' and r['source'] == 'semas' and r['precision'] == 'building'
        assert r['locator_id'].isdigit() and r['locator_id'] in r['basis']
        d, peer = min((km(r, q), q['id']) for q in area if r['brand'] == q['brand'])
        assert peer == r['nearest_id'] and abs(d - float(r['nearest_km'])) < 1e-6
        if r['decision'] == 'move':
            assert peer == r['review_id']
        else:
            assert r['decision'] == 'propose' and d > .68
            assert not any(q['brand'] == r['brand'] and ''.join(
                r['address'].split()[-2:]) in q['address'].replace(' ', '') for q in area)
        assert all(km(r, q) > .74 for q in changes if q != r and q['brand'] == r['brand'])
    far = list(rows(HERE / 'far.csv'))
    expected = {r['semas_ids'].split('|')[0] for r in rows(SEMAS / 'review.csv')}
    assert {r['semas_id'] for r in far} == expected and len(far) == len(expected) == 102
    for r in far:
        ref = r['ref']
        if r['decision'] == 'review':
            assert by_ref[ref]['brand'] == r['brand'] and km(by_ref[ref], branded[r['semas_id']]) < .02
        elif r['decision'] == 'existing':
            assert old[ref]['brand'] == r['brand'] and old[ref]['address'].endswith(
                ' '.join(r['address'].split()[-2:]))
        else:
            assert r['decision'] == 'hold' and not ref
    for path in review_files():
        if path.parent != HERE:
            for r in rows(path):
                if r.get('country') == 'KR' and r.get('decision') in ('propose', 'move', 'mall_building'):
                    assert not any(q['brand'] == r['brand'] and km(q, r) < .15 for q in changes), path
    if archive:
        original(archive, anchors, far)
    print(Counter((r['brand'], r['decision']) for r in changes))
    print(Counter(r['decision'] for r in far))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', type=Path)
    main(parser.parse_args().zip)
