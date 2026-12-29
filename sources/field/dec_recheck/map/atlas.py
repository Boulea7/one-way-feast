"""Generate north-up detail maps for each of the 17 additions. No tiles or live services."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from shapely import LineString, Point, Polygon, box
from shapely.affinity import affine_transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from sources.cnroad.audit import point
from sources.field.dec_recheck.audit import load_map, meters, rows
from sources.field.dec_stores.map.island import check_path
from tools.extra import deliver
from tools.verify import expect

OUT = HERE/'districts.json'
CREDIT = '© OpenStreetMap contributors, ODbL 1.0'
WIDTH, HEIGHT = 352, 232
EXTENT = (WIDTH, HEIGHT)
# Sub-pixel coordinates are integers in a space twice the rendered size.
LIMIT = box(-3, -3, WIDTH+3, HEIGHT+3)
BATCH = ('5 31 37', '1 2 9 18 19', '20 27 28 40 41', '42 45 58 60')
LAYERS = {'park', 'water', 'river', 'block', 'main', 'street', 'alley'}


def dpath(g):
    if g.is_empty:
        return ''
    if hasattr(g, 'geoms'):
        return ''.join(dpath(x) for x in g.geoms)
    polygon = g.geom_type == 'Polygon'
    if not polygon and g.geom_type != 'LineString':
        return ''
    seq = (g.exterior if polygon else g).coords
    v = [(round(x*2), round(y*2)) for x, y in seq]
    if len(set(v)) < (3 if polygon else 2):
        return ''
    return 'M'+' '.join(f'{x},{y}' for x, y in (v[:-1] if polygon else v))+('Z' if polygon else '')


def streets(raw):
    for way in raw['elements']:
        tags = way['tags']
        road = tags.get('highway', '').removesuffix('_link')
        if tags.get('building') and tags['building'] != 'no':
            layer = 'block'
        elif road in ('trunk', 'motorway', 'primary', 'secondary', 'tertiary'):
            layer = 'main'
        elif road in ('pedestrian', 'residential', 'living_street', 'unclassified'):
            layer = 'street'
        elif road:
            layer = 'alley'
        elif tags.get('natural') == 'water':
            layer = 'water'
        elif tags.get('waterway'):
            layer = 'river'
        else:
            layer = 'park'
        coords = [(p['lon'], p['lat']) for p in way['geometry']]
        if layer in ('block', 'park', 'water'):
            if len(coords) < 4 or coords[0] != coords[-1]:
                continue
            geom = Polygon(coords)
            if not geom.is_valid:
                continue
        else:
            geom = LineString(coords)
        yield layer, geom, way['id']


def frame(record, old, compare, shapes, context):
    """Local equirectangular projection. One scale for both axes."""
    site = point(record)
    ref = record['source_id']
    outline = shapes[ref]
    extra = shapes['way/1551346368'] if record['review_id'] == 'door-5' else None
    unit = 6371008.8 * math.pi/180
    band = math.cos(math.radians(site.y))*unit
    # Keep the close view centred. The wider view always contains every old marker.
    if compare:
        pts = [*old, site]
        x0, y0 = (min(v.x for v in pts)+max(v.x for v in pts))/2, (min(v.y for v in pts)+max(v.y for v in pts))/2
        span = (max(abs(v.x-x0)*band for v in pts), max(abs(v.y-y0)*unit for v in pts))
        scale = min(120/max(1, span[0]), 70/max(1, span[1]), 90/int(record['radius_m']))
    else:
        x0, y0 = site.x, site.y
        (left, top, right, bottom) = outline.bounds
        scale = min(120/(max(x0-left, right-x0)*band), 80/(max(y0-top, bottom-y0)*unit), .95)
    transform = [scale*band, 0, 0, -scale*unit, WIDTH/2-x0*scale*band, 113+y0*scale*unit]
    def xy(p):
        return [round(v, 2) for v in affine_transform(p, transform).coords[0]]

    step = 10**math.floor(math.log10(66/scale))
    unit_m = next(step*i for i in (5, 2, 1) if step*i*scale <= 66)
    result = dict(stop=xy(site), old=[xy(p) for p in old] if compare else [],
                  outline=dpath(affine_transform(outline, transform).intersection(LIMIT)),
                  adjacent=dpath(affine_transform(extra, transform).intersection(LIMIT)) if extra is not None else '',
                  bar=unit_m, width=round(scale*unit_m, 2))
    if context is None:
        return result
    field = box(x0-185/scale/band, y0-129/scale/unit, x0+185/scale/band, y0+129/scale/unit)
    parts = defaultdict(list)
    for layer, g, wid in context:
        if (not field.intersects(g) or 'way/'+str(wid) == ref or
                (layer in ('block', 'alley') and scale < .22)):
            continue
        geo = affine_transform(g, transform).intersection(LIMIT)
        if geo.is_empty or (layer == 'block' and geo.area < 7):
            continue
        piece = dpath(geo.simplify(.55))
        if piece:
            parts[layer].append(piece)
    return dict(result, layers={k: ''.join(sorted(v)) for k, v in sorted(parts.items())})


def build(cache=None):
    """Only keep short clipped paths, anonymised review points and stop IDs."""
    _, shapes = load_map()
    docs = {r['case']: r for r in rows(HERE.parent/'review.csv')}
    earlier = {r['id']: r for r in rows(ROOT/'data/review.csv.gz') if r['country'] == 'CN'}
    stops = {r['review_id'][5:]: r for r in rows(HERE.parent/'extra.csv')}
    maps, files = {}, []
    for index, group in enumerate(BATCH):
        context = None
        if cache:
            blob = (cache/f'{index}.json').read_bytes()
            data = json.loads(blob)
            expect('remark' not in data and data['elements'], 'No map data')
            files.append({'date': data['osm3s']['timestamp_osm_base'], 'sha256': sha256(blob).hexdigest()})
            context = list(streets(data))
        for key in group.split():
            stop = stops[key]
            origin = [point(earlier[docs[k]['ref']]) for k in ([key, '39'] if key == '31' else [key])]
            maps[stop['id']] = dict(case=key, distance=[round(meters(point(stop), p)) for p in origin],
                                    detail=frame(stop, origin, False, shapes, context),
                                    compare=frame(stop, origin, True, shapes, context))
    expect(stops.keys() == {v['case'] for v in maps.values()} and len(maps) == 17, 'Map coverage')
    return dict(credit=CREDIT, size=EXTENT, files=files, maps=maps)


def verify(doc, expected):
    expect(doc['credit'] == CREDIT and doc['size'] == list(EXTENT) and len(doc['files']) == len(BATCH),
           'Street map metadata')
    expect(doc['maps'].keys() == expected['maps'].keys(), 'Map index')
    for key, site in doc['maps'].items():
        for mode in ['detail', 'compare']:
            layers = site[mode].get('layers')
            expect(layers and layers.keys() <= LAYERS and ('street' in layers or 'main' in layers),
                   'Missing roads '+key)
            for name, path in layers.items():
                check_path(name, path, (WIDTH*2, HEIGHT*2), 6)
            expect({k: v for k, v in site[mode].items() if k != 'layers'} == expected['maps'][key][mode],
                   'Geometry '+key)
        expect(site['case'] == expected['maps'][key]['case'] and
               site['distance'] == expected['maps'][key]['distance'], 'Historical references '+key)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive', type=Path, help='Directory containing 0.json through 3.json')
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    if args.write and not args.archive:
        cli.error('Supply --archive with --write')
    if args.archive:
        packed = (json.dumps(build(args.archive), ensure_ascii=False, separators=(',', ':'))+'\n').encode()
    else:
        packed = OUT.read_bytes()
    verify(json.loads(packed), build())
    deliver(OUT, packed, args.write)
    print('Checked both views and all historical positions for 17 addresses.')
