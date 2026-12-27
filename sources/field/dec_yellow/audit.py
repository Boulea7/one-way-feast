"""Rebuild McDonald's building references and validate brand and boundary evidence offline."""

import argparse
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys

from shapely import LineString, Point, Polygon, from_wkt, to_wkt
from shapely.ops import linemerge

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import check, norm
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from sources.field.dec_north.audit import read, road_gap
from tools.revised_points import addition_id, validate, EXTRA
from tools.verify import distance

# City, first-page row, branch, two history rows, building ID, optional site ID,
# street, distinctive shopping centre text and reviewer assessment.
CASES = [
    ('沧州市', 5, '沧州荣盛国际购物广场', 2160, 3000, 'relation/21855923', 0, 653695086,
     '荣盛', '两期地址均指黄河西路。三段外边线闭合为单栋商场。'),
    ('邯郸市', 4, '邯郸万达广场', 2168, 3063, 'way/1187766611', 1187766612, 136094333,
     '万达', '两期地址均指陵园路交口，万达用地内只有一栋已绘商业楼。'),
    ('安阳市', 4, '安阳文峰万达', 0, 0, 'way/819703097', 0, 670390787,
     '万达', '公示写文峰万达。中华路旁万达楼宇位于文峰区，区别于龙安店。'),
    ('鹤壁市', 1, '鹤壁万达广场', 2264, 4806, 'way/697081395', 697081396, 696268504,
     '万达', '两期地址均指闽江路、华夏南路。两路交会处万达用地内只有一栋已绘楼宇。'),
    ('三门峡市', 1, '三门峡湖滨万达', 2287, 4796, 'way/980469326', 481490605, 1576712534,
     '万达', '两期名单均列湖滨万达。与商场用地相交的唯一楼宇约 96% 落在其内。'),
    ('商丘市', 1, '商丘睢阳万达广场', 2290, 4807, 'way/642484672', 1526694834, 234432743,
     '万达', '两期地址均指北海路与归德路，睢阳万达范围内商场英文名相符。'),
    ('商丘市', 2, '商丘港汇万达广场', 2288, 4836, 'way/1534302729', 1010486300, 1191712661,
     '万达', '两期地址均指陇海路与凯旋路。港汇万达用地内仅一栋已绘楼宇，范围较大。'),
    ('吕梁市', 2, '孝义万达广场', 3503, 2411, 'way/1513010524', 0, 401685907,
     '万达', '两期地址均指大众路与新安街。选用孝义市内的万达，区别于吕梁市区。'),
    ('朔州市', 1, '朔州万达广场', 3506, 2409, 'way/1586357720', 0, 536087549,
     '万达', '两期地址均指怡西路与鄯阳西街，商场邻近两路。'),
    ('运城市', 2, '运城万达广场', 3538, 2373, 'way/516653665', 0, 514262745,
     '万达', '两期品牌地址均列万达一楼，礼品卡表标盐湖区。'),
    ('巴彦淖尔市', 1, '巴彦淖尔维多利万悦城', 3266, 3056, 'way/1305486253', 0, 1223499899,
     '万悦城', '两期地址均指新华西街与水源路附近，楼名为维多利万悦城。'),
    ('巴彦淖尔市', 2, '巴彦淖尔维多利摩尔城', 0, 0, 'way/995448092', 0, 775672252,
     '维多利摩尔城', '公示直接列维多利摩尔城，与胜利路旁楼名一致，区别于万悦城。'),
    ('赤峰市', 7, '赤峰众联广场', 0, 0, 'way/1138676128', 0, 555894943,
     '众联广场', '公示和商场建筑名均写众联广场，区别于附近的摩尔城。'),
    ('通辽市', 1, '通辽万达广场', 3311, 2978, 'way/720436016', 0, 1508781458,
     '万达', '两期地址均写西拉木伦大街，与商场邻路一致。'),
    ('汉中市', 2, '汉中新城吾悦', 3544, 2833, 'way/762445574', 0, 1272807815,
     '吾悦', '两期地址均写西新街附近吾悦广场，旧表分栋编号未单独核实。'),
    ('商洛市', 1, '商洛万达广场', 0, 0, 'way/1593709414', 0, 387678096,
     '万达', '公示列商洛万达，商州区同名楼内两个商洛万达商场节点坐标相同，只计一次。'),
    ('滨州市', 1, '滨州万达', 3319, 4167, 'way/1058732028', 0, 522540903,
     '万达', '两期地址均指渤海十一路西侧万达。未把原始候选中邻近的记录另计。'),
    ('德州市', 1, '德州万达', 3322, 4174, 'way/1132673304', 0, 343253585,
     '万达', '两期地址均指湖滨南大道，区别于公示中的齐河万达。'),
]
SCOPE = ('沧州市 邯郸市 安阳市 鹤壁市 开封市 三门峡市 商丘市 驻马店市 晋城市 吕梁市 朔州市 运城市 '
         '阿拉善盟 巴彦淖尔市 赤峰市 呼伦贝尔市 通辽市 乌海市 乌兰察布市 锡林郭勒盟 兴安盟 安康市 汉中市 '
         '商洛市 渭南市 延安市 滨州市 德州市').split()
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


