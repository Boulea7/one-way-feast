"""Replay the v1.8.1 parcel sample and track the subsequent commercial-site decisions."""
import argparse
import hashlib
import itertools
import json
import math
import sys
from collections import defaultdict, Counter
from pathlib import Path

from shapely import LineString, Polygon, Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import accepted_name_hashes, check, local, norm
from sources.field.base181 import stops
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from sources.field.dec_east.audit import read, emit, maps
from tools.verify import distance

CONFLICTS = {900586606: '锦屏路', 331855225: '临平北大街', 278148410: '淮海东路'}
NOTES = {
    1482521891: '园区称谓与镇界口径不同，留待核实',
    526835901: '商业楼无门牌，两栋住宅可能含底商',
    301483749: '三个商业楼轮廓，未区分铺位',
    1473204473: '石浦镇南屏路195号，地块无门牌',
    1344074250: '同名场所，路口东北侧符合历史描述',
    1458470373: '历史地址指C座，未定位楼栋',
}


def way(i):
    return 'way/'+str(i) if i else ''


def check_osm(folder, meta, tags, shapes):
    # Scan returned ways only. A missing footprint is not evidence of an empty parcel.
    buildings = {}
    for key, date in meta['overpass'].items():
        file = key+'.json'
        raw = (folder/file).read_bytes()
        check(hashlib.sha256(raw).hexdigest() == meta['sha256'][file], file)
        doc = json.loads(raw)
        check('remark' not in doc and doc['osm3s']['timestamp_osm_base'] == date, file)
        ways = {way(e['id']):e for e in doc['elements'] if e['type']=='way'}
        for ref, obj in ways.items():
            attrs = obj.get('tags', {})
            pts = [(p['lon'],p['lat']) for p in obj.get('geometry', [])]
            if attrs.get('building') and len(pts) >= 4 and pts[0] == pts[-1]:
                buildings[ref] = Polygon(pts).centroid
        for ref, row in tags.items():
            if row['snapshot'] != key:
                continue
            obj = ways[ref]
            for k in row.keys() - {'source_id','snapshot','wkt'}:
                check(obj['tags'].get(k, '') == row[k], ref+' '+k)
            shape = LineString if row['highway'] else Polygon
            check(shapes[ref].equals_exact(shape([(p['lon'],p['lat']) for p in obj['geometry']]), 0), ref)
    for item in meta['cases']:
        ref = way(item['host'])
        if not tags[ref]['building']:
            members = {k for k,p in buildings.items() if shapes[ref].contains(p)}
            check(members == set(map(way,item['buildings'])), (ref,members))


def check_history(folder, items, tags, cities):
    pages, counts = notices(folder/'field/cn-public', cities)
    sha = json.loads((ROOT/'sources/cn/summary.json').read_text())[0]['table_sha256']
    tables = {'gift': table(folder/'cn/card.html', sha, 4736),
              'campaign': table(folder/'fields/chinam/campaign.html', CAMPAIGN, 5084)}
    for key, data in tables.items():
        found = defaultdict(set)
        for ix, (name, _) in enumerate(data[1:], 1):
            for h in accepted_name_hashes(name):
                found[h].add(ix)
        for item in items:
            h, host = item['notice_name_sha256'], item['host']
            check(counts[h] == 1 and pages[item['city'],item['page']][item['row']-1][0] == h, h)
            n = item[key+'_row']
            check(found[h] == ({n} if n else set()), (host,key))
            if not n:
                continue
            name, address = data[n]
            check(digest(data[n]) == item[key+'_sha256'], h)
            if key == 'gift' or not item['gift_row']:
                check(item['historical_area'] in name+address, host)
            check(norm(item['anchor']) in norm(name+address), host)
            street = tags[way(item['road'])]['name']
            check((norm(street) in norm(address)) == (host not in CONFLICTS), host)
            if host in CONFLICTS:
                check(CONFLICTS[host] in address, host)
            if item['crossing']:
                check(tags[way(item['crossing'])]['name'] in address, host)
            for token in {1473204473:['石浦镇','南屏路195号'], 1344074250:['东北角'],
                          526835901:['飞云江路17号'], 1458470373:['C座']}.get(host, []):
                check(token in address, host)


