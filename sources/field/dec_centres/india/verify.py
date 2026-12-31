"""Offline checks for the India mall comparison. Python 3.9+, no extra packages."""
import argparse
import csv
import html
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
STOPS = '7306dd37b444f27f8476c899e7f69d97ef2da1e26ee7cdf4aa304c769cdee832'
CHECKS = {
    'review.csv': '6554334d903da8efe2b5b6e04a49d1ea00815612d2620cd150135d6c9cd4dd36',
    'places.geojson': '88bfdee2714c1cff21e747fb7630e48a081bc0b04deb3159dbc7e47423a9aab8',
}
KEYS = {'post-2769':1494202308, 'post-3015':1443674663, 'post-2394':1466660592,
        'post-3482':1462071148, '361':583763173, '434':1040126396, '468':1212172826}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def distance(a, b):
    x, y, u, v = map(math.radians, (*a, *b))
    s = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return 12742017.6*math.asin(math.sqrt(min(1, s)))


def sections(ring, y):
    xs = sorted(a+(y-b)*(c-a)/(d-b) for (a,b),(c,d) in zip(ring,ring[1:])
                if (b > y) != (d > y))
    require(len(xs) % 2 == 0, 'unpaired edges')
    return list(zip(xs[::2], xs[1::2]))


def inside(p, ring):
    return any(a < p[0] < b for a,b in sections(ring,p[1]))


def location(ring):
    require(ring[0] == ring[-1] and len(set(map(tuple,ring))) == len(ring)-1, 'ring')
    ys = sorted(set(y for x,y in ring))
    middle = (ys[0]+ys[-1])/2
    y = (max(t for t in ys if t <= middle)+min(t for t in ys if t > middle))/2
    a,b = max(sections(ring,y),key=lambda pair: pair[1]-pair[0])
    p = (round((a+b)/2,7), round(y,7))
    require(inside(p,ring), 'rounded point outside')
    return p, math.ceil(max(distance(p,corner) for corner in ring))


def archives(rows, base):
    """Optional source-only replay, never fetch a site."""
    def norm(s):
        return re.sub('[^a-z0-9]', '', html.unescape(s).lower())

    def load(fname, sha):
        raw = (base/fname).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==sha, fname)
        return raw.decode('utf-8')

    home = load('CP.html', 'd74252abc68265ad85da6a8b06bdd9f6388b188f432acb4ffbb1794c9e4d05ce')
    landing = load('NE.html', 'a2457e982ba444a4fed1aff345eebedd2c4153198b0408ba757f544d5155c646')
    sitemap = load('sw.xml', '32c9da09fad63a9f153062f57d2555478ed20ce7f0771a749213ab43b744028d')
    reg = (r'<div class="store-item [^"]+" id="(post-[0-9]+)".*?data-city="([^"]+)".*?'
           r'<p>(.*?)</p>.*?dine-in-status para-text (\w+)')
    entries = {k:(norm(city),norm(addr),status)
               for k,city,addr,status in re.findall(reg,home,re.S)}
    reg = r'data-store-address="([^"]+)"\s*data-store-city="([^"]+)"'
    listed = {(norm(city),norm(addr)) for addr,city in re.findall(reg,landing)}
    paths = set(re.findall(r'<loc>(https://mcdelivery.co.in/restaurants/[^<]+)</loc>',sitemap))
    for r in rows:
        if r['operator']=='CPRL':
            city,addr,status = entries[r['key']]
            require((city,addr) in listed and status=='Open',r['key'])
            require(hashlib.sha256(addr.encode()).hexdigest()==r['address_sha256'],r['key'])
        else:
            require(r['brand_url'] in paths,r['key'])
    print('Matched both CPRL address snapshots and the 51 archived McDelivery paths.')


def compare(rows, stops=None, current=None):
    if current is None:
        require(hashlib.sha256(stops.read_bytes()).hexdigest() == STOPS, 'use v1.9.0 stops.csv')
        with stops.open(encoding='utf-8-sig',newline='') as f:
            current = list(csv.DictReader(f))
    points = {}
    for s in current:
        if s['brand'] == 'mcd':
            points[s['id']] = (float(s['lon']),float(s['lat']))
    require(len(current)==67197 and len(points)==42299, 'baseline size')
    for r in rows:
        if r['decision'] != 'check':
            continue
        p = (float(r['lon']),float(r['lat']))
        gap, key = min((distance(p,q),k) for k,q in points.items())
        require(r['nearest_id']==key and f'{gap:.2f}'==r['nearest_m'], 'nearest '+r['key'])
    print('Compared 7 proposed points with 42,299 McDonald’s in v1.9.0.')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stops',type=Path,help='Optional original v1.9.0 stops.csv')
    cli.add_argument('--archive',type=Path,help='Optional directory of CP.html, NE.html and sw.xml')
    args = cli.parse_args()
    rows = verify()
    if args.archive:
        archives(rows, args.archive)
    if args.stops:
        compare(rows, args.stops)


def verify():
    with (ROOT/'review.csv').open(encoding='utf-8-sig',newline='') as f:
        rows = list(csv.DictReader(f))
    doc = json.loads((ROOT/'places.geojson').read_text(encoding='utf-8'))
    fs = {f['id']:f for f in doc['features']}
    require(doc['type']=='FeatureCollection' and len(fs)==len(doc['features'])==8, 'map')
    require(len(rows)==len({r['key'] for r in rows})==61, 'row count or duplicate')
    require({r['key'] for r in rows if r['decision']=='check'} == set(KEYS), 'proposed set')
    require(sum(r['operator']=='CPRL' for r in rows)==10, 'operator')
    taken = []
    for r in rows:
        k = r['key']
        source = urlsplit(r['brand_url'])
        require(r['branch'] and r['basis'] and r['service']=='unverified', k)
        if r['operator']=='CPRL':
            require(re.fullmatch('post-[0-9]+',k) and source.hostname=='mcdindia.com'
                    and source.fragment==k and re.fullmatch('[0-9a-f]{64}',r['address_sha256']), k)
        else:
            require(r['operator']=='HRPL' and k.isdigit() and source.hostname=='mcdelivery.co.in'
                    and source.path.split('/')[3]==k and not r['address_sha256'], k)
        for name in ('brand_url','evidence','additional'):
            for url in filter(None, r[name].split('|')):
                require(url.startswith('https://') and urlsplit(url).hostname, 'link '+k)
        if r['decision']=='hold':
            require(not any(r[n] for n in ('lat','lon','radius_m','osm','nearest_id','nearest_m')), k)
            continue
        require(r['decision']=='check' and r['osm']=='way/'+str(KEYS[k]), k)
        require(r['address'] and r['evidence'] and r['nearest_id'], k)
        f = fs[r['osm']]
        require(f['geometry']['type']=='Polygon' and f['properties']['key']==k, k)
        ring, = f['geometry']['coordinates']
        p,radius = location(ring)
        require(p==(float(r['lon']),float(r['lat'])) and radius==int(r['radius_m']), k)
        require(float(r['nearest_m']) > radius and float(r['nearest_m']) > 200, 'baseline '+k)
        require(all(distance(p,q)>radius+rad for q,rad in taken), 'near '+k)
        taken.append((p,radius))
        if k=='468':
            node = fs['node/11736856481']
            require(node['properties']['name']=='Ashoka One' and
                    inside(node['geometry']['coordinates'],ring), 'mall node')
    for name,digest in CHECKS.items():
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,'checksum '+name)
    print('61 cases, 7 proposed mall representatives, 54 holds. No live status inferred.')
    return rows


if __name__=='__main__':
    main()
