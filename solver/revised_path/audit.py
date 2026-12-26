"""Check each revised open path without assuming a bound for the old point set."""

from collections import Counter, defaultdict
import csv
from decimal import Decimal
import hashlib
from itertools import product
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import audit
from tools.verify import expect, geometry


def normalized(row):
    lat, lon = Decimal(row['lat']), Decimal(row['lon'])
    if lat.copy_abs() == 90:
        lon = Decimal(0)
    elif lon == 180:
        lon = Decimal(-180)
    return lat, lon


def no_pass_through(coords, vectors, chords, upper):
    """Prove that no positive leg contains a third site, including a tangency."""
    # Projected floor chord c differs from the real chord by < 5 units.
    # Any site on the minor arc is at most that far from its first endpoint.
    # Allow another 4 units for the projection of that endpoint and the site.
    groups = defaultdict(list)
    for i, c in enumerate(chords):
        if coords[i] != coords[i + 1]:
            groups[(c + 8).bit_length()].append(i)
    checked = 0
    for shift, queries in groups.items():
        cells = defaultdict(list)
        for j, (x, y, z) in enumerate(vectors):
            cells[x >> shift, y >> shift, z >> shift].append(j)
        for i in queries:
            p, q = vectors[i:i+2]
            x, y, z = (v >> shift for v in p)
            limit = (chords[i] + 9)**2
            for cell in product(range(x-1, x+2), range(y-1, y+2), range(z-1, z+2)):
                for j in cells.get(cell, ()):
                    if coords[j] == coords[i] or coords[j] == coords[i+1]:
                        continue
                    d2 = audit.squared(p, vectors[j])
                    if d2 >= limit:
                        continue
                    checked += 1
                    a = math.isqrt(d2)
                    b = math.isqrt(audit.squared(q, vectors[j]))
                    expect(a + b - 8 > upper[i] or audit.arc(a) + audit.arc(b) > upper[i],
                           f'Cannot exclude stop {j+1} on leg {i+1} to {i+2}')
    return checked


def verify(path, points, seed):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        expect(reader.fieldnames == ['seq', 'id', 'leg_km', 'total_km'], 'Wrong route columns')
        table = list(reader)
    expect(all(None not in row and all(row.values()) for row in table), 'Malformed route row')
    order = [row['id'] for row in table]
    n = len(order)
    expect(n >= 3 and n == len(points) and set(order) == points.keys(), 'Wrong stop set')
    expect(len(seed) == n and set(seed) == points.keys(), 'Wrong seed set')
    locations = [points[k] for k in order]
    coords = [normalized(row) for row in locations]
    runs = sum(a != b for a, b in zip(coords, coords[1:])) + 1
    expect(runs == len(set(coords)), 'Returned to a previously visited site')
    shape = geometry(locations)
    expect(not shape['crossing_pairs'] and not shape['overlap_pairs'], 'Unsuitable geometry')
    vectors = [audit.project(c) for c in coords]
    chords = [math.isqrt(audit.squared(a, b)) for a, b in zip(vectors, vectors[1:])]
    upper = [audit.arc(c, upper=True) for c in chords]
    lo = hi = 0
    for i, row in enumerate(table):
        expect(int(row['seq']) == i+1, 'Position mismatch')
        left = audit.arc(chords[i-1]) if i else 0
        right = upper[i-1] if i else 0
        lo += left
        hi += right
        expect(audit.within(row['leg_km'], left, right, 10**5), f'Bad leg {i+1}')
        expect(audit.within(row['total_km'], lo, hi, 10**7), f'Bad running total {i+1}')
    moves = audit.reversals(coords, vectors, chords, upper)
    shape['pass_through_candidates'] = no_pass_through(coords, vectors, chords, upper)
    shape['pass_through_sites'] = 0

    def edges(ids):
        return {tuple(sorted(pair)) for pair in zip(ids, ids[1:])}

    chosen, start = edges(order), edges(seed)
    expect(len(chosen) == n - 1 and order[0] != order[-1], 'Not an open simple path')
    # Shared undirected edges cancel exactly in the saving.
    sites = dict(zip(order, coords, strict=True))
    index = dict(zip(coords, vectors, strict=True))

    def site_edges(links):
        return Counter(tuple(sorted((sites[a], sites[b]))) for a, b in links
                       if sites[a] != sites[b])

    def length(links, up):
        return sum(count * audit.arc(math.isqrt(audit.squared(index[a], index[b])), upper=up)
                   for (a, b), count in links.items())

    before, after = site_edges(start), site_edges(chosen)
    old, new = before - after, after - before
    gain_lo = length(old, False) - length(new, True)
    gain_hi = length(old, True) - length(new, False)
    expect(gain_lo >= 0, 'Cannot certify non-increasing length')
    return dict(stops=n, sites=runs, first=order[0], last=order[-1],
                route_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                route_interval_km=[audit.km(lo), audit.km(hi)],
                seed_interval_km=[audit.km(length(before, up)) for up in (False, True)],
                saved_interval_km=[audit.km(gain_lo), audit.km(gain_hi)],
                changed_pairs=len(chosen - start), geometry=shape, **moves)
