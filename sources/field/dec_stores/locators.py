"""Read the public restaurant lists embedded in regional brand pages.

Use saved HTML only. No sign-in, prices, phone numbers or real-time availability.
"""
from collections import Counter
from html import unescape
import hashlib
import json
from math import isfinite
from pathlib import Path
import re

URLS = {
    'AM': 'https://www.kfcarmenia.com/en/stores',
    'BB': 'https://www.ordermykfc.com/stores',
    'CY': 'https://www.kfc.com.cy/en/contact-us',
    'DO': 'https://www.kfc.com.do/stores',
    'GE': 'https://www.kfc.com.ge/en/stores',
    'GR': 'https://www.kfc.gr/stores',
    'GY': 'https://www.kfcgy.com/stores',
    'JM': 'https://www.kfcjamaica.com/stores',
    'KG': 'https://www.kfc.kg/en/stores',
    'KZ': 'https://www.kfc.kz/ru/stores',
    'MX': 'https://kfc.com.mx/stores',
    'PA': 'https://www.kfc-panama.com/stores',
    'PH': 'https://www.kfc.com.ph/stores',
    'PR': 'https://www.kfcpuertorico.com/es/store-locator',
    'SI': 'https://www.kfc.si/stores',
    'SX': 'https://kfc-sxm.com/stores',
    'TJ': 'https://www.kfc.tj/en/contact-us',
    'TZ': 'https://www.kfc.co.tz/stores',
    'ZW': 'https://www.kfc.co.zw/stores',
    'mcd-CZ': 'https://restaurace.mcdonalds.cz/',
    'mcd-HK': 'https://www.mcdonalds.com.hk/en/find-a-restaurant/',
    'mcd-ID': 'https://www.mcdonalds.co.id/locations',
    'mcd-SK': 'https://restauracie.mcdonalds.sk/',
    'mcd-UA': 'https://restaurants.mcdonalds.ua/',
    'mcd-PH': 'https://www.mcdonalds.com.ph/store-locator',
    'mcd-TH': 'https://www.mcdonalds.co.th/storeLocations',
}

CARDS = set('BB DO GY JM MX PA PH SX TZ ZW'.split())
CARD = re.compile(r'\{"id":"[^"]+","slug":"[^"]+","name":"[^"]+","address":')
DECODER = json.JSONDecoder()
FIELDS = 'market ref name address lat lon slug status'.split()


def decimal(v, maximum):
    if v is None:
        return ''
    x = float(v)
    if not isfinite(x) or abs(x) > maximum:
        raise ValueError(v)
    return f'{x:.7f}'


def item(market, ref, title, address, lat, lon, slug='', status='listed'):
    lat, lon = decimal(lat, 90), decimal(lon, 180)
    if not lat or not lon or (not float(lat) and not float(lon)):
        status = 'unlocated'
    elif re.search(r'coming soon|test store', title, re.I):
        status = 'placeholder'
    return dict(market=market, ref=str(ref), name=' '.join(title.split()),
                address=' '.join((address or '').split()), lat=lat, lon=lon,
                slug=slug, status=status)


def after(text, prefix):
    _, present, body = text.partition(prefix)
    if not present:
        raise ValueError('Missing locator list')
    return DECODER.raw_decode(body)[0]


def records(market, text):
    if market == 'mcd-PH':
        start = '<store-locator :stores="'
        for r in json.loads(unescape(text.partition(start)[2].split('"', 1)[0])):
            status = 'listed' if r['status'] == 1 else 'inactive'
            yield item(market, r['consistently_store_code'], r['name'], r['address'],
                       r['latitude'], r['longitude'], r['slug'], status)
    elif market == 'mcd-TH':
        for r in after(text, 'window.storesJson = '):
            if r['detailUrl'] != URLS[market] + '/' + r['id']:
                raise ValueError(r['id'])
            yield item(market, r['id'], r['name'], r['address'], r['lat'], r['lng'])
    elif market in ('mcd-CZ', 'mcd-SK', 'mcd-UA', 'mcd-HK'):
        if market in ('mcd-HK', 'mcd-UA'):
            text = text.replace(r'\"', '"')
        for r in after(text, '"restaurants":'):
            if market == 'mcd-HK':
                yield item(market, r['rid'], r['name'], r['address'], r['lat'], r['lng'])
            else:
                address = ', '.join(filter(None, (r['address'], r['city'])))
                status = 'listed' if r['status'] == 'open' else 'inactive'
                yield item(market, r['mcd_id'], r['name'], address, r['latitude'],
                           r['longitude'], r['slug'], status)
    elif market == 'mcd-ID':
        data = DECODER.raw_decode(text[text.index('{"type":"FeatureCollection"'):])[0]
        for f in data['features']:
            p = f['properties']
            lon, lat = f['geometry']['coordinates']
            try:
                valid = -12 < float(lat) < 7 and 94 < float(lon) < 142
            except (TypeError, ValueError):
                valid = False
            if not valid:
                # Missing or multiple decimal marks. Keep in the ledger without guessing.
                lat = lon = None
            # Closed may only reflect the time of day. Keep it in the hold ledger.
            status = 'listed' if p['opening'].startswith('Open') else 'hours_unclear'
            yield item(market, p['id'], p['merchant'], p['crossStreet'], lat, lon, status=status)
    elif market in CARDS:
        raw = text.replace(r'\"', '"')
        for hit in CARD.finditer(raw):
            r, _ = DECODER.raw_decode(raw[hit.start():])
            xy = r['coordinates']
            if not re.fullmatch(r'[a-zA-Z0-9_.-]+', r['slug']):
                raise ValueError(r['slug'])
            # A closed-for-the-night delivery counter can still have weekly hours.
            status = 'listed' if any(r['hoursThisWeek']) else 'hours_unclear'
            yield item(market, r['id'], r['name'], r['address'], xy['latitude'],
                       xy['longitude'], r['slug'], status)
    elif market == 'PR':
        for r in after(text, '"chainStores":{"error":false,"msg":'):
            a = r['address']
            if a['countryCode'] != market:
                raise ValueError(r['id'])
            status = 'listed' if r['status'] == 'Active' else 'inactive'
            yield item(market, r['id'], r['title']['es_ES'], a['formatted'],
                       a['latLng']['lat'], a['latLng']['lng'], status=status)
    else:
        # Prefer branch records with IDs. Map pins may collapse a missing pair to 0,0.
        for r in after(text, '"locations":'):
            status = 'temporary' if r['temporarily_closed'] else 'listed'
            yield item(market, r['id'], r['title'], r['address'], r['lat'], r['lng'], status=status)


def extract(market, cache):
    raw = (Path(cache) / (market.lower() + '.html')).read_text(encoding='utf-8')
    rows = sorted(records(market, raw), key=lambda r: r['ref'])
    if not rows or len({r['ref'] for r in rows}) != len(rows):
        raise ValueError(f'{market} missing or repeated IDs')
    if market in CARDS and len(rows) != raw.count(r'\"coordinates\":{\"latitude\":'):
        raise ValueError(f'{market} recheck map count')
    counts = Counter((r['lat'], r['lon']) for r in rows if r['status'] == 'listed')
    for r in rows:
        if r['status'] == 'listed' and counts[r['lat'], r['lon']] > 1:
            r['status'] = 'coincident'
    return rows


def digest(rows):
    selected = [[p[k] for k in FIELDS] for p in rows]
    data = json.dumps(selected, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(data).hexdigest()
