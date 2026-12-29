"""Verify the Chinese venue amendments independently of the new route order."""
import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

from shapely.geometry import Point, shape
from shapely.ops import nearest_points

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_stores.audit import baseline
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence, validate
from tools.verify import distance, expect

FOLDER = 'sources/field/dec_venues/'
OSM = 'https://www.openstreetmap.org/'
PAY = 'https://api.jifenfu.net/cmpay/web/common_kfc_address.html'
BRAND = 'https://www.mcdonalds.com.cn/'
SHAKES = BRAND+'news/20260501-MCD-Milk-Shake/'
FIRST = 'm-787d61bae5838'
SECOND = 'm-ac9e30e3b4f49'
FOURTH = 'm-a07ddceedc326'
REASONS = {
    '10': '吉利大厦城市旗舰店由品牌公告确认。最近的滨江道 270 号是滨江二店，与已关的滨江一店分开处理。',
    '15': '华旭国际大厦新店有开业报道。附近三个旧门牌南京东路 720 号、南京西路 2–68 号、西藏中路 525 号均不同。',
    '32': '两次品牌活动均列双成二路万象城。铺号指向 C 馆，仅取这栋楼，不取整个商业区。',
    '39': '品牌两份名单的路名分别为滨河路、滨和路，店名、598 号及 5 号楼一致。只标星耀中心地块，具体楼栋待核。',
    '43': '活动名单指向建康路 1 号水游城负一层。商场门牌吻合，最近旧点在夫子庙景区，未将同楼多个铺号拆成多站。',
}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def xy(point):
    return dict(lon=point.x, lat=point.y)


def point_at(feature):
    geometry = shape(feature['geometry'])
    expect(geometry.geom_type == 'Polygon' and geometry.is_valid and geometry.contains(geometry.centroid),
           feature['id'])
    p = {k: f'{v:.7f}' for k, v in xy(geometry.centroid).items()}
    expect(geometry.contains(Point(float(p['lon']), float(p['lat']))), feature['id'])
    radius = max(1000*distance(p, dict(lon=x, lat=y)) for x, y in geometry.exterior.coords)
    expect(0 < radius <= 190, 'Oversized venue')
    return dict(p, radius_m=str(math.ceil(radius)))


def load_features(cache):
    doc = json.loads((HERE/'sites.geojson').read_text())
    saved = {r['id']: r for r in doc['features']}
    expect(len(saved) == len(doc['features']) == 36 and 'ODbL' in doc['attribution'], 'Features')
    if cache:
        for name in ('halls', 'sh-malls', 'tj-central'):
            bundle = json.loads((cache/(name+'.json')).read_bytes())
            raw = {r['type']+'/'+str(r['id']): r for r in bundle['elements']}
            for key, row in saved.items():
                tags = row['properties']
                if tags['collection'] != name:
                    continue
                item = raw[key]
                expect(tags['version'] == item['version'] and tags['name'] == item['tags']['name'] and
                       tags.get('building') == item['tags'].get('building') and
                       tags['timestamp'] == bundle['osm3s']['timestamp_osm_base'], key)
                coords = [[p['lon'], p['lat']] for p in item.get('geometry', [item])]
                expected = dict(Polygon=[coords], LineString=coords, Point=coords[0])
                expect(expected[row['geometry']['type']] == row['geometry']['coordinates'], key)
    return saved


