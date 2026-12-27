"""Rebuild five western China reference points without making network requests."""
import argparse
import csv
import hashlib
import io
import json
from itertools import combinations
from pathlib import Path
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures
from sources.cnroad.audit import check, local, norm
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from sources.field.dec_first.audit import read
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance

FSQ = '4e0a4aa162e1198aafe23131'
ABA = '6728a5e77df0717bcaee3384'
POIS = {FSQ: ('m-f8c984f0d5749','Mianyang','stale_or_undated','node/4739555013'),
        ABA: ('m-043623648beda','Aba','weak_address','way/1228564816')}
STREETS = {'兴达': 'way/481053988', '汇通': 'way/615095078',
           '万里路': 'way/966732775', '吾悦': 'way/539987550'}


def emit(filename, rows, write, fields=None):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields or list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    data = out.getvalue().encode()
    if write:
        (HERE / filename).write_bytes(data)
    check((HERE / filename).read_bytes() == data, filename)


def verify_cache(cache, cases):
    src = ROOT / 'sources/cn'
    pages, counts = notices(cache / 'field/cn-public', {r['city']:r for r in read(src/'disclosures.csv')})
    sha = json.loads((src/'summary.json').read_text())[0]['table_sha256']
    gifts = table(cache/'cn/card.html', sha, 4736)
    campaign = table(cache/'fields/chinam/campaign.html', CAMPAIGN, 5084)
    for c in cases:
        city, h = c['city'], c['notice_name_sha256']
        check(counts[h] == 1 and pages[city,1][int(c['notice_row'])-1] ==
              [h,c['notice_path_sha256'],1], 'Notice mismatch')
        if c['source_id'] == ABA:
            check(not c['gift_row'] and not c['campaign_row'], 'No historical rows for Jiuzhaigou')
            continue
        gi, ai = int(c['gift_row']), int(c['campaign_row'])
        address = norm(campaign[ai][1])
        check(city in gifts[gi][1] and address and norm(gifts[gi][1]).endswith(address), city)
        branch = city[:-1]+c['branch']
        check(gifts[gi][0].replace('麦当劳','') == branch+'餐厅', 'Gift name')
        check(campaign[ai][0] == branch+('广场' if branch=='遵义吾悦' else '')+'餐厅', 'Campaign name')
        for key, old, index in [('gift',gifts,gi),('campaign',campaign,ai)]:
            check(digest(old[index]) == c[key+'_sha256'], key)
            check([i for i, (_,a) in enumerate(old[1:],1) if address in norm(a)] == [index], 'Address')


def verify_restaurants(raw):
    links = {r['source_id']:r for r in read(ROOT/'data/lineage.csv.gz') if r['source_id'] in POIS}
    refs = {item[0] for item in POIS.values()}
    reviews = {r['id']:r for r in read(ROOT/'data/review.csv.gz') if r['id'] in refs}
    for key, (ref, city, status, _) in POIS.items():
        p, link, old = raw[key], links[key], reviews[ref]
        check(p['source']=='fsq' and '麦当劳' in p['name'] and p['city']==city and not p['address'], key)
        check(link['id']==ref and link['disposition']==old['reason']==status
              and old['brand']=='mcd' and distance(p, old)==0, 'Original point')


