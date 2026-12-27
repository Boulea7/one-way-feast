"""Check official references and rebuild building-only points for nine disclosure areas."""
import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import sys

from shapely import LineString, Point, Polygon, from_wkt
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import check, norm
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from tools.revised_points import addition_id, validate, EXTRA
from tools.verify import distance

# City, public notice position on page 1 and distinctive name, 2022 and 2023 row
# numbers (0 = no claim), building, optional host POI, road, place and assessment.
CASES = [
    ('大庆市', 1, '大庆龙凤新玛特', 2348, 3484, 1273423013, 2330174865, 224193048,
     '新玛特', '两期地址均指纬二路。大商新玛特节点在百货楼内，与另两处同名商场区分。'),
    ('大庆市', 2, '大庆萨尔图万达广场', 2355, 3531, 370256319, 0, 224192644,
     '万达', '公示和楼名均指萨尔图店。两期品牌地址均列步行街二层。'),
    ('大庆市', 6, '大庆让胡路区万达广场', 2353, 3649, 1324977564, 0, 295024497,
     '万达', '公示、历史店名和楼名均指让胡路万达。附近道路标中央南大街，旧表中的爱国路未核实。'),
    ('鄂尔多斯市', 4, '鄂尔多斯万达广场', 3279, 3038, 1380821270, 12919504747, 609836911,
     '万达', '两期地址均指鄂托克西街，东胜万达节点落在单栋楼内。二期开业后是否移铺未知。'),
    ('双鸭山市', 1, '双鸭山松江国际', 2406, 3572, 1147026819, 0, 545302905,
     '松江国际', '两期名单均指新兴大街松江国际购物中心。'),
    ('朝阳市', 1, '朝阳黄河路万达', 3116, 3589, 1305367111, 0, 746909937,
     '万达', '公示标黄河路，历史地址写朝阳大街。双塔区政府确认商场在两路交会处。'),
    ('锦州市', 1, '锦州万达', 3192, 3598, 764572306, 0, 250089224,
     '万达', '两期名单均指松山新区科技路，街旁商场同名。'),
    ('通化市', 1, '通化欧亚购物中心', 2694, 3708, 1125388278, 0, 555927727,
     '欧亚', '两期品牌地址均指滨江南路，区别于梅河口人民大街店。'),
    ('通化市', 2, '梅河口人民大街欧亚', 0, 0, 447417444, 0, 218470523,
     '欧亚', '公示写梅河口人民大街欧亚，商业楼名称和地址均标明人民大街。'),
    ('四平市', 2, '四平紫气大路万达1号门', 0, 0, 953908551, 0, 217967012,
     '万达', '公示明确写紫气大路万达，邻近同名道路。未采用一号门坐标。'),
    ('伊春市', 1, '伊春新兴大街伊青商厦', 0, 0, 835431661, 0, 621646118,
     '伊青商厦', '公示写新兴大街伊青商厦，楼名吻合，邻路标新兴中大街。'),
    ('七台河市', 1, '七台河东北亚广场', 0, 0, 584054663, 0, 439705708,
     '东北亚广场', '公示直接列东北亚广场，政务楼宇清单指山湖路，楼名与邻路均吻合。'),
]


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def emit(name, keys, records, write):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=keys, lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    value = out.getvalue().encode()
    path = HERE / name
    if write:
        path.write_bytes(value)
    check(value == path.read_bytes(), name)


def road_gap(shape, road):
    # Local equirectangular projection is used only for the short facade-to-road gap.
    x = 111200 * math.cos(math.radians(shape.centroid.y))
    def project(geom):
        return scale(geom, x, 111200, origin=shape.centroid)
    return project(shape).distance(project(road))