def withdrawal(previous, features):
    old, stay, fourth = previous[FIRST], previous[SECOND], previous[FOURTH]
    expect(all(q['brand'] == 'mcd' and q['country'] == 'CN' for q in (old, stay, fourth))
           and not old['address'] and fourth['address'] == '127 Binjiang Rd.'
           and stay['address'] == '270 Binjiang Rd', 'Tianjin history')
    def geo(key):
        return shape(features[key]['geometry'])
    node, a, b = 'node/7862223529', 'way/266533191', 'way/859891029'
    junction = geo(a).intersection(geo(b))
    expect(features[a]['properties']['name'] == '滨江道' and features[b]['properties']['name'] == '新华路'
           and features[node]['properties']['name'] == '麦当劳' and junction.geom_type == 'Point', 'Junction')
    expect(distance(old, xy(geo(node))) < .0001 and distance(stay, xy(junction)) > .35
           and distance(fourth, xy(junction)) > .28, 'Nearby outlets')
    gap = distance(old, xy(junction))*1000
    others = [k for k, p in previous.items() if p['brand'] == 'mcd' and distance(p, xy(junction)) < .2]
    expect(17 < gap < 18 and others == [FIRST], 'Recheck the intersection')
    p = dict(id=FIRST, action='omit', same_as='', review_file=FOLDER+'sites.geojson',
             url=BRAND+'news/20251124-TianJin-CUBE-Restaurant',
             second_url='|'.join(['https://news.enorth.com.cn/system/2022/11/19/053350232.shtml',
                                  BRAND+'news/20230629-LBS-Store', OSM+node, OSM+a, OSM+b]),
             reason=f'天津滨江一店于 2025 年 11 月 21 日关店。区通报记为滨江道 167 号。'
                    f'旧点无门牌，距品牌所述滨江道与新华路交口约 {gap:.0f} 米，推定为一店并移出。保留 270 号二店和 127 号四店。')
    evidence(p)
    return p


def kfc(features, cache):
    directory = {r['id']: r for r in read(ROOT/'sources/regional/cn-kfc.csv')}
    bank = {r['regional_id']: r for r in read(HERE.parent/'dec_bank/screen.csv') if r['page'] == 'shops'}
    lines = (cache/'address.js').read_text().splitlines() if cache else []
    docs = read(HERE/'kfc.csv')
    expect(len(docs) == len({p['code'] for p in docs}) == 17, 'KFC cases')
    for r in docs:
        key, place, road = r['code'], r['anchor'], r['road']
        reg, building = directory[key], features[place]
        expect(reg['decision'] == 'restaurant_name' and building['properties']['role'] == 'building'
               and building['properties']['building'] in ('retail', 'commercial', 'yes'), key)
        coords = point_at(building)
        grid_m = 1000*distance(reg, coords)
        expect(grid_m < 1250, 'Regional grid disagreement '+key)
        support = [OSM+place, r['support']]
        road_m = ''
        if road:
            line = features[road]
            expect(line['properties']['role'] == 'road', road)
            x, y = nearest_points(shape(building['geometry']), shape(line['geometry']))
            metres = 1000*distance(xy(x), xy(y))
            expect(metres < 140, 'Recheck street '+key)
            road_m = f'{metres:.1f}'
            support.append(OSM+road)
        else:
            expect(key == 'SH1311', key)
        if r['source'] == 'shops':
            row = bank[key]
            expect((row['line'], row['ordinal'], row['name_key']) ==
                   (r['line'], r['item'], r['fingerprint']) and row['stem'] in reg['name'], key)
            files = 'sources/field/dec_bank/screen.csv'
        else:
            expect(r['source'] == 'cmpay' and r['url'].split('?')[0].endswith('/kfc-'+key)
                   and re.fullmatch('[a-f0-9]{64}', r['fingerprint']), key)
            if cache:
                text = lines[int(r['line'])-1].strip()
                city, data = re.fullmatch(r'mendianMap\["([^"]+)"\] = (.*);', text).groups()
                value = json.loads(data.replace(r'\B', 'B'))[int(r['item'])-1]
                expect(sha256(value.encode()).hexdigest() == r['fingerprint'] and
                       city.removesuffix('市') == r['city'].removesuffix('市'), key)
            support.append(PAY)
            files = 'sources/regional/cn-kfc.csv'
        files = FOLDER+'kfc.csv|'+FOLDER+'sites.geojson|'+files
        p = dict(brand='kfc', city=r['city'], name='肯德基 · '+reg['name'].removesuffix('餐厅'),
                 address=r['address'], source_id=place, url=r['url'], precision='building', **coords,
                 reason=r['reason']+'仅标建筑位置。', basis='区域编号 '+key+'、商户资料与建筑轮廓',
                 review_id='venue-'+key, review_file=files, second_url='|'.join(support))
        yield p, f'{grid_m:.1f}', road_m