def gap(feature, target):
    origin = feature.centroid
    return local(feature, origin).distance(local(target, origin))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, help='Optional private cache of brand notices and historical tables')
    cli.add_argument('--boundaries', type=Path, help='Optional dec_city boundary cache for containment checks')
    cli.add_argument('--write', action='store_true', help='Rebuild extra.csv and evidence.csv here')
    args = cli.parse_args()
    hashes = json.loads((HERE/'snapshot.json').read_text())['sha256']
    for name in ('cases.csv','geometry.csv','anchors.ql','inn.ql','malls.ql','name.rq','variants.rq'):
        check(hashlib.sha256((HERE/name).read_bytes()).hexdigest() == hashes[name], name)
    cases = list(read(HERE/'cases.csv'))
    cities = {r['city']:r for r in read(HERE.parent/'dec_city/revised.csv')}
    for city, n in [('绵阳市',11),('泸州市',10),('遵义市',10),('阿坝藏族羌族自治州',1)]:
        check(cities[city]['mcd']=='0' and int(cities[city]['notice_rows'])==n, city)
    if args.cache:
        verify_cache(args.cache, cases)
    tags = {r['source_id']:r for r in read(HERE/'geometry.csv')}
    geo = {k:from_wkt(r['wkt']) for k,r in tags.items()}
    check(all(g.is_valid for g in geo.values()), 'Invalid geometry')
    check(sum(bool(r['landuse']) and not r['building'] for r in tags.values())==8, 'Land controls')
    cross = geo['way/966732775'].intersection(geo['way/442640875'])
    north, south = geo['way/442640874'], geo['way/442640881']
    check(north.centroid.x > cross.x > south.centroid.x and north.centroid.y > cross.y > south.centroid.y
          and gap(south, geo['way/140361608']) < 25, 'Crossroads')
    for key in ('way/442640875','way/330512951'):
        check(gap(north,geo[key]) < 55 and gap(south,geo[key]) > 250, key)
    raw = {r['source_id']:r for r in read(ROOT/'data/inputs/world.csv.gz')
           if r['country']=='CN' and r['brand']=='mcd'}
    verify_restaurants(raw)
    revised = {r['id']:r for r in read(ROOT/'data/revised/stops.csv')
               if r['country']=='CN' and r['brand']=='mcd'}
    rows, proof = [], []
    for c in cases:
        city, branch, key = c['city'], c['branch'], c['source_id']
        name = ('阿坝州' if key==ABA else city[:-1]) + branch
        check(disclosures.sha('麦当劳'+name+'餐厅') == c['notice_name_sha256'], name)
        street = STREETS.get(branch,'')
        anchor = POIS[key][3] if key in POIS else key
        landmark = geo[anchor]
        if key in POIS:
            pos = {k:raw[key][k] for k in ('lat','lon')}
            kind, ref, radius = 'poi', POIS[key][0], ''
            site = Point(float(pos['lon']),float(pos['lat']))
            if key==ABA:
                check(tags[anchor]['name']=='智选假日酒店' and tags[anchor]['building']=='yes'
                      and gap(site,landmark)<25 and not street, 'Jiuzhaigou')
            else:
                other = raw['5122287ce4b0d10dd0368a13']
                other_pt = Point(float(other['lon']),float(other['lat']))
                check(tags[anchor]['name']=='茂业百货' and gap(site,landmark)<55 and gap(site,geo[street])<5
                      and gap(other_pt,geo[street])>300 and gap(site,geo['way/1565195145'])<50, 'Mianyang')
        else:
            check(tags[key]['building']=='yes' and tags[key]['shop']=='mall'
                  and tags[key]['name'] in c['address'], key)
            pos = dict(lat=f'{landmark.centroid.y:.7f}', lon=f'{landmark.centroid.x:.7f}')
            check(landmark.contains(Point(float(pos['lon']),float(pos['lat']))), 'Centroid')
            far = max(distance(pos,dict(lon=x,lat=y))*1000 for x,y in landmark.exterior.coords)
            check(0 < far < 200, 'Footprint')
            kind, ref, radius, site = 'building', key, f'{far:.1f}', landmark
        if street:
            check(gap(site, geo[street])<55, street)
        corroboration = '食品经营许可' if key==ABA else '两期品牌名单'
        p = dict(brand='mcd', country='CN', city=city, name='麦当劳 · '+name, address=c['address'],
                 source='fsq' if key in POIS else 'osm', source_id=key, **pos, precision=kind, radius_m=radius,
                 url=disclosures.url(city,1), second_url='https://www.openstreetmap.org/'+anchor,
                 review_file='sources/field/dec_west/evidence.csv', review_id=ref, flags='fieldcheck|'+kind,
                 basis=f"麦当劳公示第 1 页第 {c['notice_row']} 条、{corroboration}、{c['reference']}",
                 reason=c['reason']+('仅取商场建筑面质心，未核实铺位和营业状态。' if kind=='building' else ''),
                 action='add')
        p['id'] = addition_id(p)
        validate(p)
        e = dict(id=p['id'], review_id=ref, notice_page=1, **c, anchor=anchor, street=street,
                 point_to_anchor_m=f"{gap(Point(float(pos['lon']),float(pos['lat'])),landmark):.1f}",
                 site_to_street_m=f'{gap(site,geo[street]):.1f}' if street else '')
        for tag, pool in [('nearest',revised),('input',raw)]:
            d, candidate = min((distance(p,r),i) for i,r in pool.items())
            if tag=='nearest':
                check(d>10, 'Recheck nearby route point')
            elif key in POIS:
                check(candidate==key and d==0, 'Changed raw restaurant')
            else:
                check(d>.2, 'Recheck nearby source')
            e[tag+'_km'], e[tag+'_id'] = f'{d:.6f}', candidate
        rows.append(p)
        proof.append(e)
    check(len(rows)==5 and min(distance(a,b) for a,b in combinations(rows,2))>2, 'Internal duplicates')
    if args.boundaries:
        from sources.field.dec_city.audit import divisions
        boundaries = divisions(cities, args.boundaries, False)
        for p in rows:
            point = Point(float(p['lon']),float(p['lat']))
            check([city for city,(poly,*_) in boundaries.items() if poly.intersects(point)] == [p['city']]
                  and boundaries[p['city']][0].contains(point), 'City boundary')
    emit('extra.csv',sorted(rows,key=lambda p:p['id']),args.write,EXTRA)
    emit('evidence.csv',proof,args.write)
    for p,e in zip(rows,proof):
        print(p['name'],p['precision'],p['radius_m'],e['site_to_street_m'],e['nearest_km'],e['input_km'])


if __name__ == '__main__':
    main()
