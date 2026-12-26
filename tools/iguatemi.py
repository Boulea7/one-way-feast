"""Test sensitivity to a 60 m coordinate change. The original point stays untouched."""
import argparse
import json
import math
from pathlib import Path
import sys

from shapely import Point, LineString, from_wkt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.extra import BASE, DEST, deliver
from tools.detours import STORY
from tools.journey import xyz, distance
from tools.verify import rows, expect
from solver.insert.plan import solve

MALL = 'https://www.openstreetmap.org/way/529263041'
OTHER = 'm-2f03eee885f3f'


def study():
    stores = {s['id']:s for s in rows(BASE/'stores.csv')}
    old = [q['id'] for q in rows(BASE/'routes/both.csv')]
    fresh = {s['id']:s for s in rows(DEST/'extra.csv') if s['country']=='BR'}
    keys = old+list(fresh)
    point = fresh[STORY]
    mall, = [s for s in rows(ROOT/'sources/br/malls.csv') if s['osm_url']==MALL]
    shape = from_wkt(mall['wkt'])
    lat,lon = float(point['lat']),float(point['lon'])
    per_deg = math.radians(6371008.8)
    parallel = per_deg*math.cos(math.radians(lat))
    shifted = dict(point,lon=f'{lon-60/parallel:.10f}')
    control = stores[OTHER]
    shift_m = distance(xyz(point),xyz(shifted))*1000
    expect(abs(shift_m-60)<1e-4,'Not a 60 m shift')
    expect(shape.contains(LineString([(lon,lat),(float(shifted['lon']),lat)])) and
           shape.contains(Point(float(control['lon']),float(control['lat']))),'Simulated position outside the mall')
    def xy(x,y):
        return [round((float(x)-lon)*parallel,3),round((float(y)-lat)*per_deg,3)]
    result = dict(mall=mall['name'],osm=MALL,added_id=STORY,mcd_id=OTHER,
                  recorded_lat_lon=[point['lat'],point['lon']],
                  simulated_lat_lon=[shifted['lat'],shifted['lon']],
                  mcd_xy_m=xy(control['lon'],control['lat']),
                  boundary_xy_m=[xy(*pair) for pair in shape.exterior.coords],
                  global_count=len(old),added_count=len(fresh))
    for field,q in [('recorded',point),('simulated',shifted)]:
        places = stores | fresh | {STORY:q}
        def coords(selection):
            return [(places[k]['lat'],places[k]['lon']) for k in selection]
        cert = solve(coords(old),coords(fresh))
        seq = [keys[i] for i in cert['path']]
        expect(cert['unique_optimum_certified'] and [i for i in seq if i in stores]==old,
               'Cannot certify sensitivity result')
        idx = seq.index(STORY)
        a,b = seq[idx-1],seq[idx+1]
        expect(a in stores and b in stores and OTHER in (a,b),'Review the inserted block')
        where = [x for x in seq if x!=STORY]
        if field=='recorded':
            reference = where
        else:
            expect(reference==where,'More than one insertion changed')
        pa,pb,pq = [xyz(places[i]) for i in [a,b,STORY]]
        cost = distance(pa,pq)+distance(pq,pb)-distance(pa,pb)
        result[field] = dict(previous=a,following=b,added_m=round(cost*1e3,3),
                             group_lower_km=cert['lower_added_km'], group_upper_km=cert['upper_added_km'],
                             next_best_lower_km=cert['second_lower_added_km'])
        print(field,result[field])
    expect(float(result['recorded']['group_upper_km'])<2<float(result['simulated']['group_lower_km']),
           'Two kilometre claim invalidated')
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args = cli.parse_args()
    obj = study()
    payload = json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n'
    deliver(DEST/'iguatemi.json',payload.encode(),args.write)
