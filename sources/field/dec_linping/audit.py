"""Offline one-stop sensitivity test. Only --write can update result.json."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from shapely import Point, Polygon, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / 'data'
FIELD = DATA / 'fieldcheck'
LEADS = HERE.parent / 'dec_leads'
CN = ROOT / 'sources/cn'
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import accepted_name_hashes, check, local
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from sources.field.dec_east.audit import read
from tools.verify import R, distance, geometry

GROUP = 'm-82cc9a5714214'
SOURCES = {'fsq': '57df62a4498e56d52c95f520', 'overture': '72186812-df4e-4c19-9aea-ab2c272998ca'}
META = '248587719169462'
DISTRICTS = {'临平区': 'r3221184@50', '上城区': 'r4591409@20'}


def load(path):
    return json.loads(path.read_bytes())


def coordinates(row):
    return dict(lon=float(row['lon']), lat=float(row['lat']))


def original():
    group, = (r for r in read(DATA/'review.csv.gz') if r['id'] == GROUP)
    check(group['reason'] == 'low_confidence' and group['brand'] == 'mcd', 'review group')
    links = [r for r in read(DATA/'lineage.csv.gz')
             if r['id'] == GROUP or r['source_id'] in SOURCES.values()]
    check(len(links) == 2 and {r['source']: r['source_id'] for r in links} == SOURCES, 'lineage')
    for r in links:
        check(r['id'] == GROUP and r['disposition'] == group['reason'] and float(r['offset_m']) == 0, r)
    provider, = (r for r in read(ROOT/'sources/overture/upstream.csv.gz')
                 if r['source_id'] == SOURCES['overture'] and not r['property'])
    check((provider['dataset'], provider['record_id']) == ('meta', META), 'Overture provider')
    point = dict(id=GROUP, brand='mcd', **coordinates(group))
    check(coordinates(point) == dict(lon=120.29838, lat=30.42537), 'candidate moved')
    raw = DATA/'inputs/world.csv.gz'
    check(sha256(raw.read_bytes()).hexdigest() == load(DATA/'inputs/snapshot.json')['archive_sha256'], raw)
    found, others = [], []
    for r in read(raw):
        if SOURCES.get(r['source']) == r['source_id']:
            found.append(r['source'])
            check(r['brand'] == 'mcd' and r['country'] == 'CN' and not r['address']
                  and coordinates(r) == coordinates(point), r['source_id'])
        elif r['brand'] == 'mcd':
            others.append((distance(point, r), r['source_id']))
    check(sorted(found) == sorted(SOURCES), 'missing or duplicate input')
    km, key = min(others)
    return dict(**point, reason=group['reason'], sources=SOURCES, meta_id=META,
                nearest_other_input=dict(source_id=key, km=round(km, 9)))


def check_cache(cache, meta, case, parcel, point, control):
    from shapely import from_wkb
    from sources.field.dec_city.audit import PARTS, verified_file
    import pyarrow.parquet as pq

    h = case['notice_name_sha256']
    pages, counts = notices(cache/'field/cn-public', {r['city']: r for r in read(CN/'disclosures.csv')})
    check(counts[h] == 1 and pages['杭州市', 1][2][0] == h, 'notice cache')
    gift = table(cache/'cn/card.html', load(CN/'summary.json')[0]['table_sha256'], 4736)
    campaign = table(cache/'fields/chinam/campaign.html', CAMPAIGN, 5084)
    for key, data in [('gift', gift), ('campaign', campaign)]:
        matches = [i for i, (name, _) in enumerate(data[1:], 1) if h in accepted_name_hashes(name)]
        check(matches == [case[key+'_row']], key)
        row = data[matches[0]]
        check(digest(row) == case[key+'_sha256'] and '临平北大街134-136号银泰百货一楼' in row[1], key)
    qa = cache/'qa/proof16'
    raw = (qa/'cnmatch/detail.json').read_bytes()
    check(sha256(raw).hexdigest() == meta['sha256']['detail.json'], 'detail.json')
    doc = json.loads(raw)
    check(doc['osm3s']['timestamp_osm_base'] == meta['overpass']['detail'] and 'remark' not in doc, 'OSM')
    for oid, shape in [(1184598372, parcel), (331855225, control)]:
        way, = (w for w in doc['elements'] if w['type'] == 'way' and w['id'] == oid)
        check(way['tags']['name'] == '银泰百货' and
              shape.equals_exact(Polygon([(p['lon'], p['lat']) for p in way['geometry']]), 0), oid)
        if oid == 1184598372:
            check(way['tags'].get('landuse') == 'retail' and 'building' not in way['tags'], oid)
    # Both pinned OSM districts are in this row group of the December 16 release.
    part, = (p for p in load(PARTS) if p['index'] == 7)
    check(35 in {r[0] for r in part['rows']}, 'unverified division row group')
    pf = pq.ParquetFile(verified_file(qa/'city', part, False))
    cols = ['country', 'class', 'names.common', 'sources', 'geometry']
    areas = {}
    for r in pf.read_row_group(35, columns=cols, use_threads=False).to_pylist():
        name = dict(r['names']['common'] or []).get('zh')
        if r['country'] != 'CN' or r['class'] != 'land' or name not in DISTRICTS:
            continue
        source, = (s for s in r['sources'] if not s['property'])
        check((source['dataset'], source['record_id'], source['license']) ==
              ('OpenStreetMap', DISTRICTS[name], 'ODbL-1.0'), name)
        areas[name] = from_wkb(r['geometry'])
    check(areas['临平区'].contains(point) and areas['临平区'].contains(parcel), 'Linping')
    check(areas['上城区'].contains(control) and areas['上城区'].disjoint(point), 'Shangcheng')


def evidence(candidate, cache):
    meta = load(LEADS/'snapshot.json')
    case, = (r for r in meta['cases'] if r['host'] == 331855225)
    h = public.sha('麦当劳杭州临平利群餐厅')
    check(case['notice_name_sha256'] == h and (case['gift_row'], case['campaign_row']) == (4401, 3745),
          'history')
    notice, = (r for r in read(CN/'notice-lookup.csv') if r['name_sha256'] == h)
    check((notice['city'], notice['page'], notice['row'], notice['link_codes']) == ('杭州市', '1', '3', '1')
          and load(CN/'disclosures.json')['dates_utc'] == ['2026-12-26'], 'notice')
    control, = (r for r in read(LEADS/'geometry.csv') if r['source_id'] == 'way/331855225')
    row, = read(HERE/'geometry.csv')
    check(row['source_id'] == 'way/1184598372' and row['name'] == control['name'] == '银泰百货'
          and row['landuse'] == 'retail', 'parcel')
    parcel, other = from_wkt(row['wkt']), from_wkt(control['wkt'])
    point = Point(candidate['lon'], candidate['lat'])
    check(parcel.is_valid and parcel.disjoint(point) and parcel.disjoint(other), 'geometry')
    if cache:
        check_cache(cache, meta, case, parcel, point, other)
    center = parcel.centroid
    return dict(parcel=row['source_id'], district=DISTRICTS['临平区'],
                gap_m=round(local(parcel, center).distance(local(point, center)), 3),
                center_m=round(1000*distance(candidate, dict(lon=center.x, lat=center.y)), 3),
                rejected=control['source_id'], rejected_district=DISTRICTS['上城区'],
                notice_url=public.url('杭州市', 1), notice_row=3, gift_row=4401, campaign_row=3745,
                geometry_sha256=sha256((HERE/'geometry.csv').read_bytes()).hexdigest())


def simulate(stops, candidate, key):
    prefix = 'both' if key == 'both' else 'single'
    seq = prefix+'_seq'
    route = sorted((r for r in stops if key == 'both' or r['brand'] == key), key=lambda r: int(r[seq]))
    n = len(route)
    check(all(int(r[seq]) == i for i, r in enumerate(route, 1)), key+' sequence')
    check([r['id'] for r in read(FIELD/(key+'.csv'))] == [r['id'] for r in route], key+' order')
    # Slot i is after i original stops. At each open end there is no edge to remove.
    legs = [0.] + [distance(a, b) for a, b in zip(route, route[1:])] + [0.]
    total = math.fsum(legs)
    check(abs(total - float(route[-1][prefix+'_total_km'])) < 1e-5, key+' total')
    spokes = [distance(r, candidate) for r in route]
    check(min(spokes) > 0, 'coincident candidate')
    incoming, outgoing = [0.] + spokes, spokes + [0.]
    costs = [a+b-old for a, b, old in zip(incoming, outgoing, legs)]
    i = min(range(n+1), key=costs.__getitem__)
    check(sum(abs(c-costs[i]) < 1e-9 for c in costs) == 1, key+' ambiguous minimum')
    simulated = route[:i] + [candidate] + route[i:]
    new_total = math.fsum(distance(a, b) for a, b in zip(simulated, simulated[1:]))
    check(abs(new_total - total - costs[i]) < 1e-8, key+' delta')
    report = geometry(simulated)
    check(report['crossing_pairs'] == report['overlap_pairs'] == 0, report)
    report['zero_legs'] = n - report['nonzero_legs']

    def stop(j):
        if not 0 <= j < n:
            return None
        r = route[j]
        return dict(id=r['id'], brand=r['brand'], seq=j+1, **coordinates(r))

    return dict(stops=n, positions=n+1, before=stop(i-1), after=stop(i), insert_seq=i+1,
                old_km=round(legs[i], 9), in_km=round(incoming[i], 9), out_km=round(outgoing[i], 9),
                delta_km=round(costs[i], 9), total_km=round(total, 9), new_total_km=round(new_total, 9),
                geometry=report)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, help='Verify original local snapshots and district boundaries')
    cli.add_argument('--write', action='store_true', help='Rebuild result.json only')
    args = cli.parse_args()
    candidate = original()
    proof = evidence(candidate, args.cache)
    stops = list(read(FIELD/'stops.csv'))
    ids = {r['id'] for r in stops}
    check(len(ids) == len(stops) and GROUP not in ids and R == 6371.0088, 'fieldcheck')
    near = min((r for r in stops if r['brand'] == 'mcd'), key=lambda r: distance(candidate, r))
    nearest = dict(id=near['id'], **coordinates(near), both_seq=int(near['both_seq']),
                   single_seq=int(near['single_seq']), km=round(distance(candidate, near), 9))
    routes = {key: simulate(stops, candidate, key) for key in ('both', 'mcd')}
    routes['kfc'] = dict(delta_km=0, unchanged=True)
    result = dict(edition='fieldcheck', simulation=True, radius_km=R, candidate=candidate,
                  nearest_mcd=nearest, routes=routes, evidence=proof,
                  stops_sha256=sha256((FIELD/'stops.csv').read_bytes()).hexdigest())
    output = (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+'\n').encode()
    file = HERE/'result.json'
    if args.write:
        file.write_bytes(output)
    check(file.read_bytes() == output, 'result.json differs')
    print({k: r['delta_km'] for k, r in routes.items()}, 'km (simulation only)')


if __name__ == '__main__':
    main()
