"""Rebuild two building references and check why a plaza cannot supply one."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import check, norm
from sources.field.chinam.audit import CAMPAIGN, digest, notices, table
from tools.revised_points import addition_id, validate, EXTRA
from tools.verify import distance

CASES = [
    ('way/905719348', '新市北路', 3, 650, 698, '万达广场',
     '7e0d4e00981bf1945c501828c7d8d13a0b02cc20fa9d0e52bdd696716dd1c1b2',
     '6a2840c403eaf2f0a03521ab97f06a2fe278ea54c54948eee413e5318dfb81d6',
     '992567b8b71f16fc97a88834ee9f17c0854882cd714f8b7dc08a24cd1dc436df',
     'https://www.sm.gov.cn/zw/zfxxgkzdgz/zhsgjy/bncs/202508/t20250820_2147768.htm',
     '三明市两期人防表把万达广场列在新市北路，梅列为旧区名。'),
    ('way/905719360', '新市南路', 5, 651, 771, '悦禾汇',
     '85ae2d92980a7cdfebfc0ec91d43fb84334b1fcfe85c4d4cfca157aa2492752c',
     '657995041f12fab298132eb741b74a3a588a68dcffb79eb4d742509b17f62d56',
     '5b10456e216cb2c6983ac947034089089f9bde8e4f0d24fdc8352c0e8c4c259b',
     'https://www.smsy.gov.cn/zwgk/gzbg/202101/t20210126_1625495.htm',
     '三元区政府工作报告将悦禾汇与永嘉天地并称，区许可公示在新市南路 99 号列两种名称。')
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


def in_sanming_box(pos):
    return (25+30/60 <= float(pos['lat']) <= 27+7/60 and
            116+22/60 <= float(pos['lon']) <= 118+39/60)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, help='Optional historical cache with notices and both brand lists')
    cli.add_argument('--write', action='store_true', help='Write only this directory’s two output tables')
    args = cli.parse_args()
    hashes = json.loads((HERE / 'snapshot.json').read_text())['sha256']
    for file in ('name.rq','places.ql','geometry.csv'):
        check(hashlib.sha256((HERE / file).read_bytes()).hexdigest() == hashes[file], file)
    geometry = {r['source_id']:r for r in read(HERE / 'geometry.csv')}
    malls = {i for i,r in geometry.items() if r['building']=='yes' and r['shop']=='mall'}
    check(malls == {t[0] for t in CASES}, 'Expected two mall buildings')
    check(geometry['way/528533026']['highway']=='pedestrian' and
          geometry['way/529982448']['landuse']=='commercial' and
          geometry['way/1538435095']['landuse']=='residential', 'Nonbuilding controls')
    src = ROOT / 'sources/cn'
    cities = {r['city']:r for r in read(src/'disclosures.csv')}
    check(cities['三明市']['rows']=='13' and cities['昌都市']['rows']=='1','City counts')
    if args.cache:
        pages, counts = notices(args.cache/'field/cn-public', cities)
        check(pages['昌都市',1][0][0] == public.sha('麦当劳昌都茶马广场餐厅'), 'Chamdo notice')
        sha = json.loads((src/'summary.json').read_text())[0]['table_sha256']
        gift = table(args.cache/'cn/card.html', sha, 4736)
        campaign = table(args.cache/'fields/chinam/campaign.html', CAMPAIGN, 5084)
    rows, proof = [], []
    for osm, road, row, g, c, alias, h, gh, ch, link, reason in CASES:
        check(public.sha('麦当劳三明'+road+'餐厅') == h,'Branch hash')
        if args.cache:
            check(counts[h] == 1 and pages['三明市',1][row-1][0] == h, 'Notice position')
            check(digest(gift[g]) == gh and digest(campaign[c]) == ch, 'Historical records')
            address = norm(campaign[c][1])
            check(road in address and alias in address and '三明' in campaign[c][0], 'Street and mall')
            check('三明市三元区' in gift[g][1], 'District')
            for old, n in ((gift,g),(campaign,c)):
                check([j for j, (_,a) in enumerate(old[1:],1) if address in norm(a)] == [n],
                      'Duplicate or missing address')
        r = geometry[osm]
        shape = from_wkt(r['wkt'])
        pos = dict(lat=f'{shape.centroid.y:.7f}', lon=f'{shape.centroid.x:.7f}')
        check(shape.is_valid and shape.contains(Point(float(pos['lon']),float(pos['lat']))), osm)
        check(in_sanming_box(pos), 'Sanming bounds')
        radius = max(distance(pos,dict(lon=x,lat=y))*1000 for x,y in shape.exterior.coords)
        check(0 < radius < 200, 'Unusually large footprint')
        name = r['name']
        p = dict(brand='mcd', source='osm', source_id=osm, country='CN', city='三明市',
                 address=road+' · '+name, name='麦当劳 · 三明'+road, **pos,
                 url=public.url('三明市',1), second_url='https://www.openstreetmap.org/'+osm,
                 precision='building', action='add', flags='fieldcheck|building', radius_m=f'{radius:.1f}',
                 review_file='sources/field/dec_first/evidence.csv', review_id=osm,
                 basis=f'麦当劳公示第 1 页第 {row} 条、两期品牌名单、政府资料',
                 reason=reason+'麦当劳两期地址相符，仅取商场面质心，未核对铺位或营业状态。')
        p['id'] = addition_id(p)
        validate(p)
        rows.append(p)
        proof.append(dict(id=p['id'], source_id=osm, notice_page=1, notice_row=row, notice_name_sha256=h,
                          gift_row=g, gift_sha256=gh, campaign_row=c, campaign_sha256=ch, official=link))
    check(distance(*rows)>5, 'Buildings too close')
    for tag, path, key in [('nearest','revised/stops.csv','id'),('input','inputs/world.csv.gz','source_id')]:
        others = [p for p in read(ROOT/'data'/path) if p['brand']=='mcd']
        check(sum(map(in_sanming_box, others)) == (0 if tag=='nearest' else 7), 'Box counts')
        others = [r for r in others if r['country']=='CN']
        for p, e in zip(rows, proof):
            gap, candidate = min((distance(p,r),r[key]) for r in others)
            check(gap > (130 if tag=='nearest' else 2), 'Review nearby records')
            e[tag+'_km'], e[tag+'_id'] = f'{gap:.6f}', candidate
    emit('evidence.csv', list(proof[0]), proof, args.write)
    emit('extra.csv', EXTRA, sorted(rows,key=lambda p:p['id']), args.write)
    print('Sanming: two mall references.', [(p['radius_m'], e['nearest_km']) for p,e in zip(rows,proof)])
    print('Chamdo: no matched building.')


if __name__ == '__main__':
    main()
