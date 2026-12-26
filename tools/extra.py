"""Rebuild reviewed additions without rewriting the film snapshot."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.verify import rows, distance, expect

SRC = ROOT / 'sources'
BASE = ROOT / 'data'
DEST = BASE / 'updates'
FIELDS = 'id brand lat lon country city address name source source_id basis evidence url'.split()


def uk():
    review, = [r for r in rows(SRC / 'fsa/review.csv') if r['decision'] == 'missing' and r['confidence'] == 'high']
    expect(review['fhrsid'] == '1843627' and review['status'] == 'open', 'British review changed')
    fsa, = [r for r in rows(SRC / 'fsa/uk.csv') if r['fhrsid'] == review['fhrsid']]
    key = '5f33404ab7a7675fb434872f'
    fsq, = [r for r in rows(BASE / 'inputs/world.csv.gz') if r['source']=='fsq' and r['source_id']==key]
    expect(fsq['brand'] == fsa['brand'] == 'mcd' and fsq['country'] == 'GB'
           and distance(fsa, fsq) < .025, 'Scottish point changed')
    # Prefer the independent POI to the shared postal centroid.
    return {**{k: fsq[k] for k in 'brand lat lon country city address name source source_id'.split()},
            'basis': 'FSA '+review['fhrsid'], 'evidence': '同址品牌目录与卫生登记，取 Foursquare 商铺坐标',
            'url': review['url']}


def south_korea():
    index = {r['semas_ids']: r for r in rows(SRC / 'semas/kr.csv')}
    for r in rows(SRC / 'semas/review.csv'):
        if r['decision'] != 'propose':
            continue
        key = r['semas_ids']
        point = index[key]
        expect(all(point[k] == r[k] for k in ('brand','lat','lon'))
               and float(r['meters']) > 5000 and r['evidence_url'].startswith('https://'),
               'Korean review changed')
        region, district = r['address'].split()[:2]
        city = region if region.endswith(('광역시', '특별시')) else district
        yield {**{k: r[k] for k in 'brand lat lon name address'.split()}, 'country': 'KR', 'city': city,
               'source': 'semas', 'source_id': key, 'basis': 'SEMAS · 招聘 '+r['evidence_date'][:7],
               'evidence': r['note'], 'url': r['evidence_url']}


def japan():
    point, = list(rows(SRC/'jp/additions.csv'))
    expect(point['ref']=='27852' and point['precision']=='block'
           and point['country']=='JP' and point['brand']=='mcd', 'Osaka review changed')
    return {**{k:point[k] for k in 'brand lat lon country city address name url'.split()},
            'source':'mlit', 'source_id':'27127-錦町-3', 'basis':'MLIT · 27852',
            'evidence':'品牌页面列出新址，坐标为街区代表点，非入口'}


def brazil():
    archived = {s['id']:s for s in rows(BASE/'review.csv.gz')}
    for r in rows(SRC / 'br/review.csv'):
        if r['decision'] != 'propose':
            continue
        old = archived[r['review_id']]
        expect(r['country']=='BR' and r['inside']=='1' and float(r['nearest_km'])>2
               and r['source'] in ('fsq','overture') and r['url'].startswith('https://')
               and all(r[k]==old[k] for k in ('brand','country','lat','lon')),
               'Brazil review changed')
        yield {**{k:r[k] for k in 'brand lat lon country city address name source source_id url'.split()},
               'basis':'巴西商场目录','evidence':r['note'].rstrip('。')}


def materialize():
    master = list(rows(BASE / 'stores.csv'))
    ids = {s['id'] for s in master}
    for s in [uk(), japan(), *south_korea(), *brazil()]:
        key = '/'.join(s[k] for k in ('brand','source','source_id'))
        s['id'] = 'add-' + hashlib.sha256(key.encode()).hexdigest()[:13]
        limit = .50 if s['source']=='mlit' else 1.
        expect(s['id'] not in ids and min(distance(s,t) for t in master if s['brand']==t['brand'])>limit,
               'Nearby or repeated entry at '+s['name'])
        master.append(s)
        ids.add(s['id'])
        yield s


def csv_bytes(header, table):
    result = io.StringIO(newline='')
    writer = csv.DictWriter(result, header, lineterminator='\n')
    writer.writeheader()
    writer.writerows(table)
    return result.getvalue().encode('utf-8')


def deliver(path, data, write):
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    else:
        expect(path.read_bytes() == data, 'Stale file '+path.name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    extra = list(materialize())
    deliver(DEST / 'extra.csv', csv_bytes(FIELDS,extra), args.write)
    print(f'{len(extra)} reviewed additions. No change to the base snapshot.')