def mcd():
    source = HERE.parent/'dec_shakes'
    listings = {p['item']: p for p in read(source/'screen.csv')}
    features = {f['id']: f for f in json.loads((source/'footprints.geojson').read_text())['features']}
    for r in read(source/'candidates.csv'):
        key = r['item']
        item = listings[key]
        coords = point_at(features[r['osm']])
        expect(item['city'] == r['city'] and item['stage'] == 'site' and
               all(r[k] == v for k, v in coords.items()), key)
        support = [OSM+r['osm'], r['support']]
        if key == '10':
            support.extend([BRAND+'news/20251124-TianJin-CUBE-Restaurant', BRAND+'news/20230629-LBS-Store'])
        p = dict(brand='mcd', city=r['city'], name='麦当劳 · '+item['branch'], address=r['anchor'],
                 source_id=r['osm'], url=SHAKES, precision=r['precision'], **coords, reason=REASONS[key],
                 basis='品牌名单第 '+key+' 项、公示店名与开放地图', review_id='shake-'+key,
                 review_file='|'.join('sources/field/dec_shakes/'+s for s in
                                      ['screen.csv', 'candidates.csv', 'footprints.geojson']),
                 second_url='|'.join(support))
        yield p, '', ''


def audit(write, cache, boundaries):
    previous = baseline()
    for r in read(HERE.parent/'dec_stores/remove.csv'):
        del previous[r['id']]
    for r in read(HERE.parent/'dec_stores/extra.csv'):
        previous[r['id']] = r
    expect(len(previous) == 66602, 'Expected directory sweep before venue decisions')
    features = load_features(cache)
    omit = withdrawal(previous, features)
    if boundaries:
        from sources.field.dec_city.audit import divisions
        areas = divisions({p['city'] for p in read(ROOT/'sources/cn/disclosures.csv')}, boundaries, False)
    points, checks = [], []
    for p, grid, road in [*kfc(features, cache), *mcd()]:
        b, prec = p['brand'], p['precision']
        p.update(country='CN', source='osm', action='add', flags='fieldcheck|'+prec+(
            '|check' if p['review_id'] in ('shake-39', 'venue-CDU277', 'venue-GZ1053') else ''))
        p['id'] = addition_id(p)
        if p['review_id'] == 'venue-NJ1179':
            peer_point = previous['add-13b52385e09ac']
            expect(peer_point['brand'] == 'mcd' and distance(p, peer_point) == 0, 'Liyang shared site')
        validate(p)
        d, peer = min((distance(p, old)*1000, key) for key, old in previous.items() if old['brand'] == b)
        expect(d > max(200, int(p['radius_m'])) and p['id'] not in previous, p['id'])
        expect(not any(q['brand'] == b and distance(p, q) < .5 for q in points), 'Two sites too close')
        if boundaries:
            pos = Point(float(p['lon']), float(p['lat']))
            expect([k for k, area in areas.items() if area[0].covers(pos)] == [p['city']], p['city'])
        checks.append(dict(id=p['id'], review_id=p['review_id'], nearest_id=peer, distance_m=f'{d:.3f}',
                           grid_m=grid, road_m=road))
        points.append(p)
    expect(len(points) == len({p['id'] for p in points}) == 22, 'Venue count')
    deliver(HERE/'extra.csv', csv_bytes(EXTRA, sorted(points, key=lambda p: p['id'])), write)
    deliver(HERE/'remove.csv', csv_bytes(REMOVE, [omit]), write)
    deliver(HERE/'checks.csv', csv_bytes(list(checks[0]), checks), write)
    print('Verified 17 KFCs, 5 McDonald’s, a closed venue and its distinct neighbour.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    cli.add_argument('--cache', type=Path, help='Overpass responses and the merchant listing')
    cli.add_argument('--boundaries', type=Path, help='Cached Overture administrative polygons')
    args = cli.parse_args()
    audit(args.write, args.cache, args.boundaries)
