"""Simplify the two street and hydrography insets. Background only, no network."""
import argparse
import hashlib
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

from shapely import LineString, MultiLineString, box, get_parts, line_merge

HERE = Path(__file__).resolve().parent
VIEWS = {
    'both': (120.304, 30.43175, 7.8),
    'mcd': (120.154, 30.6335, 130),
    'detail': (120.313, 30.41195, 13),
}
FRAME = box(-2, -2, 482, 266)


def plate(cache, key):
    name = 'mcd' if key == 'detail' else key
    raw = (cache / (name + '.json')).read_bytes()
    data = json.loads(raw)
    assert 'remark' not in data
    x, y, width = VIEWS[key]
    dy = math.radians(1) * 6371.0088 * 480 / width
    dx = dy * math.cos(math.radians(y))
    def project(p):
        return (240 + dx * (p['lon'] - x), 132 - dy * (p['lat'] - y))

    shapes = defaultdict(list)
    for way in data['elements']:
        tags = way['tags']
        road = tags.get('highway')
        if road:
            group = 'trunk' if road in ['motorway', 'trunk', 'primary'] else 'street'
        elif tags.get('railway'):
            group = 'rail'
        elif tags.get('leisure') == 'park':
            group = 'park'
        else:
            group = 'lake' if tags.get('natural') == 'water' else 'river'
        for keep, seq in itertools.groupby(way['geometry'], bool):
            if not keep:
                continue
            pts = [project(p) for p in seq]
            if len(pts) < 2:
                continue
            line = LineString(pts)
            if group in ('park', 'lake') and not line.is_ring:
                continue
            for part in get_parts(line.intersection(FRAME)):
                if part.geom_type == 'LineString' and part.length >= 0.5:
                    shapes[group].append(part)
    layers = {}
    for role, lines in shapes.items():
        parts = get_parts(line_merge(MultiLineString(lines)))
        paths = set()
        for part in parts:
            if part.length < (3.2 if role in ('street', 'river') else 1.5):
                continue
            segments = list(part.simplify(.72, preserve_topology=False).coords)
            points = [k for k, _ in itertools.groupby((round(a), round(b)) for a, b in segments)]
            if len(points) < 2:
                continue
            path = 'M' + ' '.join(f'{a},{b}' for a, b in points)
            if role in ('park', 'lake') and points[0] != points[-1]:
                continue
            paths.add(path)
        layers[role] = ''.join(sorted(paths))
    return dict(center=[x, y], widthKm=width, layers=layers, time=data['osm3s']['timestamp_osm_base'],
                sha256=hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', required=True, type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = {key: plate(args.cache, key) for key in VIEWS}
    text = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + '\n'
    path = HERE / 'plates.json'
    if args.write:
        path.write_text(text, encoding='utf8')
    assert path.read_text(encoding='utf8') == text
    for name, frame in result.items():
        print(name, {key: len(content) for key, content in frame['layers'].items()})
