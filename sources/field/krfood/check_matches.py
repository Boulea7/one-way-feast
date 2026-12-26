"""Audit KR assignments offline. With --snapshot also replay both directions."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from audit import HERE, ROOT, SEMAS, km, rows

HASHES = {
    'list': 'ffd0406adb65266fb08882cc00dfd72ec99293b8f848738f80d8dc10a696ea93',
    'mlist': 'd0f7f8da3191cae41b2691480ba8fc894d1f6e57a92f47a6c4db539d62828936',
    '23059KFC': 'f0cb4d4447e679a31a47659e1695eba02c16935194d67b96d4ba1540420f0929',
}
UNASSIGNED = {('kfc', code) for code in ('7235', '7167', '7047', '5933')} | {
    ('mcd', '0748'), ('mcd', '0755')}
LARGE = {'6552', '5990', '4949', '2830'}


def nearest(point, candidates):
    return min((round(km(point, other) * 1000, 6), key)
               for key, other in candidates.items() if point['brand'] == other['brand'])


def replay(folder, points, matches, assigned, conflicts):
    for file, digest in HASHES.items():
        assert sha256((folder / file).read_bytes()).hexdigest() == digest
    shops = {}
    for t in json.loads((folder / 'list').read_text())['rows']:
        key = ('kfc', str(t['store_index']))
        assert key not in shops and t['store_status'] == 'MS04'
        shops[key] = dict(brand='kfc', lat=t['store_latitude'], lon=t['store_longitude'])
        if key[1] == '3151':
            assert '12월 28일' in t['store_sales_time']
    for t in json.loads((folder / 'mlist').read_text())['resultObject']['list']:
        key = ('mcd', t['code'])
        assert key not in shops and t['status'] == ('T' if t['code'] == '0277' else 'Y')
        if t['status'] == 'T':
            assert '임시 영업 중단' in t['workTimeEtcKor']
        shops[key] = dict(brand='mcd', lat=t['lat'], lon=t['lng'])
    assert set(shops) == set(assigned) | UNASSIGNED
    permits = {}
    for item in (folder / '23059KFC').read_text().split('},{'):
        p = dict(re.findall(r'(\w+):"([^"]*)"', item))
        permits[p['MGTNO']] = p
    for r in conflicts.values():
        if r['permit_id']:
            p = permits[r['permit_id']]
            assert p['BPLCNM'] in r['reason'] and p['TRDSTATENM'] in r['reason']
            assert p['DCBYMD'] in r['reason'] and bool(p['DCBYMD']) == (r['decision'] != 'retain')
    reverse = {key: nearest(shop, points) for key, shop in shops.items()}
    for key, point in points.items():
        d, ref = nearest(point, shops)
        back, peer = reverse[ref]
        if key in matches:
            m = matches[key]
            assert (ref[1], peer) == (m['nearest_locator'], m['reverse_id']), key
            assert abs(d - float(m['nearest_m'])) <= .05001, key
            assert abs(back - float(m['reverse_m'])) <= .05001, key
        if ref in assigned and assigned[ref] == key:
            assert peer == key and (d <= 150 or ref[1] in LARGE), key
        elif peer == key and d <= 150:
            raise AssertionError(key)
    for ref, key in assigned.items():
        assert reverse[ref][1] == key and nearest(points[key], shops)[1] == ref
    print('Snapshot verified, both directions,', len(points), 'points and', len(shops), 'locators.')


def main(folder):
    points = {}
    for name in ('stores.csv', 'updates/extra.csv', 'records/extra.csv'):
        for r in rows(ROOT / 'data' / name):
            if r['country'] == 'KR':
                assert r['id'] not in points
                points[r['id']] = r
    assert Counter(r['brand'] for r in points.values()) == {'kfc': 240, 'mcd': 414}
    matches = {r['id']: r for r in rows(HERE / 'match.csv')}
    conflicts = {r['id']: r for r in rows(HERE / 'conflicts.csv')}
    assert set(matches) == set(points) and len(matches) == len(list(rows(HERE / 'match.csv')))
    assert len(conflicts) == len(list(rows(HERE / 'conflicts.csv')))
    assert set(conflicts) == {k for k, m in matches.items()
                              if m['evidence'] != 'locator' or float(m['nearest_m']) > 150}
    assigned = {}
    for r in rows(HERE / 'review.csv'):
        key = r['review_id']
        assert (key in matches) == (r['decision'] == 'move')
        if key in matches:
            assert matches[key]['locator_id'] == r['locator_id']
        else:
            assigned[r['brand'], r['locator_id']] = key
        points[key] = r
    semas = {r['semas_ids'].split('|')[0]: r for r in rows(SEMAS / 'kr.csv')}
    for key, m in matches.items():
        point = points[key]
        assert point['brand'] == m['brand'] == points[m['reverse_id']]['brand']
        dist, sid = nearest(point, semas)
        assert abs(dist - float(m['semas_m'])) <= .05001 and sid == m['nearest_semas'], key
        if m['locator_id']:
            ref = (m['brand'], m['locator_id'])
            assert ref not in assigned and ref not in UNASSIGNED
            assert m['locator_id'] == m['nearest_locator'] and key == m['reverse_id']
            assert m['nearest_m'] == m['reverse_m']
            if m['brand'] == 'mcd':
                assert point['ref'] == ref[1]
            assigned[ref] = key
        if key in conflicts:
            c = conflicts[key]
            assert c['decision'] == m['decision'] and c['evidence'] == m['evidence']
            assert c['reason'] and c['url'].startswith('https://')
            if c['same_as']:
                peer = c['same_as']
                assert m['decision'] == 'omit' and matches[peer]['decision'] != 'omit'
                assert matches[peer]['brand'] == m['brand'] and km(point, points[peer]) < .5
                assert m['nearest_semas'] == matches[peer]['nearest_semas']
        else:
            assert m['decision'] == 'retain' and m['locator_id']
    counts = Counter((m['brand'], m['decision']) for m in matches.values())
    assert counts == {('kfc','retain'): 191, ('kfc','hold'): 38, ('kfc','omit'): 11,
                      ('mcd','retain'): 408, ('mcd','hold'): 5, ('mcd','omit'): 1}
    assert Counter(b for b, code in assigned) == {'kfc': 277, 'mcd': 414}
    print(counts)
    if folder:
        replay(folder, points, matches, assigned, conflicts)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--snapshot', type=Path)
    main(cli.parse_args().snapshot)
