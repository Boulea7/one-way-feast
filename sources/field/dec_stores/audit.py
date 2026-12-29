"""Audit the directory sweep, island records and market closure against v1.6.1.

Default verification needs only the repository. --pages additionally replays the
field extraction and hashes using the original public directory HTML snapshots.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_stores.locators import CARDS, URLS, digest, extract
from tools.extra import csv_bytes, deliver
from tools.field_sources import december_27, links, xyz
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence, read
from tools.verify import distance, expect, rows

DATA = ROOT / 'data'
FILES = HERE.relative_to(ROOT).as_posix() + '/'
MARKERS = 'key market ref lat lon status slug'.split()
SECONDARY = 'key name address url decision prior_id reason support'.split()
FLAGS = {'X41': '|access_unknown', 'X45': '|access_unknown', 'mcd-ID212': '|hours_unclear',
         'mcd-ID220': '|hours_unclear', 'mcd-TH261': '|shared_pin'}
# Separate tenancies or addresses. The distance column is checked independently.
CLOSE = {'DO03': 'k-ce66c2af656ab', 'DO20': 'k-80f814614d116', 'DO43': 'k-187fac3485110',
         'KG26': 'k-04e676705b44c', 'KG1019': 'k-91d9d9f4dd849', 'MX225': 'k-7860c43e3f58f',
         'MX430': 'k-9a3da245307e7', 'PA17': 'k-b8c9c73d5a09d', 'PA46': 'k-1c60626cc7391',
         'PH103': 'k-51a66f277b083', 'MX436': 'k-947292a97a7aa', 'mcd-TH261': 'm-f1ba72b3d59c8'}
SCREENS = 'key market ref nearest_id distance_m outcome'.split()
TOTALS = 'market url date_utc listed near review inactive flagged rows sha256'.split()
REVIEW = 'key decision prior_id name city address source source_id precision reason url support'.split()
COAST = 'key source source_id brand country name lat lon nearest_id distance_m decision target reason'.split()
CLOSURE = 'country brand status effective_date checked_date reason primary second_url'.split()
DELTAS = ('315a2c0a6e6cd259260ef1828d8cf4b92da23d47cbd740f428217ff0b3ec0d57',
          '03ec62b315b62450d7392f08d6fd39606af1c5ff81079996372be93f4393f325')


def baseline():
    plus, minus = december_27()
    for records, header, fingerprint in zip((plus, minus), (EXTRA, REMOVE), DELTAS):
        expect(hashlib.sha256(csv_bytes(header, records)).hexdigest() == fingerprint,
               'The v1.6.1 comparison register changed')
    original = {p['id']: p for p in read(DATA / 'revised/stops.csv', ['id'])}
    for p in minus:
        del original[p['id']]
    for p in plus:
        original[p['id']] = p
    expect(Counter(p['brand'] for p in original.values()) == {'mcd': 41935, 'kfc': 24568}, 'Baseline')
    return original


def indexed(table, field='key'):
    items = {}
    for r in table:
        value = r[field]
        expect(value and value not in items, 'Duplicate or missing ' + field + ' ' + value)
        items[value] = r
    return items


def brand(market):
    return 'mcd' if market.startswith('mcd-') else 'kfc'


class Nearest:
    def __init__(self, old):
        self.points = {b: sorted((r for r in old.values() if r['brand'] == b),
                                 key=lambda r: r['id']) for b in ('kfc', 'mcd')}
        self.trees = {b: cKDTree(xyz(points)) for b, points in self.points.items()}

    def closest(self, b, r):
        # Re-evaluate the few nearest candidates with the published great-circle
        # metric. Resolve coincident or numerically tied sites by stable ID.
        indices = self.trees[b].query(xyz([r])[0], k=4)[1]
        return min((distance(r, self.points[b][i]) * 1000, self.points[b][i]['id']) for i in indices)


def screen(markers, nearby, pages=None):
    records = defaultdict(list)
    normals = {'listed', 'inactive', 'unlocated', 'temporary', 'hours_unclear', 'placeholder', 'coincident'}
    comparisons = []
    for key, r in markers.items():
        m = r['market']
        expect(m in URLS and re.fullmatch(re.escape(m) + r'[0-9]+', key) and r['status'] in normals,
               'Unknown marker ' + key)
        expect((bool(re.fullmatch(r'[a-z0-9_-]+', r['slug'])) if m in CARDS else not r['slug']),
               'Invalid locator slug ' + key)
        has_pin = bool(r['lat'] and r['lon']) and (bool(float(r['lat'])) or bool(float(r['lon'])))
        expect((r['status'] == 'unlocated') != has_pin, 'Invalid coordinate status ' + key)
        if has_pin:
            expect(-90 <= float(r['lat']) <= 90 and -180 <= float(r['lon']) <= 180, key)
        records[m].append(r)
        closest, metres = '', ''
        status = r['status']
        if status == 'listed':
            d, closest = nearby.closest(brand(m), r)
            status = 'review' if d > 500 else 'near'
            metres = f'{d:.3f}'
        comparisons.append(dict(key=key, market=m, ref=r['ref'], nearest_id=closest,
                                distance_m=metres, outcome=status))

    def signature(r):
        return {f: r[f] for f in MARKERS if f != 'key'}

    reports = indexed(read(HERE / 'directories.csv', TOTALS), 'market')
    expect(set(records) == set(URLS) == set(reports), 'Unmatched directory')
    for m, group in records.items():
        by_ref = indexed(group, 'ref')
        stats = reports[m]
        pins = Counter((r['lat'], r['lon']) for r in group if r['status'] in ('listed', 'coincident'))
        for r in group:
            if r['status'] in ('listed', 'coincident'):
                expect((r['status'] == 'coincident') == (pins[r['lat'], r['lon']] > 1),
                       'Repeated pin status ' + r['key'])
        counts = Counter(p['outcome'] for p in comparisons if p['market'] == m)
        inactive = counts['inactive'] + counts['temporary']
        listed = counts['near'] + counts['review']
        totals = [listed, counts['near'], counts['review'], inactive, len(group)-listed-inactive, len(group)]
        expect(stats['url'] == URLS[m] and stats['date_utc'] == '2026-12-27'
               and [int(stats[k]) for k in TOTALS[3:-1]] == totals, 'Directory accounting ' + m)
        if pages:
            raw = extract(m, pages)
            expect(digest(raw) == stats['sha256'] and len(raw) == len(group), 'Changed snapshot ' + m)
            for p in raw:
                if m not in CARDS:
                    p = dict(p, slug='')
                expect(signature(p) == signature(by_ref[p['ref']]), m + ' / ' + p['ref'])
                by_ref[p['ref']].update(p)
    return comparisons



def page_for(m):
    url = URLS[m['market']]
    if m['market'] in CARDS:
        return url + '/' + m['slug']
    if m['market'] == 'mcd-TH':
        return url + '/' + m['ref'] + '?lang=en'
    return url


def second_pass(markers, comparisons, original, facts, pages):
    # One old pin can be closest to two current shops, including in a mall.
    # A match is a proposed correspondence. Alias retains the old ID too,
    # but no one-to-one inference is made for aliases.
    near = [r for r in comparisons if r['market'] != 'PR' and r['outcome'] == 'near']
    counts = Counter(r['nearest_id'] for r in near)
    shared = {r['key'] for r in near if counts[r['nearest_id']] > 1}
    uncertain = {r['key'] for r in comparisons if r['market'] != 'PR'
                 and r['outcome'] in ('unlocated', 'coincident', 'hours_unclear')}
    reviewed = indexed(read(HERE / 'secondary.csv', SECONDARY))
    expect(len(shared) == 48 and len(uncertain) == 74 and reviewed.keys() == shared | uncertain,
           'Second pass must include all competing matches and all uncertain pins outside PR')
    matched = set()
    for key, r in reviewed.items():
        m = markers[key]
        choice, uid = r['decision'], r['prior_id']
        expect(choice in ('add', 'hold', 'match', 'alias') and r['address'].strip()
               and r['name'].strip() and r['url'] == page_for(m), key + ' conflicting evidence')
        evidence(dict(r, id=key, second_url=r['support']))
        if pages:
            expect(all(m[f] == r[f] for f in ('name', 'address')), 'Recheck listing ' + key)
        if choice in ('match', 'alias'):
            old = original[uid]
            expect(old['brand'] == brand(m['market']) and old['country'] == m['market'][-2:], key)
            if choice == 'match':
                expect(uid not in matched, 'Repeated match ' + uid)
                matched.add(uid)
        else:
            expect(not uid, key)
        if choice == 'add':
            expect(r['support'] and all(facts[key][k] == r[k] for k in
                   ('decision', 'reason', 'support', 'url', 'name')), 'Unverified addition ' + key)
        elif key in facts:
            expect(key == 'CY21' and choice == facts[key]['decision'] == 'hold', key)
    return {k for k, r in reviewed.items() if r['decision'] == 'add'}


def raw_sources(selections):
    # Identify off-land decisions through the original adjudication ledger.
    land = {(r['source'], r['source_id']) for r in rows(DATA / 'lineage.csv.gz')
            if r['disposition'] == 'off_land'}
    selected = land | selections
    entries = {}
    for p in rows(DATA / 'inputs/world.csv.gz'):
        ident = p['source'], p['source_id']
        if ident in selected:
            expect(ident not in entries, 'Duplicate input ' + str(ident))
            entries[ident] = p
    expect(len(land) == 84 and selected == entries.keys(), 'Changed input cohort ' + str(selected - entries.keys()))
    return land, entries


def shore(land, entries, nearby, accepted):
    records = indexed(read(HERE / 'coast.csv', COAST))
    ordered = []
    for pair in land:
        r = entries[pair]
        metres, prior = nearby.closest(r['brand'], r)
        ordered.append((-round(metres), pair, prior, metres))
    used = set()
    for i, (_, pair, prior, metres) in enumerate(sorted(ordered), 1):
        key = f'X{i:02d}'
        r, evidence_row = records[key], entries[pair]
        expect(all(r[k] == evidence_row[k] for k in COAST[1:8]) and prior == r['nearest_id'] and
               r['distance_m'] == f'{metres:.3f}', key)
        peer = r['target']
        expect(r['reason'].strip() and r['decision'] in ('restore', 'match', 'hold'), key)
        if r['decision'] == 'hold':
            expect(not peer, key)
            continue
        p = accepted[peer]
        expect(r['brand'] == p['brand'] and distance(r, p) <= .25, 'Coast mismatch ' + key)
        if r['decision'] == 'restore':
            expect(peer not in used, key)
            used.add(peer)
    expect(len(records) == len(land) and used == {r['target'] for r in records.values() if r['target']},
           'Every matched coastal restaurant needs one representative')
    return records



def read_features():
    data = json.loads((HERE / 'footprints.geojson').read_text())
    expect(data['type'] == 'FeatureCollection', 'Missing OSM footprints')
    return indexed(data['features'], 'id')


def feature_site(feature, precision):
    """Use the area centroid only when it is inside the archived footprint."""
    geom = feature['geometry']
    expect(feature['properties']['version'] > 0 and feature['properties']['name'], feature['id'])
    coords = geom['coordinates']
    if geom['type'] == 'Point':
        expect(precision == 'block' and feature['id'].startswith('node/'), feature['id'])
        lon, lat = coords
        return dict(lat=f'{lat:.7f}', lon=f'{lon:.7f}'), ''
    expect(geom['type'] == 'Polygon' and len(coords) == 1 and feature['id'].startswith('way/')
           and coords[0][0] == coords[0][-1], feature['id'])
    polygon = coords[0]
    ox, oy = polygon[0]
    a = cx = cy = 0.
    for (x, y), (u, v) in zip(polygon, polygon[1:]):
        x, u, y, v = x-ox, u-ox, y-oy, v-oy
        w = x*v - y*u
        a += w
        cx += (x+u)*w
        cy += (y+v)*w
    lon, lat = ox + cx/(3*a), oy + cy/(3*a)
    p = dict(lat=f'{lat:.7f}', lon=f'{lon:.7f}')
    lon, lat = float(p['lon']), float(p['lat'])
    crossings = sum((y > lat) != (v > lat) and lon < x+(lat-y)*(u-x)/(v-y)
                    for (x, y), (u, v) in zip(polygon, polygon[1:]))
    expect(precision in ('block', 'building') and crossings % 2 == 1, 'Off-site centroid ' + feature['id'])
    radius = max(distance(p, dict(lat=y, lon=x)) for x, y in polygon)
    return p, str(math.ceil(radius * 1000))


def reviewed_sites(facts, markers, entries, original, features, pages, secondary):
    chosen = {}
    for key, r in facts.items():
        m = markers.get(key)
        if m:
            market = m['market']
            b, country = brand(market), market[-2:]
            expect(r['url'] == page_for(m), 'Changed branch URL ' + key)
            if pages:
                expect(m['name'] == r['name'], 'Changed listing ' + key)
        expect(r['reason'].strip() and r['decision'] in ('hold', 'add', 'move'), key)
        if r['decision'] == 'hold':
            expect(m and not any(r[k] for k in ('prior_id', 'source_id', 'source', 'precision')), key)
            evidence(dict(r, id=key, second_url=r['support']))
            continue
        expect(r['precision'] in ('block', 'poi', 'building') and
               all(r[f].strip() for f in ('name', 'city', 'address', 'reason', 'support', 'url')), key)
        src = r['source']
        ref = r['source_id']
        files = [FILES + 'review.csv']
        radius = ''
        if m:
            files.append(FILES + 'markers.csv')
        if key in secondary:
            files.append(FILES + 'secondary.csv')
        if src == 'locator':
            expect(m and ref == m['market'] + '-' + m['ref'] and
                   (m['status'] == 'listed' or (m['status'] in ('hours_unclear', 'coincident')
                    and key in secondary and r['support'])), key)
            site = m
            basis = '品牌分店目录与地址复核'
        elif src == 'osm' and ref in features:
            site, radius = feature_site(features[ref], r['precision'])
            expect('https://www.openstreetmap.org/' + ref in r['support'].split('|'), key)
            files.append(FILES + 'footprints.geojson')
            basis = '品牌目录与 OSM 场地参照点'
        else:
            site = entries[src, ref]
            if not m:
                expect(key.startswith('X') and ref, key)
                country = site['country'] or {'X58': 'CN'}[key]
                b = site['brand']
                files.append(FILES + 'coast.csv')
            expect((not site['country'] or site['country'] == country) and site['brand'] == b, key)
            basis = '原始地点与分店资料交叉核对'
        action = r['decision']
        expect(country != 'PR' or b != 'kfc', 'Review franchise suspension')
        candidate = dict(brand=b, country=country, source=src, source_id=ref)
        if action == 'move':
            uid = r['prior_id']
            old = original[uid]
            expect(old['brand'] == b and old['country'] == country and distance(old, site) > .5, key)
        else:
            uid = addition_id(candidate)
            expect(not r['prior_id'] and uid not in original, key)
        p = dict(candidate, id=uid, action=action, lat=site['lat'], lon=site['lon'],
                 city=r['city'], address=r['address'], name=r['name'], url=r['url'],
                 second_url=r['support'], reason=r['reason'], basis=basis, precision=r['precision'],
                 flags='fieldcheck|' + r['precision'] + '|check' + FLAGS.get(key, ''), radius_m=radius,
                 review_id='stores-' + key, review_file='|'.join(files))
        evidence(p)
        chosen[key] = p
    expect({p['source_id'] for p in chosen.values() if p['source'] == 'osm' and
            p['source_id'] in features} == set(features), 'Orphan footprint')
    return chosen


def audit_changes(chosen, original, nearby, closure):
    expect(len({p['id'] for p in chosen.values()}) == len(chosen), 'Reused restaurant')
    moves = []
    tests = []
    for key, r in sorted(chosen.items()):
        d, ref = nearby.closest(r['brand'], r)
        if d <= 500 or key in CLOSE:
            expect(d <= 500 and CLOSE.get(key) == ref, key + ' near ' + ref)
            expect((d == 0) == (key == 'mcd-TH261'), 'Coincident store without floor evidence ' + key)
        neighbours = [(distance(r, other)*1000, label) for label, other in chosen.items()
                      if other['brand'] == r['brand'] and key != label]
        gap, next_key = min(neighbours)
        expect(gap > 250, f'Close pair {key}, {next_key} ({gap:.0f} m)')
        prior = original.get(r['id'])
        tests.append(dict(key=key, id=r['id'], nearest_id=ref, distance_m=f'{d:.3f}',
                          nearest_new_key=next_key, new_distance_m=f'{gap:.3f}',
                          prior_id=prior['id'] if prior else '', prior_address=prior['address'] if prior else '',
                          displacement_m=f'{distance(r,prior)*1000:.3f}' if prior else ''))
        if r['action'] == 'move':
            moves.append({k: r.get(k, '') for k in REMOVE})
    expect((closure['country'], closure['brand'], closure['status']) == ('PR', 'kfc', 'suspended')
           and closure['effective_date'] == '2026-11-02' and closure['checked_date'] == '2026-12-29',
           'Puerto Rico suspension review')
    for uid, p in original.items():
        if p['country'] == closure['country'] and p['brand'] == closure['brand']:
            moves.append(dict(id=uid, action='omit', same_as='', reason=closure['reason'],
                              review_file=FILES+'suspension.csv', url=closure['primary'],
                              second_url=closure['second_url']))
    expect(sum(r['action'] == 'omit' for r in moves) == 84, 'Review every Puerto Rico KFC record')
    for p in moves:
        evidence(p)
    return tests, moves


def audit(write=False, pages=None):
    original = baseline()
    nearby = Nearest(original)
    markers = indexed(read(HERE / 'markers.csv', MARKERS))
    comparisons = screen(markers, nearby, pages)
    counts = Counter(p['outcome'] for p in comparisons)
    expect(len(markers) == 3339 and counts['near'] == 2962 and counts['review'] == 237, 'Marker cohort')
    facts = indexed(read(HERE / 'review.csv', REVIEW))
    queue = {r['key'] for r in comparisons if r['outcome'] == 'review'}
    secondary = second_pass(markers, comparisons, original, facts, pages)
    expect(facts.keys() & markers.keys() == queue | secondary | {'CY21'}, 'Incomplete review')
    selected = {(p['source'], p['source_id']) for p in facts.values() if p['source'] in
                ('atp', 'fsq', 'overture', 'osm')}
    features = read_features()
    land, entries = raw_sources(selected - {('osm', key) for key in features})
    accepted = reviewed_sites(facts, markers, entries, original, features, pages, secondary)
    expect(CLOSE.keys() <= accepted.keys() and FLAGS.keys() <= accepted.keys(), 'Missing flagged visit')
    coast = shore(land, entries, nearby, accepted)
    for key in accepted.keys() - markers.keys():
        r = accepted[key]
        expect(coast[key]['target'] == key and coast[key]['source_id'] == r['source_id'], key)
    closure, = read(HERE / 'suspension.csv', CLOSURE)
    tests, drops = audit_changes(accepted, original, nearby, closure)
    for path, table, header in [('screen.csv', comparisons, SCREENS), ('checks.csv', tests, list(tests[0])),
                                ('extra.csv', sorted(accepted.values(), key=lambda p: p['id']), EXTRA),
                                ('remove.csv', sorted(drops, key=lambda p: p['id']), REMOVE)]:
        deliver(HERE / path, csv_bytes(header, table), write)
    print('Directories', len(URLS), 'markers', len(markers), 'review', len(queue),
          'decisions', dict(Counter(facts[k]['decision'] for k in queue)))
    print('Additional reviews', len(secondary), 'accepted, including CY20')
    print('Coastal inputs', dict(Counter(p['decision'] for p in coast.values())))
    print('Changes', dict(Counter((p['brand'], p['action']) for p in accepted.values())),
          'suspensions', sum(p['action'] == 'omit' for p in drops))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--pages', type=Path, help='Optional HTML snapshot folder')
    cli.add_argument('--write', action='store_true', help='Update derived files after a successful review')
    args = cli.parse_args()
    audit(args.write, args.pages)
