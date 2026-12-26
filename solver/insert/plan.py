"""Insert new stops into a fixed open spherical itinerary."""
import io
import math
import os
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile

from tools import audit

HERE = Path(__file__).resolve().parent
D = audit.DIAMETER
HALF_LO = audit.RADIUS * audit.PI // audit.SCALE
HALF_HI = (audit.RADIUS * (audit.PI + 1) + audit.SCALE - 1) // audit.SCALE


def point(pair):
    lat, lon = map(Decimal, pair)
    xyz = audit.project((lat, lon))
    if lat.copy_abs() == 90:
        lon = Decimal(0)
    elif lon == -180:
        lon = Decimal(180)
    return (lat, lon), xyz, tuple(-x for x in xyz)


def short_arc(chord, upper):
    if not upper or 2 * (chord + 5) ** 2 < D * D:
        return audit.arc(chord, upper=upper)
    # Within a few integer units of 90 degrees, shrink the tail bound
    # less aggressively than audit.arc. No division by a small cosine.
    total = term = chord + 5
    square = term * term
    if 3 * square >= 2 * D * D:
        raise ArithmeticError('unexpected short-arc chord')
    for factor, denominator in audit.TERMS:
        term = (term * square * factor + denominator - 1) // denominator
        total += term
        if term == 1:
            break
    return total + 2 * term


def distance(a, b, upper):
    if a[0] == b[0]:
        return 0
    z = audit.squared(a[1], b[1])
    if 2 * z <= D * D:
        return short_arc(math.isqrt(z), upper)
    # For a long link, subtract the shorter arc to the antipode.
    other = math.isqrt(audit.squared(a[1], b[2]))
    return (HALF_HI if upper else HALF_LO) - short_arc(other, not upper)


def build(folder):
    binary = Path(folder) / 'gaps'
    subprocess.run([os.environ.get('CXX', 'c++'), '-O3', '-std=c++17',
                    str(HERE / 'gaps.cpp'), '-o', str(binary)], check=True)
    return binary


def prepare(existing, extra):
    old = [point(p) for p in existing]
    new = [point(p) for p in extra]
    data = io.StringIO()
    print(len(old), len(new), file=data)
    for a in new:
        print(*(distance(a, b, False) for b in new), file=data)
    for i, a in enumerate(old):
        removed = distance(old[i - 1], a, True) if i else 0
        print(removed, *(distance(a, b, False) for b in new), file=data)
    return old, new, data.getvalue()


def run(binary, existing, extra):
    n, k = len(existing), len(extra)
    old, new, data = prepare(existing, extra)
    out = subprocess.run([binary], input=data, text=True, stdout=subprocess.PIPE, check=True)
    header, *moves = out.stdout.splitlines()
    first, second, retained = header.split()
    gaps = {}
    for line in moves:
        gap, j = map(int, line.split())
        if not 0 <= gap <= n:
            raise ValueError('invalid gap')
        gaps.setdefault(gap, []).append(j)
    return finish(old, new, gaps, int(first), None if second == 'none' else int(second), int(retained))


def finish(old, new, gaps, first, second, retained):
    n, k = len(old), len(new)
    if sorted(j for block in gaps.values() for j in block) != list(range(k)):
        raise ValueError('invalid insertion order')
    path = []
    lower = upper = 0
    for i in range(n + 1):
        if i in gaps:
            block = gaps[i]
            nodes = [new[j] for j in block]
            if i:
                nodes.insert(0, old[i - 1])
            if i < n:
                nodes.append(old[i])
            for a, b in zip(nodes, nodes[1:]):
                lower += distance(a, b, False)
                upper += distance(a, b, True)
            if 0 < i < n:
                lower -= distance(old[i - 1], old[i], True)
                upper -= distance(old[i - 1], old[i], False)
            path.extend(n + j for j in block)
        if i < n:
            path.append(i)
    if lower != first or upper < max(0, lower):
        raise ArithmeticError('inconsistent insertion bounds')
    return dict(path=path, lower_added_km=audit.km(max(0, lower)), upper_added_km=audit.km(upper),
                second_lower_added_km=None if second is None else audit.km(max(0, second)),
                unique_optimum_certified=second is None or second > upper,
                retained_gaps=retained, used_gaps=len(gaps))


def solve(existing, extra):
    """Return old indices and n+j for new stops. Kilometres are decimal strings."""
    if len(extra) > 12:
        from .sparse import solve_sparse
        return solve_sparse(existing, extra)
    if not extra:
        for pair in existing:
            point(pair)
        return dict(path=list(range(len(existing))), lower_added_km=audit.km(0),
                    upper_added_km=audit.km(0), second_lower_added_km=None,
                    unique_optimum_certified=True, retained_gaps=0, used_gaps=0)
    with tempfile.TemporaryDirectory() as folder:
        return run(build(folder), existing, extra)