def check_boundaries(folder, items, shapes, cities):
    import pyarrow.parquet as pq
    from shapely import from_wkb
    from sources.field.dec_city.audit import PARTS, divisions
    areas = divisions(set(cities), folder, False)
    expected = {i['relation']:i['district'] for i in items}
    expected['r18186742@2'] = '石浦镇'
    polygons = {}
    for part in json.loads(PARTS.read_text()):
        source = pq.ParquetFile(folder/(str(part['index'])+'.parquet'))
        for group, *_ in part['rows']:
            for row in source.read_row_group(group, columns=['country','class','names.common','sources','geometry'],
                                              use_threads=False).to_pylist():
                if row['country'] != 'CN' or row['class'] != 'land':
                    continue
                primary = [r for r in row['sources'] if not r['property']]
                if not primary or primary[0]['record_id'] not in expected:
                    continue
                key = primary[0]['record_id']
                check(primary[0]['dataset'] == 'OpenStreetMap' and primary[0]['license']=='ODbL-1.0', key)
                check(dict(row['names']['common'])['zh'] == expected[key], key)
                polygons[key] = from_wkb(row['geometry'])
    for item in items:
        geo = shapes[way(item['host'])]
        check(areas[item['city']][0].contains(geo), item['city'])
        check(polygons[item['relation']].contains(geo.centroid), item['district'])
        if item['host'] == 1473204473:
            check(polygons['r18186742@2'].contains(geo.centroid), '石浦镇')


