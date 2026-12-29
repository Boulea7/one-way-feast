"""Check published India cross-references, optionally replay locally held pages."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / 'data'
sys.path.insert(0, str(DATA.parent))
from sources.field.dec_recheck.audit import prior

INDEX = 'b828d34840f30791e5f8bfa94646c699c321eec6674a5c3358f0cc61da9f19a0'
MARKER = re.compile(r" lat='([^']*)' long='([^']*)'>([^<]+)</li>")
PRIORITY = {
    ('gujarat.html', 30): ('empress', '40', 'vapi'),
    ('karnataka.html', 37): ('shobha', '9758', 'nagar'),
    ('mh.html', 53): ('greenland', '235', '238', 'bansuri'),
}


def normalized(address):
    return re.sub('[^a-z0-9]', '', address.lower())


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        for n, row in enumerate(csv.DictReader(f), 1):
            yield dict(row, row=n)


def point(row):
    return (float(row['lat']), float(row['lon']))


def metres(a, b):
    x, y, u, v = map(math.radians, (*a, *b))
    h = math.hypot(math.sin((x-u)/2), math.sqrt(math.cos(x)*math.cos(u))*math.sin((y-v)/2))
    return 12742017.6 * math.asin(h)


def locations(file):
    return {p['row']: p for p in rows(DATA / file)
            if p['brand'] == 'mcd' and 'IN' in (p['country'], p.get('geo_country'))}


def historical_stops():
    """Rebuild the coordinates from v1.7.1 without reading a later trip order."""
    register = prior()
    for p in rows(HERE.parent / 'dec_recheck/extra.csv'):
        require(p['id'] not in register, p['id'])
        register[p['id']] = p
    expected = {k for k, p in register.items() if p['country'] == 'IN' and p['brand'] == 'mcd'}
    require(len(register) == 66640 and len(expected) == 666, 'v1.7.1 register')
    result = {}
    digest = sha256()
    for r in rows(HERE / 'stops-1.7.1.csv'):
        n, sid = int(r['stop_row']), r['stop_id']
        require(sid in expected and n not in result, r)
        expected.remove(sid)
        p = register[sid]
        result[n] = dict(p, row=n)
        digest.update(f"{n},{sid},{p['lat']},{p['lon']}\n".encode())
    require(not expected and digest.hexdigest() == INDEX, 'v1.7.1 India row or coordinate changed')
    return result


def closest(pt, locations):
    return min((metres(pt, point(r)), n) for n, r in locations.items())


def key(r):
    return r['file'], int(r['item'])


def audit(cache=None):
    cases = {key(r): r for r in rows(HERE / 'cases.csv')}
    links = list(rows(HERE / 'links.csv'))
    pages = list(rows(HERE / 'pages.csv'))
    compare = list(rows(HERE / 'compared.csv'))
    expect_ids = {i for c in cases.values() for i in c['compare'].split()}
    require(len(compare) == len(expect_ids) == 25 and expect_ids == {r['ref'] for r in compare},
            'Comparison references')
    for r in compare:
        require(re.fullmatch(r'https://mcdelivery\.co\.in/restaurants/[a-z-]+/'
                             + re.escape(r['ref']) + r'/[a-z0-9-]+', r['url']), r)
    require(sum(1 for _ in rows(HERE / 'cases.csv')) == len(cases) == len(links) == 18 and cases.keys() == {key(r) for r in links}, 'Case index')
    require(Counter(c['class'] for c in cases.values()) ==
            dict(priority=3, conflict=4, unanchored=3, other=8), 'Triage totals')
    require({k for k, c in cases.items() if c['class'] == 'conflict'} == {
        ('karnataka.html', 33), ('karnataka.html', 45), ('mh.html', 32), ('ts.html', 9)
    }, 'Conflict index')
    require(len(pages) == len({p['file'] for p in pages}) == 10 and pages[-1]['file'] == 'sw.xml'
            and sum(int(r['html_listings']) for r in pages[:-1]) == 240 and
            sum(int(r['with_coords']) for r in pages[:-1]) == 239, 'Page counts')
    for p in pages[:-1]:
        require(int(p['far']) == sum(f == p['file'] for f, _ in cases), p['file'])
    stops = historical_stops()
    raw = locations('inputs/world.csv.gz')
    require(len(stops) == 666 and len(raw) == 2011, 'Input snapshot')
    selected = {int(r['lineage_row']) for r in links}
    lineage = {r['row']: r for r in rows(DATA / 'lineage.csv.gz') if r['row'] in selected}
    holds = {r['id']: r for r in locations('review.csv.gz').values()}
    require(len(holds) == 505, 'Review snapshot')
    tags = Counter()
    close_groups = {}
    stop_ids = {s['id'] for s in stops.values()}
    if cache:
        markers = parse_pages(cache, pages, compare, stops)
        require(cases.keys() == {k for k, m in markers.items() if m['gap'] > 500}, 'Remote markers')
    for r in links:
        k = key(r)
        note = cases[k]
        original = raw[int(r['raw_row'])]
        match = lineage[int(r['lineage_row'])]
        active = stops[int(r['stop_row'])]
        require(all(original[t] == match[t] == r[t] for t in ('source', 'source_id')), k)
        require((match['id'], match['disposition']) == (r['group'], r['disposition']), k)
        require(active['id'] == r['stop_id'], k)
        separation = metres(point(original), point(active))
        require(f'{separation:.3f}' == r['raw_to_stop_m'], k)
        a, b = float(note['marker_to_raw_m']), float(note['marker_to_stop_m'])
        # Without the HTML only a consistency check is possible. Errors in
        # two distances rounded to millimetres total at most one millimetre.
        require(b > 500 and 0 <= a and abs(b-a) <= separation+.00101
                and separation <= b+a+.00101, k)
        tags['submetre' if a < 1 else 'near' if a <= 21 else 'remote'] += 1
        if a <= 21:
            require(a < 1 or a >= 16, k)
            h = holds[r['group']]
            require(r['group'] not in stop_ids, k)
            close_groups[r['group']] = h['reason']
            require(h['reason'] == r['disposition'] and point(h) == point(original)
                    and float(match['offset_m']) == 0, k)
            require(closest(point(h), stops)[1] == active['row'], k)
        else:
            require(a > 300, k)
        require((note['class'] == 'unanchored') == (a > 300 and note['class'] != 'conflict'), k)
        # RK Cineplex also passes the numerical screen, but the input
        # supplies no cinema name and #41 points to a different mall.
        passes = a < 1 and b > 2000 and int(holds[r['group']]['evidence']) >= 2
        require(passes == (k in PRIORITY or k == ('ts.html', 10)), k)
        require((note['class'] == 'priority') == (k in PRIORITY), k)
        if k in PRIORITY:
            require(original['updated'] == '2020-12-15' and
                    all(t in normalized(original['address']) for t in PRIORITY[k]), k)
        if k == ('gujarat.html', 30):
            require(all(t in normalized(active['address']) for t in ('gunjan', 'c7671')), k)
        if cache:
            m = markers[k]
            dist, number = closest(m['xy'], raw)
            require(int(note['line']) == m['line'] and number == original['row']
                    and m['stop'] == active['row'] and f'{dist:.3f}' == note['marker_to_raw_m']
                    and f"{m['gap']:.3f}" == note['marker_to_stop_m'], k)
    require(tags == dict(submetre=11, near=3, remote=4), tags)
    require(Counter(close_groups.values()) ==
            dict(unconfirmed=9, low_confidence=3, stale_or_undated=2), 'Review reasons')
    print('India v1.7.1, 18 cross-references: 11 under 1 m, 3 within 16–21 m, 4 over 300 m.')


def parse_pages(cache, pages, compare, stops):
    markers = {}
    for spec in pages:
        name = spec['file']
        buf = (cache / name).read_bytes()
        require(sha256(buf).hexdigest() == spec['sha256'], 'Snapshot changed: ' + name)
        text = buf.decode('utf-8', errors='replace')
        if name == 'sw.xml':
            lines = text.splitlines()
            ids = re.findall(r'<loc>https://mcdelivery\.co\.in/restaurants/[^/]+/(\d+)/', text)
            require(len(ids) == len(set(ids)) == 442, 'Restaurant paths')
            require(set(re.findall(r'<lastmod>(.*?)</lastmod>', text)) == {'2026-05-06'}, 'Dates')
            for c in compare:
                require(lines[int(c['xml_line'])-1].strip() == '<loc>'+c['url']+'</loc>', c)
            continue
        entries = list(MARKER.finditer(text))
        require(len(entries) == text.count('<li ') == text.count(" lat='") ==
                int(spec['html_listings']), name)
        count = 0
        for i, match in enumerate(entries, 1):
            lat, lon, title = match.groups()
            if not lat or not lon:
                require((name, i, title) == ('karnataka.html', 44, 'Ascendas Square Mall'), name)
                continue
            xy = (float(lat), float(lon))
            segment = text[text.rfind('<li', 0, match.start()):match.start()]
            address = re.search(r'<h2>(.*?)</h2>', segment, re.S)
            gap, stop = closest(xy, stops)
            markers[name, i] = dict(xy=xy, line=text.count('\n', 0, match.start())+1, gap=gap,
                                    stop=stop, address=address[1] if address else '')
            count += 1
        require(count == int(spec['with_coords']), name)
    positions = Counter(m['xy'] for m in markers.values())
    require(len(markers) == 239 and Counter(positions.values()) == {1: 233, 2: 3}, 'Marker counts')
    require(Counter(sum(metres(m['xy'], point(s)) <= 500 for s in stops.values())
                    for m in markers.values()) == {0: 18, 1: 207, 2: 14}, 'Nearby stop counts')
    for k, tokens in {**PRIORITY, ('gujarat.html', 31): ('gunjan', 'c7671'),
                      ('ts.html', 3): ('citycentre', 'banjara'),
                      ('ts.html', 9): ('36562', 'nagar')}.items():
        require(all(t in normalized(markers[k]['address']) for t in tokens), k)
    for first, second, sid, gap in [
            (('mh.html', 56), ('tn.html', 12), 'm-fd4f13fd6091e', '81.199'),
            (('mh.html', 57), ('ts.html', 16), 'm-ceab0fbab33bd', '9.505'),
            (('mh.html', 94), ('mh.html', 95), 'm-6a2c50e7d6d95', '72.324')]:
        a, b = markers[first], markers[second]
        require(a['xy'] == b['xy'] and stops[a['stop']]['id'] == sid
                and f"{a['gap']:.3f}" == gap, (first, second))
    for file, i, j, tokens, expected in (
            ('karnataka.html', 33, 45, ('im703', 'im701'), '1565.434'),
            ('mh.html', 32, 59, ('vnpuravmarg', 'chembureast', '400071'), '7079.885')):
        a, b = markers[file, i], markers[file, j]
        require(all(word in normalized(q['address'])
                    for q in (a, b) for word in tokens), file)
        require(f"{metres(a['xy'], b['xy']):.3f}" == expected, file)
    for k, sid, gap in [(('mh.html', 59), 'm-fbfd1eda8730c', '19.837'),
                        (('ts.html', 3), 'm-432713d7d30e2', '29.925'),
                        (('gujarat.html', 31), 'm-066ab514d2947', '3.395')]:
        require(stops[markers[k]['stop']]['id'] == sid and f"{markers[k]['gap']:.3f}" == gap, k)
    print('9 cached HTML pages: 240 entries, 239 geocoded, 236 positions. '
          'Verified 442 McDelivery IDs and 25 comparison links.')
    return markers


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pages', type=Path, help='Directory of previously saved HTML and sw.xml')
    audit(parser.parse_args().pages)
