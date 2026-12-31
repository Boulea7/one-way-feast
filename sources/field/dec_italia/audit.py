"""Bind all Italian KFC directory numbers to the earlier stop register and the change set."""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT))
from sources.field.dec_near.audit import baseline, raw_records
from tools.extra import deliver, csv_bytes
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence
from tools.verify import distance, expect, rows

SNAPSHOT = 'b76be91302aa1f2c17158008fb8d7763a657d6ef758d43298a6fd23c5ca9679c'


def website(path, review):
    raw = path.read_bytes()
    expect(hashlib.sha256(raw).hexdigest()==SNAPSHOT, 'Not the 2026-12-31 Italian directory')
    element = re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw,re.S)
    data = json.loads(element[1])['props']['pageProps']
    markers = {m['id']:m for m in data['markers']}
    expect(len(data['markers'])==len(data['data']['items'])==len(markers)==183,'Two directory views')
    expect({s['id'] for s in data['data']['items']}==set(review)==set(markers),'Number join')
    for store in data['data']['items']:
        n = store['id']
        raw, labels, pin = review[n],store['labels'],markers[n]
        expect(pin['title'].strip()==raw['title']==labels['title'].strip()
               and all(raw[k]==labels[k].strip() for k in ('address','zip','province')),n)
        expect(len(store['timetables'][0]['times'])==int(raw['days'])
               and str(store['mo']['visible'])==raw['mobile_visible'],n)
        for name,short,key in [('latitude','lat','lat'),('longitude','lon','lng')]:
            expect(float(raw['official_'+short])==store['geo'][name]==pin[key],n)


def audit(html=None, complete=False, write=False):
    old = {k:r for k,r in baseline().items() if r['brand']=='kfc' and r['country']=='IT'}
    bank = list(rows(HERE/'inputs.csv'))
    if complete:
        keys = {p['world'] for p in bank}
        expect(bank == [p for p in raw_records() if p['world'] in keys],'Original records')
    rs = list(rows(HERE/'review.csv'))
    review = {p['number']: p for p in rs}
    expect(len(review)==len(rs)==183 and len(old)==175,'Directory size')
    expect(Counter(r['decision'] for r in rs)=={'add':13,'omit':7,'hold':2,'keep':161},'Actions')
    expect({p['old_id'] for p in rs if p['old_id']} |
           {p['id'] for p in rs if p['decision']=='omit'}==set(old), 'Unclassified previous ID')
    if html:
        website(html,review)
    geo = {f['id']:shape(f['geometry']) for f in json.loads((HERE/'places.geojson').read_text())['features']}
    expect(review['1264']['decision']=='hold' and 'Test' in review['1264']['title']
           and float(review['1264']['official_lat'])==float(review['1264']['official_lon'])==0,'Test account')
    expect(review['906']['decision']=='hold' and 'NCR' in review['906']['title']
           and review['906']['id']==review['1901']['id'] and review['906']['address']==review['1901']['address'],
           'Secondary entry')
    linked = next(r for r in rows(HERE.parent/'dec_coast/review.csv') if r['row']=='38937')
    expect(linked['decision']=='linked' and linked['ref']=='PTOCODE1','Brianza')
    expect(any(r['ref']=='PTOCODE2' and r['decision']=='hold'
               for r in rows(HERE.parent/'dec_locator/decisions.csv')), 'Historical Pavia lead')
    extra,removed,active = [],[],set()
    link = 'sources/field/dec_italia/'
    for n,p in review.items():
        k,uid,action = p['old_id'],p['id'],p['decision']
        official = dict(lat=p['official_lat'],lon=p['official_lon'])
        if action=='hold':
            continue
        expect(uid and uid not in active, 'More than one number bound to '+uid)
        active.add(uid)
        if action=='keep':
            expect(k==uid and (distance(old[k],official)<.130 or n=='812'),n)
            continue
        evidence(p)
        files = ['review.csv','places.geojson']
        if action=='omit':
            expect(k!=uid and k in old and uid in old,n)
            expect(any(r['id']==k and r['ref']==n for r in bank)
                   and any(r['id']==uid and r['source']=='osm' for r in bank),n)
            expect(.2<distance(old[k],old[uid])<.7,'Same vicinity '+n)
            files.append('inputs.csv')
            removed.append(dict(id=k, action='omit', reason=p['reason'], url=p['url'],
                second_url=p['second_url'],same_as=uid,review_file='|'.join(link+f for f in files)))
            continue
        expect(action=='add' and p['city'] and not k and uid not in old,n)
        if p['precision']=='building':
            footprint = {'2196':'173283911','2219':'109697488','2235':'1078293025'}
            shape_at_pin = geo['way/'+footprint[n]]
            expect(shape_at_pin.is_valid and shape_at_pin.contains(Point(float(p['lon']),float(p['lat']))),n)
        if n in ('2196','2243'):
            feature = geo[p['origin']]
            pt = feature.representative_point()
            expect(feature.is_valid and feature.contains(Point(float(p['lon']),float(p['lat'])))
                   and p['lat']==f'{pt.y:.7f}' and p['lon']==f'{pt.x:.7f}',n)
        else:
            expect(p['origin']=='official' and distance(p,official)<.00001,n)
        expect(min(distance(p,q) for q in old.values())>.150, 'Already covered? '+n)
        basis = '品牌门牌、商场资料与地图轮廓' if n in ('2196','2243') else '意大利品牌目录与地址复核'
        item = dict(id=uid,source='locator',source_id='kfc-IT-'+n,brand='kfc',country='IT',action='add',
                    lat=p['lat'],lon=p['lon'],name=' '.join(p['title'].split()),address=p['address'],city=p['city'],
                    precision=p['precision'],reason=p['reason'],basis=basis,flags='fieldcheck|'+p['precision']+'|check',
                    radius_m='',url=p['url'],second_url=p['second_url'],review_id=n,
                    review_file='|'.join(link+f for f in files))
        expect(addition_id(item)==uid,uid)
        extra.append(item)
    expect((set(old)-{p['id'] for p in removed}) | {p['id'] for p in extra} == active and
           len(active)==181,'No unmatched Italian stop IDs')
    for name, fields, data in [('extra.csv',EXTRA,extra), ('remove.csv',REMOVE,removed)]:
        deliver(HERE/name,csv_bytes(fields,sorted(data,key=lambda r:r['id'])),write)
    print('Italy: 183 numbers, 181 retained identities, 13 additions, 7 aliases, 2 exclusions')


if __name__=='__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('--html',type=Path,help='Optional frozen www.kfc.it/ristoranti response')
    ap.add_argument('--archive',action='store_true')
    ap.add_argument('--write',action='store_true')
    opt = ap.parse_args()
    audit(opt.html,opt.archive,opt.write)
