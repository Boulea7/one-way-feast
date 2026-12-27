"""Repeat the national commercial-place screen against original local snapshots. No network."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from scipy.spatial import cKDTree
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import sha
from sources.cnroad.audit import accepted_name_hashes, check, km, local, norm, xyz
from sources.field.chinam.audit import CAMPAIGN, notices, table
from sources.field.dec_city.audit import divisions
from sources.field.dec_east.audit import read


def directory(cache, cities):
    pages, counts = notices(cache/'field/cn-public', cities)
    current = {h: city for (city, _), lines in pages.items() for h, _, _ in lines if counts[h] == 1}
    first = json.loads((ROOT/'sources/cn/summary.json').read_text())[0]
    gift = table(cache/'cn/card.html', first['table_sha256'], 4736)
    event = table(cache/'fields/chinam/campaign.html', CAMPAIGN, 5084)
    history = defaultdict(list)
    for items in [gift, event]:
        matches = defaultdict(list)
        for name, address in items[1:]:
            hits = {h for h in accepted_name_hashes(name) if h in counts}
            if len(hits) == 1 and (h := next(iter(hits))) in current:
                matches[h].append((norm(name), norm(re.sub(r'\d{7,}', '', address))))
        for h, rows in matches.items():
            if len(rows) == 1:
                history[h].append(rows[0])
    return current, history


def places(files, areas):
    # Keep only points/centroids within exactly one disclosure area.
    cities = list(areas)
    index = sh.STRtree([areas[c][0] for c in cities])
    by_city = defaultdict(dict)
    skip = re.compile(r'麦当劳|餐厅|便利店|停车场|药房|菜场|超市$|医院$|公交|地铁|高中|学校|广场舞|[路街巷弄]$|[0-9]号$')
    csv.field_size_limit(10_000_000)
    for ix, file in enumerate(files):
        for row in read(file):
            name = norm(row['name'])
            if len(name) < 4 or not re.search('[一-龥]', name) or skip.search(name):
                continue
            if ix >= 2 and not row['coord'].startswith(('POLYGON','MULTIPOLYGON')):
                continue
            geo = sh.from_wkt(row['coord'])
            if not geo.is_valid or geo.is_empty:
                continue
            center = geo.centroid
            if ix >= 2 and not (73 < center.x < 136 and 18 < center.y < 55):
                continue
            ids = index.query(center, predicate='within')
            if len(ids) == 1:
                city = cities[ids[0]]
                code = row['place'].split('org/')[-1]
                by_city[city].setdefault(code, (name, geo))
    return by_city


def match(places, current, history):
    # Count each public name / OSM object pair once, even with several matching texts.
    candidates = defaultdict(set)
    for city, group in places.items():
        for code, (name, _) in group.items():
            candidates[city, name].add(code)
    hits = defaultdict(Counter)
    for h, rows in history.items():
        for title, address in rows:
            for field, text in [('title', title), ('address', address)]:
                found = set()
                for i in range(len(text)):
                    for j in range(i+4, len(text)+1):
                        found.update(candidates.get((current[h], text[i:j]), ()))
                for code in found:
                    hits[h, code][field] += 1
    for (city, name), objects in candidates.items():
        root = city.removesuffix('市')
        for body in {name, name.removeprefix(root)}:
            if len(body) < 4:
                continue
            for prefix in {city, root, ''}:
                for end in ['餐厅','店餐厅','得来速餐厅','分店','店','DT餐厅']:
                    h = sha('麦当劳'+prefix+body+end)
                    if current.get(h) == city:
                        for code in objects:
                            hits[h, code]['current'] = 1
    return hits


def distances(points, file):
    records = [r for r in read(ROOT/'data'/file) if r['brand'] == 'mcd']
    dist, _ = cKDTree(xyz(records)).query(points)
    return np.array([round(km(d), 3) for d in dist])


def small_enough(shape):
    p = shape.centroid
    if shape.geom_type not in ('Polygon','MultiPolygon') or not shape.contains(p):
        return False
    hull = local(shape.convex_hull, p)
    return round(max(math.hypot(x-p.x, y-p.y) for x,y in hull.exterior.coords)) <= 200


def screen(cache):
    area = cache/'qa/proof16'
    files = [cache/'zh-open'/f for f in ['mall.csv','retail.csv']]
    files += [area/'cnmatch'/f for f in ['mosaic.csv','merged.csv']]
    cities = {r['city']: r for r in read(ROOT/'sources/cn/disclosures.csv')}
    current, history = directory(cache, cities)
    groups = places(files, divisions(set(cities), area/'city', False))
    hits = match(groups, current, history)
    prior = {r['notice_name_sha256'] for d in ['cnroad','cnmalls','field/chinam']
             for r in read(ROOT/'sources'/d/'review.csv') if r['notice_name_sha256']}
    name_freq, feature_freq = Counter(h for h, _ in hits), Counter(k for _, k in hits)
    pairs = [(h,k) for h,k in hits if name_freq[h] == feature_freq[k] == 1 and h not in prior]
    shapes = [groups[current[h]][k][1] for h,k in pairs]
    points = xyz([dict(lon=s.centroid.x, lat=s.centroid.y) for s in shapes])
    new = distances(points, 'revised/stops.csv') > 1
    novel = distances(points, 'inputs/world.csv.gz') > 1
    ids = [i for i,s in enumerate(shapes) if new[i] and small_enough(s)]
    ds, _ = cKDTree(points[ids]).query(points[ids], k=2)
    stages, selected = {}, Counter()
    # Review counts are a subset of this screen. Some other batches separately review shared leads.
    chosen = {r['notice_name_sha256']: r['host'] for d in (HERE, HERE.parent/'dec_extra')
              for r in read(d/'evidence.csv')}
    for i, (_, d) in zip(ids, ds):
        if not novel[i] or round(km(d), 3) < 1:
            continue
        h, code = pairs[i]
        evidence = hits[h, code]
        if evidence['address'] == 2 or (evidence['address'] and (evidence['title'] or evidence['current'])):
            group = 'address'
        elif evidence['current']:
            group = 'title'
        else:
            group = 'partial'
        stages[h] = group
        if chosen.get(h) == code:
            selected[group] += 1
    check(sum(selected.values()) == len(chosen) == 23, 'Selection mismatch')
    return dict(sha256={p.name: sha256(p.read_bytes()).hexdigest() for p in files},
                notice_rows=sum(int(c['rows']) for c in cities.values()), historical_links=len(history),
                areas=len(groups), features=sum(len(g) for g in groups.values()), hit_rows=len(name_freq),
                unambiguous=len(pairs), outside_revised=int(sum(new)), outside_both=int(sum(new & novel)),
                screened=len(stages), by_evidence=Counter(stages.values()),
                with_history=sum(h in history for h in stages), retained=selected)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, required=True)
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    report = screen(args.cache)
    file = HERE/'screening.json'
    if args.write:
        file.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    check(json.loads(file.read_bytes()) == report, 'Screening result differs')
    print(report)