def compare_osm(path, snap, geo, shape):
    check(hashlib.sha256(path.read_bytes()).hexdigest() == snap['sha256']['places.json'], path.name)
    data = json.loads(path.read_text())
    check(data['osm3s']['timestamp_osm_base']==snap['overpass'], 'Overpass date')
    check(len(data['elements']) == len(geo), 'Feature count')
    for item in data['elements']:
        key = item['type']+'/'+str(item['id'])
        tags = item.get('tags', {})
        for tag in ('name','building','shop','landuse','highway','addr:street'):
            check(geo[key][tag.split(':')[-1]] == tags.get(tag,''), key+' '+tag)
        if item['type']=='node':
            geom = Point(item['lon'],item['lat'])
        else:
            constructor = LineString if tags.get('highway') else Polygon
            geom = constructor([(p['lon'],p['lat']) for p in item['geometry']])
        check(shape[key].equals_exact(geom,0), key)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--osm', type=Path, help='Check the original Overpass JSON response')
    cli.add_argument('--cache', type=Path, help='Check notices and two historical brand pages')
    cli.add_argument('--boundaries', type=Path, help='Check local dec_city Parquet ranges with pyarrow')
    cli.add_argument('--write', action='store_true', help='Rewrite local evidence and suggestions')
    args = cli.parse_args()
    snap = json.loads((HERE / 'snapshot.json').read_text())
    for file in ('places.ql','geometry.csv'):
        check(hashlib.sha256((HERE / file).read_bytes()).hexdigest() == snap['sha256'][file], file)
    geo = {r['source_id']:r for r in read(HERE / 'geometry.csv')}
    shape = {k:from_wkt(r['wkt']) for k,r in geo.items()}
    if args.osm:
        compare_osm(args.osm, snap, geo, shape)
    check(len(shape) == 54 and all(s.is_valid for s in shape.values()), 'Geometry')
    check(not any(geo['way/'+i]['building'] for i in ('1325474850','1569484345','466912128')),
          'Review nonbuilding controls')
    fx = shape['way/764572307']
    fx_gap = min(road_gap(fx,shape['way/'+i]) for i in ('218548551','798361451'))
    check(fx_gap > 220, 'Review Fuxin address')
    src = ROOT / 'sources/cn'
    cities = {r['city']:r for r in read(src/'disclosures.csv')}
    old = {r['city']:r for r in read(HERE.parent/'dec_city/revised.csv')}
    examined = {case[0] for case in CASES} | {'阜新市','盘锦市','铁岭市','松原市','白城市','鹤岗市'}
    check(len(examined) == 15 and sum(int(cities[c]['rows']) for c in examined) == 52,
          'Disclosure scope')
    check(all(old[c]['mcd'] == '0' and old[c]['notice_rows'] == cities[c]['rows'] for c in examined),
          'Baseline city comparison')
    if args.boundaries:
        from sources.field.dec_city.audit import divisions
        areas = divisions(set(cities), args.boundaries, False)
    if args.cache:
        pages, counts = notices(args.cache/'field/cn-public', cities)
        sha = json.loads((src/'summary.json').read_text())[0]['table_sha256']
        gift = table(args.cache/'cn/card.html', sha, 4736)
        campaign = table(args.cache/'fields/chinam/campaign.html', CAMPAIGN, 5084)
    rows, proof = [], []
    for city, row, branch, g, c, way, node, road, token, note in CASES:
        osm, street = 'way/'+str(way), 'way/'+str(road)
        poi = 'node/'+str(node) if node else ''
        h, gh, ch = snap['history'][city+'/'+str(row)]
        check(0 < row <= int(cities[city]['rows']), city)
        check(public.sha('麦当劳'+branch+'餐厅') == h and token in branch, branch)
        check(bool(g) == bool(gh) == bool(c) == bool(ch), 'Historical sources')
        if args.cache:
            check(counts[h]==1 and pages[city,1][row-1][0]==h, branch)
            if g:
                check(digest(gift[g])==gh and digest(campaign[c])==ch, 'Address digests')
                check(campaign[c][0]==branch+'餐厅' and city in gift[g][1], branch)
                address = norm(campaign[c][1])
                check(address and address in norm(gift[g][1]), branch)
                for source, ix in [(gift,g),(campaign,c)]:
                    check([j for j, (_,a) in enumerate(source[1:],1) if address in norm(a)
                           and city[:-1] in ''.join(source[j])]==[ix],
                          'Other matches for '+branch)
        s = shape[osm]
        check(geo[osm]['building'] in ('yes','commercial','retail') and s.geom_type=='Polygon', osm)
        check(geo[street]['highway'] and geo[street]['name'], street)
        gap = road_gap(s,shape[street])
        check(0 < gap < 120, street)
        if poi:
            check(geo[poi]['shop'] and [k for k,r in geo.items() if r['building']
                  and shape[k].contains(shape[poi])]==[osm], poi)
        host = geo[poi or osm]['name']
        check(token in host, host)
        if not g:
            # No historical address. Require a host name and street match,
            # except Qitaihe where the public municipal building register supplies the street.
            road_name = geo[street]['name'].replace('新兴中大街', '新兴大街')
            if city == '七台河市':
                check(road_name == '山湖路' and '东北亚广场' in branch, city)
            else:
                check(road_name in branch, branch)
        pos = dict(lat=f'{s.centroid.y:.7f}', lon=f'{s.centroid.x:.7f}')
        check(s.contains(Point(float(pos['lon']),float(pos['lat']))), osm)
        if args.boundaries:
            area, uid, _, _ = areas[city]
            check(uid == old[city]['division_area_id'] and area.contains(s), 'Outside '+city)
        radius = max(distance(pos,dict(lon=x,lat=y))*1000 for x,y in s.exterior.coords)
        check(0 < radius < 200, 'Unusually large footprint')
        basis = f'麦当劳公示第 1 页第 {row} 条' + ('、两期品牌名单' if g else '') + '、OSM 楼宇与道路'
        p = dict(brand='mcd', source='osm', source_id=osm, country='CN', city=city, **pos,
                 address=host+' · 近'+geo[street]['name'], name='麦当劳 · '+branch,
                 url=public.url(city,1), second_url='https://www.openstreetmap.org/'+osm,
                 precision='building', action='add', flags='fieldcheck|building', radius_m=f'{radius:.1f}',
                 review_file='sources/field/dec_north/evidence.csv', review_id=osm,
                 basis=basis, reason=note+'仅取楼宇质心，未核实铺位或营业状态。')
        p['id'] = addition_id(p)
        validate(p)
        rows.append(p)
        proof.append(dict(id=p['id'], city=city, source_id=osm, host_node=poi, road=street,
                          road_gap_m=f'{gap:.1f}', notice_page=1, notice_row=row, notice_name_sha256=h,
                          gift_row=g or '', gift_sha256=gh, campaign_row=c or '', campaign_sha256=ch))
    check(len({p['city'] for p in rows})==9 and len(rows)==len(snap['history'])==12,'Counts')
    check(min(distance(a,b) for a,b in itertools.combinations(rows,2)) > 1, 'Too close')
    for tag, path, key in [('nearest','revised/stops.csv','id'),('input','inputs/world.csv.gz','source_id')]:
        others = [p for p in read(ROOT/'data'/path) if p['brand']=='mcd' and p['country']=='CN']
        for p, e in zip(rows, proof):
            gap, candidate = min((distance(p,r),r[key]) for r in others)
            check(gap > 1, 'Review nearby records')
            e[tag+'_km'], e[tag+'_id'] = f'{gap:.6f}', candidate
    emit('evidence.csv', list(proof[0]), proof, args.write)
    emit('extra.csv', EXTRA, sorted(rows,key=lambda p:p['id']), args.write)
    print(f'12 references in 9 areas. Fuxin held at {fx_gap:.1f} m from checked road sections.')


if __name__ == '__main__':
    main()
