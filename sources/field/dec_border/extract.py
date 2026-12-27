"""Optional refresh of named OSM evidence. The public index changes over time."""
import csv
import sys
from pathlib import Path

from shapely import Point, box, from_wkt, union_all

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
csv.field_size_limit(1 << 24)

country = {'113071': 'FR', '13249272': 'AE', '1377284': 'IL', '18971209': 'TH',
           '2371819': 'FR', '2431399': 'BE', '6614169': 'PY', '7306867': 'PA'}
with open(ROOT/'data/revised/stops.csv', encoding='utf-8-sig') as source:
    places = {r['id']: (Point(float(r['lon']), float(r['lat'])), r['country']) for r in csv.DictReader(source)
              if 'inferred' in r['flags']}
out = []
for r in csv.DictReader(sys.stdin):
    area = r['area'].split('/')[-1]
    if area not in country:
        continue
    g = from_wkt(r['shape'])
    keys = [key for key, (p, c) in places.items() if c != country[area] and g.contains(p)]
    print(area, r['name'], keys)
    if keys:
        window = union_all([box(places[k][0].x-.015, places[k][0].y-.015,
                                places[k][0].x+.015, places[k][0].y+.015) for k in keys])
        out.append([area, r['name'], r['level'], country[area], g.intersection(window).wkt])
if len(out) != len(country):
    raise ValueError('The current index no longer matches the selected areas')
with open(HERE/'areas.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['relation', 'name', 'level', 'country', 'wkt'])
    w.writerows(sorted(out))
