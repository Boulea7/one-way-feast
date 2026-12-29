"""Check a 44-branch screen against the published pre-island roster, without a network."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import html
import json
import math
from pathlib import Path
import re
import sys

from shapely.geometry import Point, Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import url
from tools.field_sources import december_27
from tools.verify import distance, expect

CN = ROOT / 'sources/cn'
PRIOR = '1dd8ff5927a30b0b0eac044af327fd2ba096cf3578a7f8ea89ba2d69dd2c5657'
TABLE = 'fb8530bdd61cfc078819b2c8c08be1c1a2b1147943a79d8c42e62cfc021d8c80'
SCREEN = '2f8bdcf358512dd247eb1d8913d54454051851b4514e2e34c969eedf88d8271d'
SHAPES = 'e05f4909c49f3adbc4f2b28e9ca75ee3c0fb6a9d1679c88d396501257d04f95a'
# Distinguish a city plus a descriptive address fragment from a verified site.
TEXT = {6: '阅江西路广州塔', 13: '龙腾大道2121号', 16: '嘉禾路SM城市广场',
        18: '劳动西路293号', 38: '学士路31号工联大厦201室', 42: '1-A-B1中山南路'}
SITES = {10: '吉利大厦', 15: '华旭国际大厦', 32: '万象城C馆', 39: '星耀中心', 43: '鹏欣·水游城'}


def digest(items):
    return sha256(json.dumps(items, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def baseline():
    # Replay the old roster so later decisions cannot make a gap disappear by definition.
    def mainland(p):
        return p['country'] == 'CN' and p['brand'] == 'mcd'

    active = {p['id']: p for p in read(ROOT / 'data/revised/stops.csv') if mainland(p)}
    plus, minus = december_27()
    for p in minus:
        active.pop(p['id'], None)
    for p in plus:
        if mainland(p):
            active[p['id']] = p
    fields = ('id', 'name', 'address', 'lat', 'lon')
    expect(len(active) == 3070 and digest(sorted([p[k] for k in fields] for p in active.values())) == PRIOR,
           'Changed v1.6.1 comparison set')
    return active


def article(path):
    text = path.read_text(encoding='utf-8')
    body, = re.findall(r'<tbody[^>]*>(.*?)</tbody>', text, re.S)
    table = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', body, re.S):
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        table.append([html.unescape(re.sub(r'<[^>]*>', '', x)).strip() for x in cells])
    expect(len(table) == 44 and digest(table) == TABLE, 'May list changed')
    return table


def check_notices(active, cache):
    cities = {p['city']: p for p in read(CN / 'disclosures.csv')}
    notices = {}
    for p in read(CN / 'notice-lookup.csv'):
        notices.setdefault((p['city'], p['name_sha256']), []).append((p['page'], p['row'], p['link_codes']))
    counts = Counter(p['city'] for p in read(CN / 'notice-lookup.csv'))
    expect(counts == {k: int(r['rows']) for k, r in cities.items()}, 'Changed notice counts')
    published = article(cache / 'may.html') if cache else None
    records = list(read(HERE / 'screen.csv'))
    expect(len(records) == 44 and len({p['city'] for p in records}) == 15, 'Expected 15 cities')
    checks, warnings = 0, 0
    fingerprints = []
    for i, r in enumerate(records, 1):
        city = r['city']
        expect(city.endswith('市') and cities[city]['url'] == url(city, 1) and int(r['item']) == i, i)
        branch = city[:-1] + r['branch'] + ('' if i == 34 else '餐厅')
        fingerprints.append((city[:-1], branch, r['address_sha256']))
        if published:
            region, name, address = published[i-1]
            expect((region + '市', name, sha256(address.encode()).hexdigest()) ==
                   (city, branch, r['address_sha256']), 'Article row ' + str(i))
        # The Shenyang metro-exit suffix appears verbatim without the brand prefix.
        names = {branch, '麦当劳' + branch}
        found = [pos for title in names for pos in notices.get((city, sha256(title.encode()).hexdigest()), [])]
        pos = (r['page'], r['row'], r['link_codes'])
        expect((not found and not any(pos)) or found == [pos], 'Notice position ' + str(i))
        checks += bool(found)
        warnings += bool(found and int(r['link_codes']) > 1)
        expected = 'site' if i in SITES else 'text' if i in TEXT else 'open'
        expect(r['stage'] == expected and bool(r['possible_stop']) == (i in TEXT), i)
        if i in TEXT:
            options = [p for p in active.values() if TEXT[i] in ''.join(p['address'].split())]
            candidate, = options
            expect(candidate['id'] == r['possible_stop'] and candidate['city'] in
                   (city, city[:-1], 'Xiamen' if city == '厦门市' else city), i)
        if i in SITES:
            expect(found, i)
    expect(digest(fingerprints) == SCREEN, 'May name/address fingerprints changed')
    expect((checks, warnings) == (37, 7), 'Unexpected disclosure result')
    return records


def check_sites(active, records, cache, boundaries):
    geometry = (HERE / 'footprints.geojson').read_text()
    expect(sha256(geometry.encode()).hexdigest() == SHAPES, 'Changed OSM footprint snapshot')
    fc = json.loads(geometry)
    features = {f['id']: f for f in fc['features']}
    sites = list(read(HERE / 'candidates.csv'))
    expect(len(features) == len(fc['features']) == len(sites) == 5 and
           [int(p['item']) for p in sites] == list(SITES), 'Site register')
    if cache:
        sample = json.loads((cache / 'site.json').read_text())
        expect(sample['osm3s']['timestamp_osm_base'] >= fc['timestamp'], 'OSM snapshot')
        ways = {'way/' + str(w['id']): w for w in sample['elements'] if w['type'] == 'way'}
    if boundaries:
        from sources.field.dec_city.audit import divisions
        areas = divisions({p['city'] for p in read(CN / 'disclosures.csv')}, boundaries, False)
    for p in sites:
        i, city = int(p['item']), p['city']
        feature = features[p['osm']]
        props = feature['properties']
        ring, = feature['geometry']['coordinates']
        expect(records[i-1]['city'] == city and props['item'] == i and props['name'] == SITES[i]
               and str(props['version']) == p['version'] and p['support'].startswith('https://'), i)
        if cache:
            w = ways[p['osm']]
            expect(w['version'] == props['version'] and w['tags']['name'] == SITES[i] and
                   [[t['lon'], t['lat']] for t in w['geometry']] == ring, 'OSM geometry ' + p['osm'])
        shape = Polygon(ring)
        centre = shape.centroid
        expect(feature['geometry']['type'] == 'Polygon' and ring[0] == ring[-1] and shape.is_valid and
               shape.contains(Point(float(p['lon']), float(p['lat']))) and
               (p['lat'], p['lon']) == (f'{centre.y:.7f}', f'{centre.x:.7f}'), i)
        if boundaries:
            expect([name for name, a in areas.items() if a[0].covers(centre)] == [city], city)
        radius = max(distance(p, dict(lat=y, lon=x)) * 1000 for x, y in ring)
        expect(int(p['radius_m']) == math.ceil(radius) and p['precision'] ==
               ('block' if i == 39 else 'building'), i)
        m, nearest = min((distance(p, old) * 1000, key) for key, old in active.items())
        expect((nearest, f'{m:.3f}') == (p['nearest_id'], p['distance_m']) and m > radius, i)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, help='Check a May article and Overpass response, both local')
    cli.add_argument('--boundaries', type=Path, help='Optional dec_city administrative geometry cache')
    args = cli.parse_args()
    active = baseline()
    records = check_notices(active, args.cache)
    check_sites(active, records, args.cache, args.boundaries)
    print('44 listings in 15 cities, 37 exact notices (7 ambiguous), 6 text hints, 5 sites, 33 open')


if __name__ == '__main__':
    main()
