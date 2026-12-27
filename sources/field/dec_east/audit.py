"""Rebuild reviewed building references. Only optional source checks require local caches."""
import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys

from shapely import LineString, Point, Polygon, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import accepted_name_hashes, check, local, norm
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from tools.revised_points import addition_id, validate, EXTRA
from tools.verify import distance


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


# Second road ID, east/west sign, north/south sign when stated in historical addresses.
JUNCTIONS = {
    1168335659: (536642961, 1, 1),
    1473779774: (1333785455, -1, -1),
    675437912: (208847095, 0, 0),
    701982352: (375495315, 1, 1),
}


def emit(path, fields, rows, write):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    data = f.getvalue().encode()
    if write:
        path.write_bytes(data)
    check(path.read_bytes() == data, path.name)


def maps(folder, meta, cache):
    for file, sha in meta['sha256'].items():
        path = folder / file
        if file.endswith('.json'):
            if not cache:
                continue
            path = cache / file
        check(hashlib.sha256(path.read_bytes()).hexdigest() == sha, file)
    tags = {r['source_id']: r for r in read(folder/'geometry.csv')}
    shapes = {k: from_wkt(r['wkt']) for k, r in tags.items()}
    check(all(s.is_valid for s in shapes.values()), 'Invalid geometry')
    check(all(r['snapshot'] in meta['overpass'] for r in tags.values()), 'Snapshot')
    if cache:
        for name, date in meta['overpass'].items():
            obj = json.loads((cache/(name+'.json')).read_bytes())
            check('remark' not in obj and obj['osm3s']['timestamp_osm_base'] == date, name)
            ways = {'way/'+str(it['id']): it for it in obj['elements'] if it['type'] == 'way'}
            if name == 'infill':
                for item in meta['cases']:
                    if item['host'] == item['building']:
                        continue
                    host = shapes['way/'+str(item['host'])]
                    members = []
                    for oid, obj in ways.items():
                        if obj.get('tags', {}).get('building') not in ('retail', 'commercial'):
                            continue
                        ring = [(p['lon'], p['lat']) for p in obj['geometry']]
                        if len(ring) >= 4 and ring[0] == ring[-1] and host.contains(Polygon(ring).centroid):
                            members.append(oid)
                    check(members == ['way/'+str(item['building'])], item['branch']+' commercial buildings')
            for key, row in tags.items():
                if row['snapshot'] != name:
                    continue
                way = ways[key]
                for prop in ('name', 'building', 'landuse', 'shop', 'highway', 'addr:street', 'addr:housenumber'):
                    check(row[prop] == way['tags'].get(prop, ''), key+' '+prop)
                constructor = LineString if row['highway'] else Polygon
                geo = constructor([(p['lon'], p['lat']) for p in way['geometry']])
                check(shapes[key].equals_exact(geo, 0), key)
    return tags, shapes


def verify_history(item, source, host, road, crossing):
    pages, counts, gift, event = source
    h = item['notice_name_sha256']
    page = pages[item['city'], item['page']]
    check(counts[h] == 1 and page[item['row']-1][0] == h, item['branch'])
    for key, data in [('campaign', event), ('gift', gift)]:
        ix = item[key+'_row']
        if not ix:
            continue
        check(digest(data[ix]) == item[key+'_sha256'], key)
        name, address = data[ix]
        check(h in set(accepted_name_hashes(name)), name)
        check([j for j, (n, _) in enumerate(data[1:], 1) if h in accepted_name_hashes(n)] == [ix], name)
        # Retain mapped and historical street names separately where a direction is absent.
        street = {536642984: '天长西路', 339944101: '攀枝花大道916号'}.get(item['road'], road)
        if crossing:
            alias = '南谯路' if crossing == '南譙中路' else crossing
            check(alias in address, name+' junction')
        if item['host'] == 556882085:
            check('仙台大街1228号' in norm(address), name)
        if item['host'] == 940728137:
            check('红旗大街469号' in norm(address), name)
        if item['host'] in (701982352, 1168335659):
            check('东北' in address, name)
        if item['host'] == 1473779774:
            check('西南' in address, name)
        check(norm(street) in norm(address), name+' street')
        check(norm(host) in norm(name.replace('麦当劳', '')+address), name+' host')
        if item['host'] == 482784485:
            check('东瀛路199号' in norm(address), name)


