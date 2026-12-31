"""Audit every country_conflict / off_land record from the frozen locator feed."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys

from shapely.geometry import LineString, Point, shape
from shapely.affinity import scale, translate
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_near.audit import baseline, raw_records, xyz
from tools.extra import deliver, csv_bytes
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence
from tools.verify import R, distance, expect, rows


def archive(bank, complete=False):
    if complete:
        proof = []
        for r in raw_records():
            if r['world'] in bank or (r['source'] == 'atp' and not r['id']):
                proof.append(r)
        expect(proof == list(bank.values()), 'Unmatched country/shore records')
    selected = {n: p for n,p in bank.items() if p['source']=='atp' and not p['id']}
    expect(Counter(r['disposition'] for r in selected.values()) ==
           {'off_land':12,'country_conflict':53}, 'Expected 65 locator exclusions')
    return selected


def plus_code():
    """Short address H7G6+Q6W in the 30 N, 32 E cell (Ismailia)."""
    digits = '23456789CFGHJMPQRVWX'
    lat, lon = 30, 32
    for (a,b), step in zip(('H7','G6','Q6'),(.05,.0025,.000125)):
        lat += digits.index(a)*step
        lon += digits.index(b)*step
    row, column = divmod(digits.index('W'),4)
    return dict(lat=lat+(row+.5)*.000125/5, lon=lon+(column+.5)*.000125/4)


def geography(bank, geo):
    for r in rows(HERE/'india.csv'):
        locator, other = bank[r['atp_line']], bank[r['overture_line']]
        expect(all(r[k] == locator[k] == other[k] for k in ('lat','lon','geo_country'))
               and (locator['ref'],locator['source_id'],other['source_id']) ==
                   (r['ref'],r['atp_id'],r['overture_id']), 'India location')
        x,y = float(r['lon']),float(r['lat'])
        sy = math.pi*R*1000/180
        sx = sy*math.cos(math.radians(y))

        def local(which):
            code = ('node/' if r[which]=='245726854' else 'way/') + r[which]
            return scale(translate(geo[code],-x,-y),sx,sy,origin=(0.,0.))

        origin = Point(0,0)
        border = local('boundary')
        for obj, key in ((border,'border_m'),(local('road'),'road_m')):
            expect(abs(origin.distance(obj)-float(r[key]))<.01, key)
        segment = LineString([origin,local('witness').centroid])
        expect(segment.intersects(border) == (r['ref']=='369631'), r['ref'])


def check(old, records, bank):
    geo = {f['id']:shape(f['geometry']) for f in json.loads((HERE/'places.geojson').read_text())['features']}
    geography(bank,geo)
    regions = defaultdict(set)
    for r in rows(HERE/'areas.csv'):
        regions[r['row']].add(r['code'])
    trees = {}
    for brand in ('mcd','kfc'):
        pts = [p for p in old.values() if p['brand'] == brand]
        trees[brand] = pts, cKDTree(xyz(pts))
    review = list(rows(HERE/'review.csv'))
    expect(len(review)==len(records)==65 and {r['row'] for r in review}==set(records), '65 reviews')
    expect(Counter(r['decision'] for r in review) == {'add':33,'keep':29,'edit':2,'linked':1}, 'Screen')
    for r in review:
        k, action, uid = r['row'], r['decision'], r['id']
        p = records[k]
        expect((r['issue'],r['brand'],r['original'],r['coarse'],r['ref']) ==
               tuple(p[f] for f in ('disposition','brand','country','geo_country','ref')), k)
        evidence(dict(r,id=k))
        pts, tree = trees[p['brand']]
        candidates = [pts[j] for j in tree.query(xyz([p])[0],k=3)[1]]
        nearest = min(candidates,key=lambda t:distance(p,t))
        expect(nearest['id']==r['nearest'] and abs(distance(p,nearest)*1000-float(r['distance_m']))<.001,
               'Nearest '+k)
        if action == 'linked':
            expect(k=='38937' and not uid and p['ref']=='PTOCODE1', 'Paderno')
            continue
        if action == 'keep':
            expect(uid in old and old[uid]['brand']==r['brand'] and not r['lat'], k)
            if uid!=nearest['id']:
                expect(k=='25330' and 'Gate Mall' in old[uid]['address'] and
                       uid==bank['230458']['id'], 'Kuwait')
            continue
        if action == 'edit':
            anchor = bank[r['point']]
            expect(anchor['disposition']=='anchor' and anchor['id']==uid and distance(anchor,r)==0,k)
            expect(uid == nearest['id'] and distance(old[uid],r)==0 and
                   r['market']=='LU' and 'LU' in regions[k+'R'], k)
            continue
        lookup = k+'R' if k in ('1692','13200','26641') else k
        expect(r['market'] in regions[lookup], 'OSM region '+k)
        expect(uid==addition_id(p) and uid not in old, uid)
        if r['precision']=='building':
            footprint = {'10816':'959763116','16342':'435229435','20215':'167269615',
                         '27132':'1327811870','32308':'852999585','36841':'858986027'}
            polygon = geo['way/'+footprint[k]]
            expect(polygon.is_valid and polygon.covers(Point(float(r['lon']),float(r['lat']))),k)
        key = r['point']
        if key=='swap':
            expect(k=='1692' and (p['lon'],p['lat'])==(r['lat'],r['lon']) and
                   distance(plus_code(),r)*1000 < 7, 'Chillout')
        else:
            loc = bank[key]
            expect(all(loc[f]==r[f] for f in ('brand','lat','lon')) and loc['id'] not in old, key)
            if key!=k and loc['source']=='osm':
                expect(geo[loc['source_id']].covers(Point(float(r['lon']),float(r['lat']))), key)
            if key!=k and loc['source']=='fsq':
                ov = bank[{'121646':'212090','123408':'228148'}[key]]
                expect(distance(ov,r)<.016 and ov['brand']==r['brand'], key)
        expect(distance(r,min((pts[j] for j in tree.query(xyz([r])[0],k=3)[1]),
                              key=lambda t:distance(r,t)))>.200, 'Duplicate candidate '+k)
    return review


def audit(complete=False,write=False):
    bank = {r['world']:r for r in rows(HERE/'inputs.csv')}
    records = archive(bank,complete)
    review = check(baseline(),records,bank)
    extra,removed = [],[]
    link = 'sources/field/dec_coast/'
    for r in review:
        k, action = r['row'],r['decision']
        if action not in ('add','edit'):
            continue
        p = records[k]
        files = ['review.csv','inputs.csv','areas.csv','places.geojson']
        if r['market']=='IN':
            files.append('india.csv')
        common = dict(id=r['id'],action=action,reason=r['reason'],url=r['url'],second_url=r['second_url'],
                      review_file='|'.join(link+f for f in files))
        if action=='edit':
            removed.append(dict(**common,same_as=''))
        # Keep the restaurant number on a cross-border attribution change.
        source, ref = p['source'], p['source_id']
        if k=='33391':
            source, ref = 'locator', bank[r['point']]['ref']
            expect(ref=='44208006','Remich branch')
        extra.append(dict(**common, country=r['market'],brand=r['brand'],city=r['city'],name=r['name'],
                          address=r['address'],lat=r['lat'],lon=r['lon'],source=source,
                          source_id=ref,precision=r['precision'],radius_m='',
                          flags='fieldcheck|'+r['precision']+'|check',review_id='world-'+k,
                          basis='品牌目录、行政边界和地址复核'))
    for name, fields, data in [('extra.csv',EXTRA,extra), ('remove.csv',REMOVE,removed)]:
        deliver(HERE/name,csv_bytes(fields,sorted(data,key=lambda r:r['id'])),write)
    print('65 exceptions, 33 additions, 2 edits, 29 matches and 1 Italian cross-reference')


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--archive',action='store_true',help='Check the full input snapshot, including exclusions')
    parser.add_argument('--write',action='store_true')
    opt = parser.parse_args()
    audit(opt.archive,opt.write)