def coords(g):
    p = dict(lon=f'{g.centroid.x:.7f}', lat=f'{g.centroid.y:.7f}')
    check(g.contains(Point(float(p['lon']),float(p['lat']))), p)
    p['radius_m'] = math.ceil(max(1000*distance(p,dict(lon=x,lat=y)) for x,y in g.exterior.coords))
    return p


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    cli.add_argument('--cache', type=Path, help='Also verify source tables, maps and administrative boundaries')
    args = cli.parse_args()
    meta = json.loads((HERE/'snapshot.json').read_text())
    tags, shapes = maps(HERE, meta, None)
    items = meta['cases']
    cn = ROOT/'sources/cn'
    cities = {r['city']:r for r in read(cn/'disclosures.csv')}
    if args.cache:
        qa = args.cache/'qa/proof16'
        check_osm(qa/'cnmatch',meta,tags,shapes)
        check_history(args.cache,items,tags,cities)
        check_boundaries(qa/'city',items,shapes,cities)
    lookup = defaultdict(list)
    for row in read(cn/'notice-lookup.csv'):
        lookup[row['name_sha256']].append((row['city'],int(row['page']),int(row['row']),row['link_codes']))
    # Preserve the earlier screen. Its 15 candidate centres were added in a later batch.
    sites = HERE.parent / 'dec_sites'
    other = defaultdict(set)
    for name in ('review.csv','evidence.csv','cases.csv'):
        for path in (ROOT/'sources').rglob(name):
            if path.parent not in (HERE, sites):
                for row in read(path):
                    other[row.get('notice_name_sha256')].add(path.relative_to(ROOT).as_posix())
    previous = [r for r in stops() if r['brand']=='mcd']
    old_ids = {p['id'] for p in previous}
    added = {r['source_id']:r['id'] for stage in ('revised','fieldcheck')
             for r in read(ROOT/'data'/stage/'extra.csv') if r['id'] in old_ids}
    pools = {'route': previous, 'input': [r for r in read(ROOT/'data/inputs/world.csv.gz')
                                         if r['brand']=='mcd']}
    rows, buildings = [], []
    for field in ('host','notice_name_sha256','gift_row','campaign_row'):
        check(len({x[field] for x in items}) == len(items), field)
    for item in items:
        host, h = item['host'], item['notice_name_sha256']
        ref, road, cross = (way(item[f]) for f in ('host','road','crossing'))
        shape, street = shapes[ref], tags[road]['name']
        city, page, ix = item['city'], item['page'], item['row']
        check(lookup[h] == [(city,page,ix,'1')] and public.sha('麦当劳'+item['branch']+'餐厅') == h, h)
        check(norm(item['anchor']) in norm(tags[ref]['name']), ref)
        check(tags[road]['highway'] and street, road)
        point = shape.centroid
        pos = coords(shape)
        def gap(g, line):
            return local(g,point).distance(local(shapes[line],point))
        status = '已有' if ref in added else '相冲突' if host in CONFLICTS else '可能'
        check(other[h] == ({'sources/field/dec_east/evidence.csv'} if status=='已有' else set()), h)
        check(bool(tags[ref]['building']) == (status!='可能'), ref)
        if status == '可能':
            check(tags[ref]['landuse'] in ('retail','commercial') and item['gift_row'], ref)
            check(item['district']==item['historical_area'] or host==1482521891, ref)
            check(0 < gap(shape,road) < 80, road)
        if cross:
            joint = shapes[cross].intersection(shapes[road])
            check(tags[cross]['highway'] and joint.geom_type=='Point', cross)
            check(local(joint,point).distance(point) < 250, cross)
            if host == 1344074250:
                check(point.x > joint.x and point.y > joint.y, '东北角')
        for b in map(way,item['buildings']):
            check(tags[b]['building'] and shape.contains(shapes[b].centroid) and b not in added, b)
            buildings.append(dict(host=ref, building=b, kind=tags[b]['building'], **coords(shapes[b]),
                                  road=road, road_gap_m=f'{gap(shapes[b],road):.1f}'))
        note = {'已有':'dec_east 已收录','相冲突':'区县冲突，邻路与旧址不符',
                '可能':NOTES.get(host,'仅有地块，未定位楼栋')}[status]
        row = dict(status=status, city=city, landmark=tags[ref]['name'], host=ref,
                   shape='building' if tags[ref]['building'] else 'parcel', **pos,
                   historical_area=item['historical_area'], district=item['district'], relation=item['relation'],
                   history_street=CONFLICTS.get(host,street), road=road, street=street,
                   road_gap_m=f'{gap(shape,road):.1f}', center_road_m=f'{gap(point,road):.1f}',
                   crossing=cross, second_street=tags[cross]['name'] if cross else '',
                   second_gap_m=f'{gap(shape,cross):.1f}' if cross else '',
                   page=page, row=ix, gift_row=item['gift_row'] or '', campaign_row=item['campaign_row'],
                   notice_name_sha256=h, notice_url=public.url(city,page), note=note)
        for key, pool in pools.items():
            # Latitude alone bounds the great-circle distance by more than 111 km per degree.
            near = (r for r in pool if abs(float(r['lat'])-float(pos['lat'])) < 1)
            d, rid = min((distance(pos,r),r['id' if key=='route' else 'source_id']) for r in near)
            check(d < 110, ref)
            if status == '已有' and key=='route':
                check(rid==added[ref] and d < 0.001, ref)
            elif status != '相冲突':
                check(d > 1, ref)
            row[key+'_km'],row[key+'_id'] = f'{d:.6f}',rid
        rows.append(row)
    check(all(distance(a,b)>1 for a,b in itertools.combinations(rows,2)), 'nearby pair')
    counts = Counter(r['status'] for r in rows)
    check(counts == {'已有':2,'可能':15,'相冲突':3}, counts)
    for name, data in [('evidence',rows),('buildings',buildings)]:
        emit(HERE/(name+'.csv'), list(data[0]), data, args.write)
    cases = {r['id']:r for r in read(sites/'evidence.csv')}
    accepted = {r['source_id']:r for r in read(sites/'extra.csv') if r['brand']=='mcd'}
    follow = []
    for r in rows:
        host = r['host']
        if r['status'] != '可能':
            check(host not in accepted, 'Unexpected duplicate or rejected landmark ' + host)
            continue
        new = accepted[host]
        identity = cases[new['id']]
        check(new['id'] not in old_ids and new['precision'] == 'block'
              and all(str(r[k]) == new[k] for k in ['lat', 'lon', 'city', 'radius_m'])
              and identity['notice_name_sha256'] == r['notice_name_sha256']
              and (identity['notice_page'], identity['notice_row']) == (str(r['page']), str(r['row'])), host)
        follow.append(dict(city=r['city'], landmark=r['landmark'], host=host,
                           case=identity['case'], id=new['id'], flags=new['flags'],
                           prior_km=r['route_km'], prior_id=r['route_id'], notice_url=r['notice_url']))
    check(len(follow) == len({v['id'] for v in follow}) == 15, 'Parcel follow-up')
    emit(HERE/'followup.csv', list(follow[0]), follow, args.write)
    print('v1.8.1', dict(counts), 'v1.9.0 另批收录地块参考点', len(follow))


if __name__ == '__main__':
    run()
