"""Trace 19 public branch leads to open coordinates and replay the Satara measure."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree

from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cnroad.audit import point
from sources.field.dec_recheck.audit import geometry_gap, meters, prior, rows
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance, expect

FILE = 'sources/field/dec_satara/review.csv'
STORE = 'https://www.openstreetmap.org/'
HELD = {'416', '469', '505', '511', '535', '563'}
OPEN = {'467', '470', '510', '516', '529'}  # Open restaurant points used directly
OTHER = 'k-f3ca6c8666228'


def reference(q):
    return {'w': 'way', 'n': 'node'}[q[0]] + '/' + q[1:]


def edition():
    active = prior()
    for p in rows(HERE.parent / 'dec_recheck/extra.csv'):
        expect(p['id'] not in active, 'Repeated baseline change')
        active[p['id']] = p
    expect(len(active) == 66640, 'Comparison edition must be v1.7.1')
    return {k: r for k, r in active.items() if r['country'] == 'IN'}


def landmarks(reviews, archive):
    site = json.loads((HERE / 'places.geojson').read_text())
    features = {p['id']: p for p in site['features']}
    used = {key for p in reviews for key in p['places'].split('|')}
    expect('ODbL' in site['attribution'] and len(features) == len(site['features']) == 33
           and used == set(features), 'Check OSM snapshot')
    if archive:
        elements = {p['type'][0] + str(p['id']): p for name in ('primary', 'second')
                    for p in json.loads((archive / (name+'.json')).read_text())['elements']}
    shapes = {k: shape(v['geometry']) for k, v in features.items()}
    tags = {k: v['properties'] for k, v in features.items()}
    for k, g in shapes.items():
        expect(not g.is_empty and g.is_valid and tags[k]['version'] >= 1, k)
        if archive:
            e = elements[k]
            coords = list((g.exterior if g.geom_type == 'Polygon' else g).coords)
            expect(coords == [(p['lon'], p['lat']) for p in e.get('geometry', [e])], k)
            expect(all(e.get(a, e['tags'].get(a)) == v for a, v in tags[k].items()), k)
    expect(tags['w491335674']['name'] == 'MFAR' and tags['w1239139865']['shop'] == 'supermarket'
           and tags['w845255692']['name'] == 'Orion Uptown Mall'
           and shapes['w845255692'].covers(shapes['w1188436687'])
           and shapes['w646826664'].covers(shapes['n10789488362'])
           and 'Premia' in tags['n10789488362']['name'], 'Building identity')
    expect(all(tags[k]['ref'] == 'NH48' and tags[k]['ref:old'] == 'NH4'
               for k in ('w211854787', 'w22842100')), 'Road numbers')
    return shapes


def audit(write=False, archive=None, sitemap=None):
    review = HERE / 'review.csv'
    expect(sha256(review.read_bytes()).hexdigest() == '784071b68c9ee701018dc9afa77de1d0a8b00b36da38f060c6fd5efa79add85f',
           'Recheck the selected branch URLs and address evidence before updating the digest')
    items = list(rows(review))
    if sitemap:
        snapshot, = [r for r in rows(HERE.parent/'dec_india_followup/pages.csv') if r['file']=='sw.xml']
        expect(sha256(sitemap.read_bytes()).hexdigest() == snapshot['sha256'], 'Sitemap revision')
        locs = {node.text for node in ElementTree.parse(sitemap).iterfind('.//{*}loc')}
        expect(all(item['url'] in locs for item in items), 'Selected public branch path')
    expect(len({r['case'] for r in items}) == len(items) == 19, 'Repeated restaurant key')
    expect({r['case'] for r in items if r['decision'] == 'hold'} == HELD, 'Hold list')
    shapes = landmarks(items, archive)
    ids = {p['raw_id'] for p in items if p['raw_id']}
    raw = [p for p in rows(ROOT / 'data/inputs/world.csv.gz') if p['source_id'] in ids]
    expect(len(raw) == len(ids) == 11, 'Previous open POIs')
    evidence = {p['source_id']: p for p in raw}
    previous = edition()
    same = [p for p in previous.values() if p['brand'] == 'mcd']
    expect(len(same) == 666, 'Previous Indian McDonald’s register')
    outputs, diagnostics = [], []
    for item in items:
        k, level = item['case'], item['precision']
        links = item['support'].split('|')
        url = urlsplit(item['url'])
        expect(url.hostname == 'mcdelivery.co.in' and url.path.split('/')[3] == k
               and all(urlsplit(s).scheme == 'https' and urlsplit(s).hostname for s in links)
               and item['reason'].strip(), k)
        places = item['places'].split('|')
        first = shapes[places[0]]
        coverage = ''
        # A landmark near a restaurant does not bound that restaurant.
        if level == 'building' and first.geom_type == 'Polygon':
            loc = first.centroid
            if not first.covers(loc):
                loc = first.representative_point()
            coverage = str(math.ceil(max(meters(loc, Point(xy)) for xy in first.exterior.coords)))
        else:
            loc = first.centroid
        p = evidence.get(item['raw_id'])
        if p:
            expect(p['brand'] == 'mcd' and p['source'] == item['raw_source']
                   and 'IN' in (p['geo_country'], p['country']), k)
        if k == '467':
            expect('95/1' in p['address'] and 'Amc Engineering' in p['address'], k)
        anchor = point(p) if p else loc
        gaps = [geometry_gap(anchor, shapes[key]) for key in places]
        if k in OPEN:
            expect(gaps[0] < (26 if k == '470' else 15), k)
            loc = anchor
        if k in HELD:
            loc = anchor
        test = dict(lon=f'{loc.x:.7f}', lat=f'{loc.y:.7f}')
        peer = min(same, key=lambda r: distance(test, r))
        gap = distance(test, peer) * 1000
        report = dict(case=k, decision=item['decision'], raw_updated=p['updated'] if p else '',
                      offsets_m='|'.join(f'{x:.2f}' for x in gaps), nearest_id=peer['id'],
                      nearest_m=f'{gap:.3f}', id='', neighbour_id='', neighbour_m='')
        diagnostics.append(report)
        if k in HELD:
            expect(level == '' and not item['flag'], k)
            continue
        expect(item['decision'] == 'add' and len(links) >= 2 and gap > 550, k)
        if k in OPEN:
            source, source_id = p['source'], p['source_id']
            expect(level == ('poi' if k == '467' else 'block'), k)
        else:
            source, source_id = 'osm', reference(places[0])
            expect((level, first.geom_type) in (('building', 'Polygon'), ('block', 'Point')), k)
        if k == '470':
            neighbour = previous[OTHER]
            separation = 1000 * distance(test, neighbour)
            expect(neighbour['brand'] == 'kfc' and '313/4' in neighbour['address']
                   and '313/4' in item['address'] and '470979' in links[-1]
                   and abs(separation - 45.048158) < .000001
                   and peer['id'] == 'm-1044bc6267c28', 'Satara pair')
            report.update(neighbour_id=OTHER, neighbour_m=f'{separation:.6f}')
            # Transmit only the segment at the two references to the browser.
            roads = {}
            for key in places:
                edges = list(shapes[key].coords)
                y = (float(test['lat']) + float(neighbour['lat'])) / 2
                roads[reference(key)], = [[a, b] for a, b in zip(edges, edges[1:])
                                           if (a[1]-y)*(b[1]-y) < 0]
            plan = dict(ids=[OTHER, addition_id(dict(brand='mcd', source=source, source_id=source_id))],
                        roads=roads, credit='© OpenStreetMap contributors, ODbL 1.0')
            deliver(HERE / 'highway.json', (json.dumps(plan, ensure_ascii=False)+'\n').encode(), write)
        basis = ' | '.join(([source+'/'+source_id] if k in OPEN else []) +
                           [reference(s) for s in places])
        add = dict(**test, country='IN', city=item['city'], address=item['address'], brand='mcd',
                   name="McDonald's · "+item['branch'], precision=level,
                   reason=item['reason'], source=source, source_id=source_id,
                   flags='|'.join(filter(None, ['fieldcheck', level, item['flag']])),
                   action='add', basis=basis, radius_m=coverage, review_id='in-branch-'+k,
                   url=item['url'], review_file=FILE,
                   second_url='|'.join(links + [STORE + reference(q) for q in places]))
        expect(bool(add['radius_m']) == (level == 'building'), k)
        add['id'] = report['id'] = addition_id(add)
        expect(add['id'] not in previous, k)
        validate(add)
        outputs.append(add)
    expect(Counter(p['precision'] for p in outputs) == dict(poi=1, building=6, block=6), 'Precision')
    expect(all(distance(a, b) > 1 for a, b in combinations(outputs, 2)), 'Close new pair')
    deliver(HERE / 'checks.csv', csv_bytes(list(diagnostics[0]), diagnostics), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(outputs, key=lambda p: p['id'])), write)
    print('India · 19 addresses, 33 landmarks, 13 additions, 6 holds. Satara 45.048158 m.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--archive', type=Path, help='Optional captured Overpass responses')
    parser.add_argument('--sitemap', type=Path, help='Optional archived sw.xml listed in dec_india_followup')
    options = parser.parse_args()
    audit(options.write, options.archive, options.sitemap)
