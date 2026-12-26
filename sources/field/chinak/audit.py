"""Rebuild the second mainland KFC field review from local public inputs."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
import math
from pathlib import Path
from urllib.parse import quote

import numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely import Point, from_wkt
from shapely import transform

HERE = Path(__file__).resolve().parent
R = 6371.0088
CODES = dict(zip('js zj gd ah fj hn sh ha sd sn bj cq ln jx xj'.split(),
                 '江苏 浙江 广东 安徽 福建 湖南 上海 河南 山东 陕西 北京 重庆 辽宁 江西 新疆'.split()))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def rows(file):
    with (gzip.open if file.suffix == '.gz' else open)(file, 'rt', encoding='utf-8', newline='') as fp:
        yield from csv.DictReader(fp)


def xyz(stops):
    lat, lon = np.radians([(float(p['lat']), float(p['lon'])) for p in stops]).T
    return R * np.array([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)]).T


def km(chord):
    return 2 * R * math.asin(min(1, chord/(2*R)))


def links(data, ids, base_ids):
    groups = {(p['source'],p['source_id']):p['id'] for p in rows(data/'lineage.csv.gz')
              if p['id'] in ids or p['id'] in base_ids}
    choices = defaultdict(list)
    old = []
    for p in rows(data/'inputs/world.csv.gz'):
        k = groups.get((p['source'],p['source_id']))
        if k in base_ids:
            old.append(p)
        elif k in ids:
            choices[k].append(p)
    check(bool(old), 'No raw KFC collection')
    return choices, cKDTree(xyz(old))


def location(row, group):
    options = [p for p in group if p['source'] in ('fsq','overture') and
               all(row[k] == p[k] for k in ('brand','country','lat','lon'))]
    check(bool(options), row['id']+' not traceable')
    return min(options, key=lambda p: (p['source'], p['source_id']))


def measure(row, case, shapes):
    """Distances to the local lines or polygons, in a WGS84 azimuthal equidistant projection."""
    key = case['review_id']
    point = Point(float(row['lon']),float(row['lat']))
    proj = Transformer.from_crs('EPSG:4326', f'+proj=aeqd +lat_0={point.y} +lon_0={point.x} '
                                '+ellps=WGS84 +units=m +no_defs', always_xy=True)
    def geo(k):
        g = shapes[k]
        return g, transform(g,proj.transform,interleaved=False).distance(Point(0,0))
    g, gap = geo(case['primary'])
    kind = case['grade']
    if kind == '面内':
        check(g.area > 0 and g.contains(point) and gap < .01, key+' containment')
    elif kind == '近场':
        check(g.area > 0 and not g.covers(point) and 0 < gap < 65, key+' nearby')
    elif kind == '道路':
        check(g.geom_type == 'LineString' and gap < 65, key+' road')
        check(case['match'] in row['address']+row['city']+row['name'], key+' road clue')
    else:
        check(kind == '暂缓', key+' unexpected grade')
    gap2 = ''
    if case['secondary']:
        second, gap2 = geo(case['secondary'])
        if kind != '暂缓':
            check(gap2 < 215, key+' second reference')
            if case['regional_id'] == 'CHS293':
                check(second.contains(point), key+' check building 17')
            if case['regional_id'] == 'ZGZ188':
                check(second.interpolate(second.project(point)).x < point.x, key+' east side')
        gap2 = f'{gap2:.1f}'
    return f'{gap:.1f}', gap2


def review(root):
    data = root/'data'
    cases = list(rows(HERE/'cases.csv'))
    ids = {c['review_id'] for c in cases}
    check(len(ids) == len(cases), 'Repeated candidate')
    shapes = {p['osm']:from_wkt(p['wkt']) for p in rows(HERE/'features.csv')}
    check(all(g.is_valid for g in shapes.values()), 'Invalid geometry')
    check(set(shapes) == {c[k] for c in cases for k in ('primary','secondary') if c[k]}, 'Feature set mismatch')
    regional = {p['id']: p for p in rows(root/'sources/regional/cn-kfc.csv')}
    candidates = {p['id']:p for p in rows(data/'review.csv.gz')
                  if p['brand']=='kfc' and p['country']=='CN'}
    base = [p for p in rows(data/'stores.csv') if p['brand']=='kfc']
    old_sources, raw = links(data, ids, {p['id'] for p in base})
    # Keep nearest_id relative to the original film for comparability with the other markets.
    base_tree = cKDTree(xyz(base))
    previous = {r['id'] for r in rows(data/'records/review.csv')
                if r['directory'] in ('cnroad','india','vietnam','colombia')}
    check(len(previous)==140, 'Four-market seed changed')
    before = base + [p for p in rows(data/'updates/extra.csv') if p['brand']=='kfc']
    before += [p for p in rows(data/'records/extra.csv') if p['id'] in previous and p['brand']=='kfc']
    check(len(before)==24229, 'Expected the 66,018-point edition')
    previous_tree = cKDTree(xyz(before))
    check(not ids.intersection(q['review_id'] for q in rows(data/'records/review.csv')
                               if q['id'] in previous), 'Selected a previous addition')
    test = {q['regional_id'] for q in rows(root/'sources/cnroad/review.csv') if q['regional_id']}
    output = []
    for case in cases:
        key, code = case['review_id'], case['regional_id']
        p = candidates[key]
        src = location(p, old_sources[key])
        hint = regional[code]
        check(hint['decision']=='restaurant_name' and case['match'] in hint['name'], key+' identity')
        check(hint['license']=='https://creativecommons.org/licenses/by/4.0/', key+' attribution')
        v = xyz([p])[0]
        nearest, i = base_tree.query(v)
        prime, j = previous_tree.query(v)
        check(km(float(np.linalg.norm(v - xyz([hint])[0]))) < 1.5, key+' outside area')
        if case['grade']!='暂缓':
            check(code not in test, key+' repeated regional ID')
            test.add(code)
            check(min(km(prime),km(raw.query(v)[0]))>1., key+' near a prior point')
        province, city = case['province'],case['city']
        check(city.endswith('市') and hint['region_zh']==CODES.get(province,'浙江'), key+' region')
        if province == '-':
            check(code=='HZH163' and hint['name']==p['address'], key+' exact name')
            basis, url = 'KFC 目录 '+code, 'https://bizlocationdb.com/data/kfc'
        else:
            check(province in CODES, key+' province')
            basis = 'Drive Thru Index · '+code
            url = 'https://drivethruindex.com/restaurants/cn/'+province+'/'+quote(city[:-1])+'/kfc-'+code
        gap, gap2 = measure(p,case,shapes)
        site = case['address']
        output.append(dict(decision='hold' if case['grade']=='暂缓' else 'propose', review_id=key,
                           brand='kfc',lat=p['lat'],lon=p['lon'],country='CN',city=city,address=site,
                           name='肯德基 · '+site,url=url,note=case['note'],source=src['source'],
                           source_id=src['source_id'],basis=basis,nearest_id=base[i]['id'],
                           nearest_km=f'{km(nearest):.6f}',prior_id=before[j]['id'],prior_km=f'{km(prime):.6f}',
                           reason=p['reason'],updated=src['updated'],regional_id=code,grade=case['grade'],
                           osm_url='https://www.openstreetmap.org/'+case['primary'],gap_m=gap,
                           second_url=('https://www.openstreetmap.org/'+case['secondary']) if gap2 else '',
                           second_m=gap2))
    proposed = [p for p in output if p['decision']=='propose']
    pair = min(cKDTree(xyz(proposed)).query(xyz(proposed),k=2)[0][:,1])
    check(km(pair)>1., 'Proposed points closer than 1 km')
    print(len(candidates),'mainland KFC groups before the first supplement.')
    print(len(shapes),'features,',len(output),'cases,',len(proposed),'propose,',len(output)-len(proposed),'hold')
    print('Minimum proposed pair %.6f km' % km(pair))
    print('Proposed', Counter(p['grade'] for p in proposed), Counter(p['source'] for p in proposed))
    return output


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=HERE.parents[2])
    cli.add_argument('--output', type=Path, help='Write a fresh review instead of comparing.')
    args = cli.parse_args()
    output = review(args.root)
    buf = io.StringIO(newline='')
    w = csv.DictWriter(buf,output[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(output)
    contents = buf.getvalue().encode()
    if args.output:
        args.output.write_bytes(contents)
    else:
        check((HERE/'review.csv').read_bytes()==contents, 'Review table changed')


if __name__=='__main__':
    main()
