"""Revisit Brazilian shopping centres, retaining the original exclusions of off-site pins."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from shapely import Point, Polygon, from_wkt
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.field.dec_recheck.audit import meters, prior, rows
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance, expect

BRAZIL = ROOT / 'sources/br'
OSM = 'https://www.openstreetmap.org/'
BRAND = 'https://www.infokfc.com/regulamento'
BRAND_HASH = '14e04a73e2f2a667923e81eb831b170869b6e5b11e9cc098830ca214667f6fac'
SIZES = dict(digital1=68, digital2=145, tuesday29=14, tuesday19=220, coupons=253)
EVIDENCE = '|'.join('sources/field/dec_brazil/'+name for name in ('review.csv', 'places.geojson', 'checks.csv'))


def register():
    # Reconstruct the frozen comparison edition without reading the new routes.
    active = prior()
    for p in rows(HERE.parent / 'dec_recheck/extra.csv'):
        expect(p['id'] not in active, 'Repeated v1.7.1 record')
        active[p['id']] = p
    expect(len(active) == 66640, 'Wrong edition')
    stores = [p for p in active.values() if p['brand'] == 'kfc']
    expect(len(stores) == 24644 and sum(p['country'] == 'BR' for p in stores) == 198, 'KFC register')
    return active, stores


def brand_lists(file):
    raw = file.read_bytes()
    expect(sha256(raw).hexdigest() == BRAND_HASH, 'Expected the original promotional page')
    tables = [re.findall('<li[^>]*>(.*?)</li>', ul, re.S)
              for ul in re.findall('<ul[^>]*>(.*?)</ul>', raw.decode(), re.S)]
    expect(list(map(len, tables)) == list(SIZES.values()), 'Unexpected list sizes')
    return dict(zip(SIZES, tables))


def from_archive(element):
    def ring(e):
        return [(p['lon'], p['lat']) for p in e['geometry']]
    if element['type'] == 'way':
        return Polygon(ring(element))
    members = element['members']
    expect([m['role'] for m in members] == ['outer', 'inner', 'inner'], 'Franca inner rings')
    return Polygon(ring(members[0]), [ring(m) for m in members[1:]])


def landmarks(archive):
    data = json.loads((HERE / 'places.geojson').read_bytes())
    features = {p['id']: p for p in data['features']}
    expect(len(features) == len(data['features']) == 26 and 'ODbL' in data['attribution'], 'Landmarks')
    if archive:
        raw = json.loads(archive.read_bytes())
        expect(raw['osm3s']['timestamp_osm_base'] == data['timestamp'], 'OSM snapshot date')
        objects = {e['type']+'/'+str(e['id']): e for e in raw['elements']}
        expect(set(objects) == set(features), 'Overpass selection')
    shapes = {q['osm_url']: q for q in rows(BRAZIL / 'malls.csv')}
    for key, feature in features.items():
        g, tags = shape(feature['geometry']), feature['properties']
        expect(g.geom_type == 'Polygon' and g.is_valid and g.contains(g.centroid), key)
        expect(tags['shop'] == 'mall' and tags['version'] > 0, key)
        if archive:
            e = objects[key]
            expect(from_archive(e).equals_exact(g, 0), key)
            original = dict(e['tags'], timestamp=e['timestamp'], version=e['version'])
            expect(all(original.get(k) == v for k, v in tags.items()), key)
        old = shapes[OSM+key]
        a = from_wkt(old['wkt'])
        expect(tags['name'] == old['name'] and g.intersection(a).area / g.union(a).area > .9998, key)
        expect(g.equals(a) == (key != 'way/354208618') and meters(g.centroid, a.centroid) < .003, key)
        yield key, (g, tags)


def audit(write, archive, promo):
    active, stores = register()
    original = list(rows(BRAZIL / 'candidates.csv'))
    prior_reviews = list(rows(BRAZIL / 'review.csv'))
    accepted = {p['osm_url'] for p in prior_reviews if p['decision'] == 'propose'}
    pending = {p['osm_url']: p for p in prior_reviews if p['decision'] == 'hold'}
    selected = {p['osm_url']: p for p in original
                if p['evidence'] == 'directory' and p['osm_url'] not in accepted}
    expect(len(original) == 94 and len(accepted) == 23 and len(selected) == 26, 'Selection')
    coordinates = {(float(q['lat']), float(q['lon'])) for q in stores if q['country'] == 'BR'}
    for r in prior_reviews:
        if r['decision'] == 'propose':
            expect((float(r['lat']), float(r['lon'])) in coordinates, 'Lost an earlier mall point')
    branches = list(rows(HERE / 'review.csv'))
    shapes = dict(landmarks(archive))
    expect(len(branches) == 26 and {OSM+p['osm'] for p in branches} == set(selected)
           == {OSM+k for k in shapes}, 'One review per remaining shopping centre')
    labels = brand_lists(promo) if promo else {}
    checks, added = [], []
    for row in branches:
        key = row['osm']
        g, tags = shapes[key]
        site = selected[OSM+key]
        city, mall = row['city'], row['mall']
        expect(city == site['city'] == tags.get('addr:city', city) and mall == site['mall'] == tags['name'], key)
        expect(tags.get('addr:state', site['state']) == site['state'], key)
        expect(row['decision'] == 'add' and row['case'] == 'br-'+key.split('/')[1], key)
        old = pending.get(OSM+key)
        if old:
            expect(row['prior_point'] == old['review_id'] and old['inside'] == '0'
                   and old['review_id'] not in active, key)
            expect(not g.covers(Point(float(old['lon']), float(old['lat']))), key)
        else:
            expect(not row['prior_point'], key)
        group, item = row['list'], int(row['item'])
        expect(group == site['brand_list'] and row['item'] == site['item'] and 1 <= item <= SIZES[group], key)
        expect(re.fullmatch('[0-9a-f]{64}', row['item_sha256']), key)
        if labels:
            expect(sha256(labels[group][item-1].encode()).hexdigest() == row['item_sha256'], key)
        expect(row['evidence'] in ('page', 'index') and
               urlsplit(row['url']).hostname == urlsplit(site['mall_url']).hostname, key)
        level = 'building' if tags.get('building') in ('yes', 'retail', 'commercial') else 'block'
        expect(level == row['precision'], key)
        p = g.centroid
        ref = Point(round(p.x, 7), round(p.y, 7))
        expect(g.contains(ref) and meters(ref, Point(float(site['mall_lon']), float(site['mall_lat']))) < .1, key)
        radius = math.ceil(max(meters(ref, Point(v)) for v in g.exterior.coords))
        links = list(dict.fromkeys([site['mall_url'], BRAND, OSM+key, row['directions']]))
        add = dict(brand='kfc', country='BR', city=city, name='KFC · '+mall,
                   address=' · '.join(filter(None, (mall, row['unit']))),
                   lat=f'{ref.y:.7f}', lon=f'{ref.x:.7f}', source='osm', source_id=key,
                   precision=level, reason=row['note'], flags='fieldcheck|'+level+'|check',
                   basis=f"巴西肯德基 {group} #{item}、商场目录与 OSM 商场轮廓",
                   url=row['url'], second_url='|'.join(u for u in links if u and u != row['url']),
                   radius_m=str(radius), action='add', review_id=row['case'], review_file=EVIDENCE)
        add['id'] = addition_id(add)
        validate(add)
        expect(add['id'] not in active, key)
        # Do not pre-filter by country. Foz do Iguaçu is close to two borders.
        gap, peer = min((distance(add, q), q['id']) for q in stores)
        expect(gap > 1.4 and gap*1000 > radius, key)
        if key == 'way/362429835':
            burger = active['m-d93386e18a57c']
            expect(burger['brand'] == 'mcd' and g.contains(Point(float(burger['lon']), float(burger['lat']))), key)
            expect(7.429 < 1000 * distance(add, burger) < 7.431 and active[peer]['country'] == 'PY', key)
        checks.append(dict(case=row['case'], id=add['id'], radius_m=radius, nearest_id=peer,
                           nearest_km=f'{gap:.6f}', nearest_country=active[peer]['country'],
                           rejected_id=row['prior_point'], same_brand_next_id='', same_brand_next_km=''))
        added.append(add)
    expect(len({p['id'] for p in added}) == 26 and sum(bool(p['rejected_id']) for p in checks) == 8, 'IDs')
    expect(Counter(p['precision'] for p in added) == dict(building=21, block=5), 'Precision')
    expect(all(distance(a, b) > 1.4 for a, b in combinations(added, 2)), 'Nearby outlets')
    for p, result in zip(added, checks):
        km, peer = min((distance(p, q), q['id']) for q in added if q['id'] != p['id'])
        result.update(same_brand_next_id=peer, same_brand_next_km=f'{km:.6f}')
    deliver(HERE / 'checks.csv', csv_bytes(list(checks[0]), checks), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(added, key=lambda p: p['id'])), write)
    print('Brazil · 26 malls, 21 buildings, 5 sites. Eight off-site pins still excluded.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--archive', type=Path, help='Optional original Overpass response')
    parser.add_argument('--promo', type=Path, help='Optional original Brazilian promotions HTML')
    opts = parser.parse_args()
    audit(opts.write, opts.archive, opts.promo)