def geometry(items):
    result = []
    for item in items:
        t = item['tags']
        def line(e):
            return [(p['lon'], p['lat']) for p in e['geometry']]
        key = f"{item['type']}/{item['id']}"
        if item['type'] == 'relation':
            check(key == 'relation/21855923' and all(m['role'] == 'outer' for m in item['members']), key)
            ring = linemerge([LineString(line(m)) for m in item['members']])
            check(ring.is_ring, 'Open ring')
            s = Polygon(ring)
        elif item['type'] == 'node':
            s = Point(item['lon'], item['lat'])
        elif t.get('highway'):
            s = LineString(line(item))
        else:
            check(item['nodes'][0] == item['nodes'][-1], key)
            s = Polygon(line(item))
        attrs = {k:t.get(k, '') for k in ('name','name:en','building','shop','landuse','highway')}
        result.append(dict(source_id=key, **attrs, wkt=to_wkt(s, rounding_precision=7)))
    return sorted(result, key=lambda e:e['source_id'])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--osm', type=Path, help='Check local Overpass response directory')
    cli.add_argument('--cache', type=Path, help='Check notices and two historical brand pages')
    cli.add_argument('--boundaries', type=Path, help='Check local dec_city Parquet ranges with pyarrow')
    cli.add_argument('--write', action='store_true', help='Rewrite local evidence and suggestions')
    args = cli.parse_args()
    snap = json.loads((HERE / 'snapshot.json').read_text())
    for file in ('selection.ql','adm.ql','geometry.csv'):
        check(hashlib.sha256((HERE / file).read_bytes()).hexdigest() == snap['sha256'][file], file)
    geo = {r['source_id']:r for r in read(HERE / 'geometry.csv')}
    shape = {k:from_wkt(r['wkt']) for k,r in geo.items()}
    check(len(shape)==72 and all(s.is_valid for s in shape.values()), 'Geometry')
    if args.osm:
        for name in ('selection.json', 'district.json'):
            check(hashlib.sha256((args.osm/name).read_bytes()).hexdigest() == snap['sha256'][name], name)
        raw = json.loads((args.osm/'selection.json').read_text())
        check(geometry(raw['elements']) == list(geo.values()), 'OSM geometry')
        district = json.loads((args.osm/'district.json').read_text())
        adm = [[r['id']-3600000000, r['tags'].get('name:zh',r['tags']['name'])] for r in district['elements']]
        check(adm == snap['areas_checked'], 'Area IDs')
    districts = ('文峰区','孝义市','红山区','商州区','湖滨区','盐湖区')
    check(tuple(a[1] for a in snap['areas_checked']) == districts, 'Districts')
    district_ways = (819703097,1513010524,1138676128,1593709414,980469326,516653665)
    district_ids = {}
    for way, line, (rel, district) in zip(district_ways, (HERE/'adm.ql').read_text().splitlines()[1:], snap['areas_checked']):
        a,b = map(float, line.split('(')[1].split(')')[0].split(','))
        key = 'way/'+str(way)
        check(shape[key].contains(Point(b,a)), district)
        district_ids[key] = 'relation/'+str(rel)
    src = ROOT / 'sources/cn'
    cities = {r['city']:r for r in read(src/'disclosures.csv')}
    old = {r['city']:r for r in read(HERE.parent/'dec_city/revised.csv')}
    examined = set(SCOPE)
    check(len(examined)==28 and sum(int(cities[c]['rows']) for c in examined)==98, 'Scope')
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
    for site in ('way/1416698126','way/659491538'):
        check(sum(bool(r['building']) and shape[site].intersects(shape[k])
                  for k,r in geo.items()) > 1, 'Ambiguous site')
    rows, proof = [], []
    for city, row, branch, g, c, osm, site, road, token, note in CASES:
        street = 'way/'+str(road)
        parcel = 'way/'+str(site) if site else ''
        h, gh, ch = snap['history'][city+'/'+str(row)]
        check(city in examined, city)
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
                           and (city[:-1] in ''.join(source[j]) or branch in source[j][0])]==[ix],
                          'Other matches for '+branch)
        s = shape[osm]
        check(geo[osm]['building'] in ('yes','commercial','retail') and s.geom_type=='Polygon', osm)
        check(geo[street]['highway'] and geo[street]['name'], street)
        gap = road_gap(s,shape[street])
        check(0 < gap < 120, street)
        fraction = ''
        if parcel:
            plot = shape[parcel]
            check(geo[parcel]['landuse'] in ('commercial','retail'), parcel)
            matches = [k for k,r in geo.items() if r['building'] and plot.intersects(shape[k])]
            check(matches == [osm] and plot.contains(s.centroid), parcel)
            ratio = s.intersection(plot).area/s.area
            check(ratio > .95 and s.area/plot.area > .30, parcel)
            fraction = f'{ratio:.6f}'
        host = geo[parcel or osm]['name']
        check(token in host, host)
        if city == '商洛市':
            nodes = ['node/14135087603','node/14135088902']
            check(shape[nodes[0]].equals(shape[nodes[1]]) and all(
                s.contains(shape[k]) and geo[k]['name']==branch for k in nodes), branch)
        pos = dict(lat=f'{s.centroid.y:.7f}', lon=f'{s.centroid.x:.7f}')
        check(s.contains(Point(float(pos['lon']),float(pos['lat']))), osm)
        if args.boundaries:
            area, uid, _, _ = areas[city]
            check(uid == old[city]['division_area_id'] and area.contains(s), 'Outside '+city)
        radius = max(distance(pos,dict(lon=x,lat=y))*1000 for x,y in s.exterior.coords)
        check(0 < radius < 300, 'Unusually large footprint')
        basis = f'麦当劳公示第 1 页第 {row} 条' + ('、两期品牌名单' if g else '') + '、OSM 楼宇与道路'
        p = dict(brand='mcd', source='osm', source_id=osm, country='CN', city=city, **pos,
                 address=host+' · 近'+geo[street]['name'], name='麦当劳 · '+branch,
                 url=public.url(city,1), second_url='https://www.openstreetmap.org/'+osm,
                 precision='building', action='add', flags='fieldcheck|building', radius_m=f'{radius:.1f}',
                 review_file='sources/field/dec_yellow/evidence.csv', review_id=osm,
                 basis=basis, reason=note+'仅取楼宇质心，未核实铺位或营业状态。')
        p['id'] = addition_id(p)
        validate(p)
        rows.append(p)
        proof.append(dict(id=p['id'], city=city, source_id=osm, site_id=parcel,
                          fraction_inside=fraction, district_id=district_ids.get(osm, ""), road=street,
                          road_gap_m=f'{gap:.1f}', notice_page=1, notice_row=row, notice_name_sha256=h,
                          gift_row=g or '', gift_sha256=gh, campaign_row=c or '', campaign_sha256=ch))
    check(len({p['city'] for p in rows})==16 and len(rows)==len(snap['history'])==18,'Counts')
    check(min(distance(a,b) for a,b in itertools.combinations(rows,2)) > 1, 'Too close')
    for tag, path, key in [('nearest','revised/stops.csv','id'),('input','inputs/world.csv.gz','source_id')]:
        others = [p for p in read(ROOT/'data'/path) if p['brand']=='mcd' and p['country']=='CN']
        for p, e in zip(rows, proof):
            gap, candidate = min((distance(p,r),r[key]) for r in others)
            if tag == 'input' and gap < 1:
                check(candidate == '5b594cc1d4cc9800396c2556' and p['city'] == '滨州市',
                      'Check nearby raw candidate')
            else:
                check(gap > 1, p['city']+' nearby records')
            e[tag+'_km'], e[tag+'_id'] = f'{gap:.6f}', candidate
    emit('evidence.csv', list(proof[0]), proof, args.write)
    emit('extra.csv', EXTRA, sorted(rows,key=lambda p:p['id']), args.write)
    print('18 building references across 16 areas.')


if __name__ == '__main__':
    main()
