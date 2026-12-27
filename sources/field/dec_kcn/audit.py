"""Offline checks for six KFC mall reference points. No network calls."""
import argparse
import csv
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import re
import sys

from shapely import from_wkt, Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cnroad.audit import local, check
from sources.field.dec_first.audit import read
import io
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance


def emit(name, rows, write, fields=None):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=fields or list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    data = out.getvalue().encode()
    if write:
        (HERE / name).write_bytes(data)
    check((HERE / name).read_bytes() == data, name)


def replay(args):
    cases = list(read(HERE/'cases.csv'))
    features = {r['source_id']:r for r in read(HERE/'geometry.csv')}
    grid = list(read(ROOT/'sources/regional/cn-kfc.csv'))
    cities = {r['city']:r for r in read(HERE.parent/'dec_city/revised.csv')}
    boundaries = None
    if args.boundaries:
        from sources.field.dec_city.audit import divisions
        boundaries = divisions(cities, args.boundaries, False)
    check(len(cases)==6 and len(features)==11, 'case count')
    def kfc(file):
        return [r for r in read(ROOT/file) if r['country']=='CN' and r['brand']=='kfc']
    old, raw = kfc('data/revised/stops.csv'), kfc('data/inputs/world.csv.gz')
    pending = kfc('sources/field/dec_osm/extra.csv') + kfc('sources/field/dec_china/review.csv')
    rows, proof = [], []
    for c in cases:
        city, code, anchor, road = (c[k] for k in ('city','regional_id','source_id','road'))
        restaurant, = [r for r in grid if r['id']==code]
        obj = features[anchor]
        keyword = c['key'].lower()
        check(keyword in obj['name'].lower() and keyword in restaurant['name'].lower(),code)
        check(restaurant['decision']=='restaurant_name' and c['url'].endswith('/kfc-'+code),code)
        if args.pages:
            title = re.search('<title>(.+?)</title>', (args.pages/(code+'.html')).read_text())[1]
            check(sha256(title.encode()).hexdigest()==c['title_hash'],code)
        g = from_wkt(obj['wkt'])
        check(obj['kind'] in ('commercial','retail') and g.is_valid and g.geom_type=='Polygon',anchor)
        pos = dict(lat=f'{g.centroid.y:.7f}',lon=f'{g.centroid.x:.7f}')
        check(g.contains(Point(float(pos['lon']),float(pos['lat']))),anchor)
        radius = max(1000*distance(pos,dict(lon=x,lat=y)) for x,y in g.exterior.coords)
        check(0<radius<200 and distance(pos,restaurant)<1.2,code)
        check([r['id'] for r in grid if r['decision']=='restaurant_name' and keyword in r['name'].lower()
               and distance(r,pos)<1.6]==[code],code)
        if boundaries:
            check([k for k,(area,*_) in boundaries.items() if area.intersects(g)]==[city]
                  and boundaries[city][0].contains(g),city)
        if args.catalogue:
            csv.field_size_limit(10**7)
            matches = set()
            for f in args.catalogue:
                for r in read(f):
                    if keyword not in r['name'].lower() or not r['coord'].startswith(('POLYGON','MULTIPOLYGON')):
                        continue
                    h = from_wkt(r['coord'])
                    if distance(restaurant,dict(lat=h.centroid.y,lon=h.centroid.x))<1.6:
                        matches.add(r['place'].split('org/')[-1])
            check(matches=={anchor},(code,matches))
        gap = ''
        if road:
            line = features[road]
            d = local(g,g.centroid).distance(local(from_wkt(line['wkt']),g.centroid))
            check(line['kind']=='road' and line['name'] in c['address'] and d<60,road)
            gap = f'{d:.1f}'
        key = 'https://www.openstreetmap.org/'
        p = dict(brand='kfc',country='CN',city=city,address=c['address'],
                 name='肯德基 · '+restaurant['name'].removesuffix('餐厅'),source='osm',
                 source_id=anchor,url=c['url'],precision='building',action='add',flags='fieldcheck|building',
                 radius_m=f'{radius:.1f}',review_id=anchor,review_file='sources/field/dec_kcn/evidence.csv',
                 second_url=key+anchor+('|'+key+road if road else ''),**pos,
                 basis='BizLocationDB 与 Drive Thru Index 同号 '+code+'，OSM 商场建筑'+('及道路' if road else ''),
                 reason=c['note']+'仅取商场建筑面质心，未核实入口或当前营业状态。')
        p['id']=addition_id(p)
        validate(p)
        e=dict(id=p['id'],review_id=anchor,regional_id=code,city=city,building=obj['name'],
               boundary=cities[city]['osm_version'],road=road,road_m=gap,grid_km=f'{distance(pos,restaurant):.3f}')
        for label,pool,idkey,limit in [('nearest',old,'id',10),('raw',raw,'source_id',1)]:
            d,k=min((distance(pos,r),r[idkey]) for r in pool)
            check(d>limit,(code,label,d))
            e[label+'_id'],e[label+'_km']=k,f'{d:.6f}'
        check(all(distance(p,r)>2 for r in pending),code)
        rows.append(p)
        proof.append(e)
    check(min(distance(p,q) for p,q in combinations(rows,2))>10,'internal overlap')
    emit('extra.csv',sorted(rows,key=lambda p:p['id']),args.write,EXTRA)
    emit('evidence.csv',proof,args.write)
    for p,e in zip(rows,proof):
        print(p['name'],p['radius_m'],e['nearest_km'],e['raw_km'],e['grid_km'],e['road_m'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    cli.add_argument('--boundaries',type=Path,help='Existing dec_city local boundary files')
    cli.add_argument('--pages',type=Path,help='Manually reviewed Drive Thru Index HTML by ID')
    cli.add_argument('--catalogue',type=Path,nargs='+',help='Local OSM area extracts, place/name/coord')
    replay(cli.parse_args())
