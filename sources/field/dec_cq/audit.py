"""Reconcile two districts' food permits. No automatic route changes."""
import argparse
import csv
import io
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from publications import PREFIX, SECTION, SITE, collect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = 'page row permit business address scope issued until'.split()
# Link a route ID only if the street number also matches. Other sites remain unresolved.
ROUTE = {
    '重庆上海城餐厅': ('南坪西路58号', 'add-5f0ebebf65317'),
    '民权路餐厅': ('民权路1号', 'k-34c47ff00ca83'),
}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def table(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def review(pages, results):
    keys = {Path(r['url']).stem: r for r in pages}
    assert len(keys) == len(pages) == 76
    assert Counter((r['district'], r['kind']) for r in pages) == {
        ('naq', 'food'): 27, ('yzq', 'food'): 40, ('yzq', 'combined'): 9}
    total, modes = Counter(), Counter()
    for r in pages:
        zone, pub = r['district'], date.fromisoformat(r['published'])
        assert pub.year == 2026 and r['url'].startswith(SITE + zone + SECTION)
        assert re.fullmatch(r'[a-f0-9]{64}', r['page_sha256'])
        h, x = int(r['html_rows']), int(r['xlsx_rows'])
        assert (h or x) and (not h or not x or h == x)
        assert (bool(r['attachment']) == bool(r['xlsx_sha256']) == bool(x))
        if x:
            assert re.fullmatch(r'[a-f0-9]{64}', r['xlsx_sha256'])
            assert r['attachment'].startswith(r['url'].rsplit('/', 1)[0] + '/W0')
        modes[bool(h), bool(x)] += 1
        total[zone] += max(h, x)
    assert total == {'naq': 43, 'yzq': 6252}
    assert modes == {(True, True): 65, (True, False): 1, (False, True): 10}
    assert Counter(q['page'] for q in results) == Counter({k: int(v['hits']) for k, v in keys.items()})
    assert len({(q['page'], q['row']) for q in results}) == len(results) == 22

    directory = {r['id']: r for r in read(ROOT / 'sources/regional/cn-kfc.csv')
                 if r['region_zh'] == '重庆' and r['decision'] == 'restaurant_name'}
    stations = {r['id']: r for r in read(ROOT / 'data/fieldcheck/stops.csv') if r['brand'] == 'kfc'}
    shanghai = [r for r in read(HERE.parent / 'dec_china/review.csv')
                if r['decision'] == 'add' and r['url'].endswith('kfc-CHQ370')]
    assert len(shanghai) == 1
    seen, linked, evidence = {}, {}, []
    for q in sorted(results, key=lambda q: (q['issued'], q['page'], int(q['row']))):
        source = keys[q['page']]
        pub, license_id = source['published'], q['permit']
        assert re.fullmatch('JY2[0-9]{13}', license_id)
        assert date.fromisoformat(q['issued']) <= date.fromisoformat(pub)
        branch = q['business'].removeprefix(PREFIX)
        hint, stop, name_id, basis = '', '', '', ''
        if '连锁企业总部' in q['scope'] or '餐饮服务连锁管理' in q['scope']:
            kind = 'management'
        elif '肯悦咖啡' in branch:
            kind = 'coffee'
        elif '肯律轻食' in branch:
            kind = 'light_meals'
        else:
            assert q['business'].startswith(PREFIX) and branch.endswith('餐厅')
            kind = 'restaurant'
            if license_id in seen:
                assert seen[license_id]['business'] == q['business']
                assert seen[license_id]['address'] == q['address']
                kind = 'same_permit'
            if branch in ROUTE:
                street, stop = ROUTE[branch]
                assert street in q['address'] and street in stations[stop]['address']
            matches = [k for k, v in directory.items() if v['name'] == branch]
            if len(matches) == 1:
                name_id, basis = matches[0], 'exact_name'
            if branch == '重庆上海城餐厅':
                assert '上海城' in directory['CHQ370']['name']
                assert '南坪西路58号' in shanghai[0]['address']
                assert '上海城' in stations[stop]['name']
                name_id, basis = 'CHQ370', 'prior_address'
            if date.fromisoformat(q['until']) < date.fromisoformat(q['issued']):
                hint = 'inverted_dates'
            elif q['until'] < '2026-12-27':
                hint = 'printed_end_passed'
            if name_id:
                assert name_id not in linked
                linked[name_id] = dict(branch=branch, day=pub, row=int(q['row']), url=source['url'],
                                       permit=license_id, basis=basis, warning=hint)
        seen[license_id] = q
        evidence.append(dict(**q, category=kind, directory=name_id, link_basis=basis,
                             address_match=stop, caution=hint))
    assert len(seen) == 21 and set(linked) == {'CHQ352', 'CHQ351', 'CHQ049', 'CHQ370'}
    assert Counter(q['category'] for q in evidence) == dict(restaurant=10, same_permit=1,
                                                            management=2, coffee=7, light_meals=2)
    assert {q['address_match']: q['caution'] for q in evidence if q['address_match']} == {
        'add-5f0ebebf65317': 'inverted_dates', 'k-34c47ff00ca83': 'printed_end_passed'}
    return {'register.csv': table(pages), 'evidence.csv': table(evidence),
            'lookup.json': json.dumps(linked, ensure_ascii=False, indent=2, sort_keys=True) + '\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pages', type=Path, help='Local copy of the 22 indexes, 76 notices and 75 XLSX files')
    parser.add_argument('--write', action='store_true', help='Rebuild all three tables from original sources')
    args = parser.parse_args()
    if args.pages:
        pages, results = collect(args.pages)
    else:
        if args.write:
            parser.error('--write requires --pages')
        pages = list(read(HERE / 'register.csv'))
        results = [{k: row[k] for k in RAW} for row in read(HERE / 'evidence.csv')]
    for filename, value in review(pages, results).items():
        path = HERE / filename
        if args.write:
            path.write_bytes(value.encode())
        assert path.read_bytes() == value.encode(), filename
    print('Chongqing | 76 notices, 6,295 rows, 22 hits, 21 permit IDs, 10 restaurant leads, '
          '2 address overlaps, 4 directory links, no additions')


if __name__ == '__main__':
    main()