def run(folder=HERE):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true', help='Regenerate evidence.csv and extra.csv')
    cli.add_argument('--cache', type=Path, help='Local project source cache')
    cli.add_argument('--osm', type=Path, help='Directory containing original Overpass responses')
    cli.add_argument('--boundaries', type=Path, help='Local dec_city Parquet cache')
    args = cli.parse_args()
    meta = json.loads((folder/'snapshot.json').read_text())
    tags, shapes = maps(folder, meta, args.osm)
    src = ROOT/'sources/cn'
    cities = {r['city']:r for r in read(src/'disclosures.csv')}
    if args.cache:
        pages, counts = notices(args.cache/'field/cn-public', cities)
        sha = json.loads((src/'summary.json').read_text())[0]['table_sha256']
        gift = table(args.cache/'cn/card.html', sha, 4736)
        event = table(args.cache/'fields/chinam/campaign.html', CAMPAIGN, 5084)
    if args.boundaries:
        from sources.field.dec_city.audit import divisions
        areas = divisions(set(cities), args.boundaries, False)
    rows, proof = [], []
    expected = {'dec_east': (14, 12), 'dec_extra': (9, 9)}
    check((len(meta['cases']), len({i['city'] for i in meta['cases']})) == expected[folder.name], 'Totals')
    for item in meta['cases']:
        city, page, row = item['city'], item['page'], item['row']
        check(1 <= row <= 10 and 0 < 10*(page-1)+row <= int(cities[city]['rows']), city)
        branch, h = item['branch'], item['notice_name_sha256']
        check(public.sha('麦当劳'+branch+'餐厅') == h, branch)
        osm, host, road = ('way/'+str(item[p]) for p in ('building', 'host', 'road'))
        shape = shapes[osm]
        check(shape.geom_type == 'Polygon' and tags[osm]['building'] in ('commercial','retail','yes'), osm)
        check(shapes[host].contains(shape) and tags[host]['name'], host)
        check(tags[road]['highway'] and tags[road]['name'], road)
        name, street = tags[host]['name'], tags[road]['name']
        origin = shape.centroid
        gap = local(shape, origin).distance(local(shapes[road], origin))
        check(0 < gap < 125, street)
        crossing = ''
        if item['host'] in JUNCTIONS:
            oid, xsign, ysign = JUNCTIONS[item['host']]
            junction_id = 'way/'+str(oid)
            crossing = tags[junction_id]['name']
            cross = shapes[junction_id].intersection(shapes[road])
            check(tags[junction_id]['highway'] and crossing and cross.geom_type == 'Point', branch)
            check(local(cross, origin).distance(origin) < 350, branch+' junction')
            check((origin.x-cross.x)*xsign >= 0 and (origin.y-cross.y)*ysign >= 0, branch+' quadrant')
        if host == 'way/556882085':
            check(tags[osm]['addr:street'] == street and tags[osm]['addr:housenumber'] == '1228', host)
        if host == 'way/482784485':
            check(tags[osm]['addr:street'] == street and tags[osm]['addr:housenumber'] == '199号', host)
        if args.cache:
            verify_history(item, (pages, counts, gift, event), name, street, crossing)
        if args.boundaries:
            check(areas[city][0].contains(shapes[host]), city)
        pos = dict(lat=f'{origin.y:.7f}',lon=f'{origin.x:.7f}')
        check(shape.contains(Point(float(pos['lon']),float(pos['lat']))), osm)
        radius = max(distance(pos,dict(lon=x, lat=y))*1000 for x,y in shape.exterior.coords)
        check(0 < radius <= 200, 'Radius')
        history = '两期历史名单' if item['gift_row'] else '2023 年活动页'
        p = dict(brand='mcd', source='osm', source_id=osm, country='CN', city=city, **pos,
                 address=name+' · 近'+street, name='麦当劳 · '+branch, url=public.url(city,page),
                 second_url='https://www.openstreetmap.org/'+osm, precision='building',
                 action='add', flags='fieldcheck|building', radius_m=f'{radius:.1f}',
                 review_file=f'sources/field/{folder.name}/evidence.csv', review_id=osm,
                 basis=f'麦当劳公示第 {page} 页第 {row} 条、{history}、OSM 建筑和道路',
                 reason=item['note']+'仅取建筑质心，未核实铺位或营业状态。')
        p['id'] = addition_id(p)
        validate(p)
        rows.append(p)
        proof.append(dict(id=p['id'], city=city, source_id=osm, host=host, road=road,
                          road_gap_m=f'{gap:.1f}', notice_page=page, notice_row=row, notice_name_sha256=h,
                          gift_row=item['gift_row'] or '', gift_sha256=item['gift_sha256'],
                          campaign_row=item['campaign_row'], campaign_sha256=item['campaign_sha256']))
    check(len(rows) == len({x['notice_name_sha256'] for x in proof}), 'Repeated notice')
    check(all(distance(a,b) > 1 for a,b in itertools.combinations(rows,2)), 'Near another proposal')
    for label, path, key in [('nearest','revised/stops.csv','id'),('input','inputs/world.csv.gz','source_id')]:
        others = [r for r in read(ROOT/'data'/path) if r['brand']=='mcd' and r['country']=='CN']
        for p, e in zip(rows, proof):
            gap, ref = min((distance(p,r),r[key]) for r in others)
            check(gap > 1, 'Near another reference')
            e[label+'_km'], e[label+'_id'] = f'{gap:.6f}', ref
    emit(folder/'evidence.csv', list(proof[0]), proof, args.write)
    emit(folder/'extra.csv', EXTRA, sorted(rows,key=lambda p:p['id']), args.write)
    print(f'{len(rows)} building references across {len({r["city"] for r in rows})} disclosure areas.')


if __name__ == '__main__':
    run()
