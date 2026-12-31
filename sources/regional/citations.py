"""Which station actually cites a mainland KFC directory number?

Citations describe the published evidence. They do not promote a directory
cell to a route coordinate, assign unnamed shops by proximity, or assert
that any of the restaurants are currently open.
"""

import argparse
import bisect
from collections import Counter
import csv
import io
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from tools.extra import deliver
from tools.verify import expect

REGISTRY = HERE / 'cn-kfc.csv'
STATIONS = ROOT / 'data/fieldcheck/stops.csv'
METRES = 6371008.8
# Extract only standalone, case-sensitive directory numbers. A neighbouring
# outlet can appear in the source URL list or reasoning, so use neither.
CODE = re.compile(r'(?<![0-9A-Za-z])[A-Z]{2,4}[0-9]{2,5}(?![0-9A-Za-z])')
HEADER = ('code', 'region', 'station_id', 'kfc_seq', 'both_seq', 'precision',
          'check', 'cited_m', 'nearest_id', 'nearest_kfc_seq', 'nearest_m',
          'between_m', 'different', 'station_line', 'directory_line')


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        for n, row in enumerate(csv.DictReader(source), 2):
            yield n, row


def metres(a, b):
    p, q, u, v = map(math.radians, map(float, (a['lat'], b['lat'], a['lon'], b['lon'])))
    squared = math.sin((p-q)/2)**2 + math.cos(p)*math.cos(q)*math.sin((u-v)/2)**2
    return 2*METRES*math.asin(min(1., math.sqrt(squared)))


def linked(stations, roster):
    matches = {}
    for line, r in stations:
        if (r['brand'], r['country']) != ('kfc', 'CN'):
            continue
        ids = set(CODE.findall(r['basis'])) & roster.keys()
        if not ids:
            continue
        expect(len(ids) == 1, 'Ambiguous citation in ' + r['id'])
        code = ids.pop()
        expect(code not in matches, 'Repeated citation ' + code)
        matches[code] = (line, r)
    return matches


def compare(stations, roster):
    citations = linked(stations, roster)
    route = sorted((float(r['lat']), int(r['single_seq']), r)
                   for _, r in stations if r['brand'] == 'kfc')
    latitudes = [p for p, _, _ in route]
    for code, (n, r) in sorted(citations.items()):
        dline, origin = roster[code]
        distance = metres(origin, r)
        # Great-circle distance cannot be shorter than latitude separation.
        # Culling by the cited station's actual distance (plus 1 cm to keep
        # endpoint ties) also tests candidates outside the mainland.
        span = math.degrees((distance + .01) / METRES)
        lat = float(origin['lat'])
        lo = bisect.bisect_left(latitudes, lat-span)
        hi = bisect.bisect_right(latitudes, lat+span)
        d, seq, nearest = min((metres(origin, point), index, point)
                              for _, index, point in route[lo:hi])
        expect(d <= distance, 'Inconsistent nearest distance for ' + code)
        yield (code, origin['region_zh'], r['id'], int(r['single_seq']), int(r['both_seq']),
               r['precision'], int('check' in r['flags'].split('|')), f'{distance:.3f}',
               nearest['id'], seq, f'{d:.3f}', f'{metres(r, nearest):.3f}',
               int(r['id'] != nearest['id']), n, dline)


def render():
    stations = list(rows(STATIONS))
    roster = {r['id']: (n, r) for n, r in rows(REGISTRY)}
    links = list(compare(stations, roster))
    diff = [p for p in links if p[12]]
    types = Counter(p[5] for p in links)
    cells = Counter((roster[c][1]['lat'], roster[c][1]['lon']) for c, *_ in links)
    expect(len(roster) == 15725, 'Directory count')
    expect(len(stations) == 67458 and len(links) == 600 and len(diff) == 55, 'Citation counts')
    expect(types == {'poi': 66, 'building': 256, 'block': 278}, 'Precision split')
    expect(len(cells) == 591 and sum(p[6] for p in links) == 331, 'Grid or caution count')
    expect(all(float(p[7]) < 1364 for p in links), 'Revisit an outlying citation')
    stream = io.StringIO(newline='')
    out = csv.writer(stream, lineterminator='\n')
    out.writerow(HEADER)
    out.writerows(links)
    print(f'{len(links)} explicit directory citations, {len(cells)} cells, '
          f'{len(diff)} with a different nearest KFC station')
    return stream.getvalue().encode('utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    deliver(HERE / 'citations.csv', render(), parser.parse_args().write)
