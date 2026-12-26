"""From repo root: python -B path/to/audit.py [--v3 DIR] [--cache DIR] [--coord]."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from shapely import Point, from_wkt
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.cwd()))
from sources.field.chinam.audit import CAMPAIGN, digest, notices, public, table
from sources.cnroad.audit import accepted_name_hashes, check, km, local, point, read, xyz
from tools import revised_points as rp

HASH = {
    'add.csv': '126b12e680c08fb3e48b19ed0c22b0b15019a91d58d6ab5c0b221e72e2362eda',
    'evidence.csv': 'a988b1786bb6acd7810aab9396eb64ea983297dc09b0c90da235656ed79848ef',
    'geometry.csv': '2eb1baf46ebc5aa3ed215fee9b5406aea3c2603e303d6f55517640018c9c269b',
    'nearby.csv': '3c694d9bf12c55113992f7b6a94b97228b67f65ebea0c7dfec9fd4b43d5183b7',
    'review.csv': '83e9aaf86e2200ef91a062df25b68db56e9b6dd0842ec88751f82680e05ddb03',
}


def verify_pages(cache, proof):
    directory = {r['city']: r for r in read(rp.SRC / 'cn/disclosures.csv')}
    pages, counts = notices(cache / 'field/cn-public', directory)
    expected = json.loads((rp.SRC / 'cn/summary.json').read_text())[0]['table_sha256']
    gift = table(cache / 'cn/card.html', expected, 4736)
    campaign = table(cache / 'fields/chinam/campaign.html', CAMPAIGN, 5084)
    for key, r in proof.items():
        rows = pages[r['city'], int(r['page'])]
        h = r['sha']
        check(rows[int(r['row'])-1][0] == h and counts[h] == 1, key)
        check(digest(rows) == r['page_sha'], key)
        for index, data, sha in [(key, campaign, 'campaign_sha'), (r['gift'], gift, 'gift_sha')]:
            if index:
                row = data[int(index)]
                check(digest(row) == r[sha] and h in accepted_name_hashes(row[0]), key)


def run(args):
    for f, expected in HASH.items():
        check(hashlib.sha256((HERE / f).read_bytes()).hexdigest() == expected, f)
    proof = {r['campaign']: r for r in read(HERE / 'evidence.csv')}
    survey = list(read(HERE / 'review.csv'))
    shapes = {r['osm']: from_wkt(r['wkt']) for r in read(HERE / 'geometry.csv')}
    check(len(proof) == len(survey) == 22 and len({r['wd'] for r in survey}) == 19, 'sample')
    check(len(shapes) == 18 and all(g.is_valid for g in shapes.values()), 'geometry')
    if args.cache:
        verify_pages(args.cache, proof)
    old = rp.master()
    changes = []
    removed = set()
    if args.v3:
        for name, sha in [('extra', 'ce3787c9d913cdfdfb2f23f58746894304bcf626bfb3672596a2297f2c40f533'),
                          ('remove', '3b3c7222a0cb83f4c932ffb7e4c59d972c586a0803551101404a04953f04fa67')]:
            check(hashlib.sha256((args.v3 / (name + '.csv')).read_bytes()).hexdigest() == sha, name)
        changes = list(read(args.v3 / 'extra.csv'))
        removed = {r['id'] for r in read(args.v3 / 'remove.csv')}
    base = {k: r for k, r in old.items() if k not in removed}
    base.update((r['id'], r) for r in changes)
    adds = list(rp.candidates(old, [], [HERE / 'add.csv']))
    rp.reconcile(base, {}, adds)
    rp.check_sources(old, changes + adds)
    by_url = {(r['url'], r['city'], r['basis']): r for r in adds}
    check(len(by_url) == len(adds) == len({a['review_id'] for a in adds}) == 10, 'adds')
    live = [r for r in base.values() if r['brand'] == 'mcd']
    current = cKDTree(xyz(live))
    raw = {r['source']+'/'+r['source_id']: r for r in read(rp.BASE/'inputs/world.csv.gz')
           if r['brand'] == 'mcd' and 15 < float(r['lat']) < 56 and 71 < float(r['lon']) < 139}
    links = {r['source']+'/'+r['source_id']: r['id'] for r in read(rp.BASE/'lineage.csv.gz')
             if r['source']+'/'+r['source_id'] in raw}
    if args.coord:
        from coord_convert.transform import gcj2wgs, bd2wgs
    for r in survey:
        key = r['campaign']
        e = proof[key]
        check(e['url'] == public.url(e['city'], int(e['page'])) and 1 <= int(e['row']) <= 10, key)
        item = raw[r['origin']]
        check(links[r['origin']] == r['group'], key)
        if r['osm']:
            g = shapes[r['osm']]
            c = g.centroid
            area = local(g, c)
            radius = max(c.distance(Point(z)) for z in area.exterior.coords)
            check(round(radius, 1) == float(r['radius_m']), key)
            q = point(item)
            refs = [('raw', q), ('node', Point(float(r['node_lon']), float(r['node_lat'])))]
            if args.coord:
                refs += [('gcj', Point(*gcj2wgs(q.x, q.y))), ('bd', Point(*bd2wgs(q.x, q.y)))]
            for label, ref in refs:
                check(round(area.distance(local(ref, c)), 1) == float(r[label+'_out_m']), key)
        if r['decision'] != 'hold':
            basis = f"麦当劳公示 · {e['city']} {e['page']}-{e['row']} · 活动表 {key}"
            a = by_url.pop((e['url'], e['city'], basis))
            check(a['precision'] == r['decision'] and g.contains(point(a)), key)
            if a['precision'] == 'building':
                check(a['source_id'] == r['osm'] and radius <= 200 and
                      g.centroid.distance(point(a)) < 1e-7 and a['radius_m'] == r['radius_m'], key)
            else:
                check(a['source']+'/'+a['source_id'] == r['origin'] and a['review_id'] == r['group'], key)
            pos = a
        else:
            pos = r
        d, i = current.query(xyz([pos])[0])
        check(km(d) > 1, key)
        if args.v3:
            check(live[i]['id'] == r['v3_nearest'] and round(km(d), 5) == float(r['v3_km']), key)
    check(not by_url and min(cKDTree(xyz(adds)).query(xyz(adds), k=2)[0][:,1]) > 1, 'spacing')
    nearby = {(r['id'],r['kind'],r['key']): r for r in read(HERE/'nearby.csv')}
    for name, data in [('origin', raw), ('live', {r['id']:r for r in live})]:
        if not args.v3 and name == 'live':
            continue
        items = list(data.items())
        tr = cKDTree(xyz([r for _,r in items]))
        for a in adds:
            pt = xyz([a])[0]
            for n in tr.query_ball_point(pt, 2.5):
                key, row = items[n]
                rec = nearby.pop((a['id'], name, key))
                check(rec['group'] == links.get(key, ''), key)
                refs = [('raw', point(row))]
                if args.coord:
                    refs.extend((label, Point(*fn(float(row['lon']),float(row['lat']))))
                                for label,fn in [('gcj', gcj2wgs), ('bd', bd2wgs)])
                for label, ref in refs:
                    delta = xyz([dict(lat=ref.y, lon=ref.x)])[0] - pt
                    check(round(1000*km(sum(delta**2)**.5),1) == float(rec[label+'_m']), key)
    check(all(k[1] == 'live' and not args.v3 for k in nearby), 'neighbors')
    print('22 notices, 19 stations, 6 buildings, 4 POIs, 12 holds.',
          'v3:', bool(args.v3), 'official snapshots:', bool(args.cache), 'projection checks:', args.coord)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--v3', type=Path)
    cli.add_argument('--cache', type=Path)
    cli.add_argument('--coord', action='store_true')
    run(cli.parse_args())
