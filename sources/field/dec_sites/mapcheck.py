"""Validate the exact OSM ways, including an optional one-pass comparison with a PBF."""
from hashlib import file_digest
import json
import re

from shapely.geometry import shape
from tools.verify import expect

PBF = '59f9b8c4e4456f830a64fc8a02ef7ba8afed4a5c218f1b66c001aee384dc4924'
STAMP = '2026-12-29T00:31:38Z'


def replay(features, archive):
    import osmium

    with archive.open('rb') as src:
        expect(file_digest(src, 'sha256').hexdigest() == PBF, 'China extract SHA-256')
    proc = osmium.FileProcessor(archive, osmium.osm.NODE | osmium.osm.WAY,
                                thread_pool=osmium.io.ThreadPool(1, 4))
    expect(proc.header.get('osmosis_replication_timestamp') == STAMP, 'China extract date')
    keys = {int(i.split('/')[1]) for i in features}
    proc.with_locations('sparse_file_array').with_filter(osmium.filter.IdFilter(sorted(keys)))
    seen = set()
    for item in proc:
        key = ('node/' if item.is_node() else 'way/') + str(item.id)
        if key not in features:
            continue
        f = features[key]
        props = f['properties']
        stamp = item.timestamp.strftime('%Y-%m-%dT%H:%M:%SZ')
        expect(key not in seen and props['version'] == item.version and props['time'] == stamp,
               'OSM version ' + key)
        expect(props['tags'].items() <= dict(item.tags).items(), 'OSM tags ' + key)
        kind = f['geometry']['type']
        if item.is_node():
            coords = [item.location.lon, item.location.lat]
        else:
            coords = [[n.lon, n.lat] for n in item.nodes]
            # libosmium's default WKB factory removes consecutive duplicate points.
            coords = [p for i, p in enumerate(coords) if not i or p != coords[i-1]]
            if kind == 'Polygon':
                coords = [coords]
        expect(coords == f['geometry']['coordinates'], 'OSM node order/coordinates ' + key)
        seen.add(key)
    expect(seen == features.keys(), 'OSM missing objects')
    print(f'Verified {len(seen)} objects with versions, tags and ordered coordinates in the PBF.')


def read_map(path, archive=None):
    frozen = json.loads(path.read_text())
    by_id = {f['id']: f for f in frozen['features']}
    expect(len(by_id) == len(frozen['features']) and frozen['timestamp'] == STAMP and
           frozen['sha256'] == PBF and 'ODbL' in frozen['attribution'], 'China extract')
    shapes, tags = {}, {}
    for k, f in by_id.items():
        meta = f['properties']
        g = shape(f['geometry'])
        expect(g.is_valid and not g.is_empty and (g.geom_type == 'Point') == k.startswith('node/')
               and re.fullmatch(r'(node|way)/[1-9]\d*', k) and 1 <= meta['version']
               and meta['time'] <= STAMP and meta['tags'], 'Shape ' + k)
        shapes[k], tags[k] = g, meta['tags']
    if archive:
        replay(by_id, archive)
    return shapes, tags
