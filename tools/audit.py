"""Audit free-end spherical paths with Python 3.10+ standard-library arithmetic.

Run from the repository root with python3 -B tools/audit.py [--brand mcd|kfc|both].
The default checks all three routes. Output is one JSON object per route, with
length intervals in kilometres and counts of prefix, suffix and interior moves.
CSV leg and cumulative values allow 1e-9 and 1e-7 km of printing and summation
error. No tolerance is used to exclude an improvement by a single reversal.
With --savings, append an interval for the saving even if all three routes
were replaced by their respective unknown global optima.

The interval encloses the length of this order on the specified sphere. The
global lower bound is read from the matching certificate. Run tools/verify.py
separately to replay its witness. One reversal cannot establish global optimality,
store coverage outside this snapshot, or feasibility on a physical road network.

Requires at least three stops, a positive certificate and original legs strictly
below 90 degrees with enough margin for outward rounding. New links can be longer.
The grid has no neighbour cap. A dense set of long legs can cost quadratic time.
An inconclusive interval or inconsistent input stops the audit with an error.
"""

import argparse
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from itertools import product
from pathlib import Path


UNIT = 10**14  # integer distance units per kilometre
RADIUS = 63_710_088 * (UNIT // 10_000)
DIAMETER = 2 * RADIUS
SCALE = 10**26
TERMS = [((n - 1) ** 2, DIAMETER**2 * n * (n + 1)) for n in range(2, 257, 2)]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def scaled_pi():
    """Bracket Machin's formula with alternating sums for atan(1/q)."""

    def partial(q, count):
        return sum(Fraction((-1)**k, (2 * k + 1) * q**(2 * k + 1)) for k in range(count))

    lo = 16 * partial(5, 24) - 4 * partial(239, 25)
    hi = 16 * partial(5, 25) - 4 * partial(239, 24)
    value = math.floor(lo * SCALE)
    require(value == math.floor(hi * SCALE), "Insufficient precision for pi")
    return value


PI = scaled_pi()


def sincos(angle, limit):
    """Evaluate cos(x) and sin(x)/x backwards by Horner's rule on [-pi, pi]."""
    require(angle.is_finite() and angle.copy_abs() <= limit, "Invalid coordinate")
    a, b = angle.as_integer_ratio()
    x = a * PI // (180 * b)
    # Angle error < 2/SCALE. Each rounding contributes < 1/SCALE, amplified
    # in aggregate by at most exp(pi) before the final multiplication by x.
    # The Taylor remainders are below pi**52/52!, so each error is < 1e-22.
    sine = cosine = SCALE
    square = x * x
    for n in range(50, 0, -2):
        cosine = SCALE - cosine * square // (SCALE**2 * n * (n - 1))
        sine = SCALE - sine * square // (SCALE**2 * n * (n + 1))
    return sine * x // SCALE, cosine


def project(coords):
    sy, cy = sincos(coords[0], 90)
    sx, cx = sincos(coords[1], 180)
    # Each axis has error < 1 unit after multiplying by RADIUS and rounding.
    return tuple((u * RADIUS + SCALE**2 // 2) // SCALE**2 for u in (cy * cx, cy * sx, sy * SCALE))


def squared(a, b):
    x, y, z = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return x * x + y * y + z * z


def arc(chord, upper=False):
    """Bound D*asin(true_chord/D) using positive series terms rounded outwards."""
    # Projected chord error < 2*sqrt(3). Allow another unit for integer sqrt.
    x = chord + 5 if upper else max(0, chord - 4)
    square = x * x
    if upper:
        require(2 * square < DIAMETER**2, "Original arc too long for the upper tail bound")
    total = term = x
    for factor, denominator in TERMS:
        numerator = term * square * factor
        term = (numerator + denominator - 1 if upper else numerator) // denominator
        total += term
        if term == 0 or (upper and term == 1):
            break
    # For the upper bound each ratio is < 1/2, so the entire remaining
    # tail is smaller than the last term. Any finite lower sum is safe.
    return total + term if upper else total


def candidates(points, chords):
    """Yield each possibly profitable pair of non-adjacent cuts once."""
    # A gain requires at least one new arc shorter than the longer old arc.
    # Choose i with the larger projected floor chord c. Both true old chords
    # are <= c+5, so the projected length of that new link must be < c+9.
    # With cell width >= c+9 the 27 neighbouring cells include its endpoint.
    groups = defaultdict(list)
    for i, c in enumerate(chords):
        groups[(c + 8).bit_length()].append(i)
    for shift, queries in groups.items():
        cells = defaultdict(list)
        for k, (x, y, z) in enumerate(points):
            cells[x >> shift, y >> shift, z >> shift].append(k)
        for i in queries:
            found = set()
            radius2 = (chords[i] + 9)**2
            for offset in (0, 1):
                p = points[i + offset]
                x, y, z = (v >> shift for v in p)
                for cell in product(range(x - 1, x + 2), range(y - 1, y + 2), range(z - 1, z + 2)):
                    for k in cells.get(cell, ()):
                        j = k - offset
                        if not 0 <= j < len(chords) or abs(i - j) < 2:
                            continue
                        if chords[j] > chords[i] or (chords[j] == chords[i] and j > i):
                            continue
                        if squared(p, points[k]) < radius2:
                            found.add(j)
            for j in found:
                yield i, j


def reversals(coords, points, chords, upper):
    """Reject any interval reversal that cannot be certified non-improving."""
    m = len(chords)
    # A reversal touching exactly one end changes only one link. Reversing
    # the whole order preserves every length. A one-stop reversal is trivial.
    for i in range(1, m):
        if coords[0] != coords[i]:
            new = math.isqrt(squared(points[0], points[i + 1]))
            require(arc(new) >= upper[i], f"Cannot exclude a gain reversing stops 1..{i + 1}")
    for i in range(m - 1):
        if coords[-1] != coords[i + 1]:
            new = math.isqrt(squared(points[i], points[-1]))
            require(arc(new) >= upper[i], f"Cannot exclude a gain reversing stops {i + 2}..{m + 1}")

    examined = 0
    for i, j in candidates(points, chords):
        examined += 1
        # Distinct IDs can be co-located. Here the new links then have
        # exactly the old lengths, even when finite intervals overlap.
        if coords[i + 1] == coords[j] or coords[i] == coords[j + 1]:
            continue
        x = math.isqrt(squared(points[i], points[j]))
        y = math.isqrt(squared(points[i + 1], points[j + 1]))
        old = upper[i] + upper[j]
        # The sum of the two chord lower bounds can settle the comparison.
        if x + y - 8 < old and arc(x) + arc(y) < old:
            raise ValueError(f"Cannot exclude a gain reversing stops {min(i, j) + 2}..{max(i, j) + 1}")
    return {
        "prefixes": m - 1,
        "suffixes": m - 1,
        "interior_pairs": (m - 1) * (m - 2) // 2,
        "interior_candidates": examined,
        "max_single_reversal_saving_km": 0,
    }


def rows(blob):
    return csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline=""))


def km(units):
    return f"{units // UNIT}.{units % UNIT:014d}"


def within(value, lo, hi, tolerance):
    """The entire interval must lie within tolerance of the CSV value."""
    a, b = Decimal(value).as_integer_ratio()
    return (hi - tolerance) * b <= a * UNIT <= (lo + tolerance) * b


def audit(folder, brand, stores, summary):
    data = (folder / "routes" / f"{brand}.csv").read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    route = list(rows(data))
    ids = [r["id"] for r in route]
    n = len(ids)
    expected = {k for k, (b, _, _) in stores.items() if brand == "both" or b == brand}
    require(n >= 3 and n == len(expected) and set(ids) == expected, "Store selection mismatch")
    info = summary["routes"][brand]
    require(info["route_sha256"] == digest and info["stops"] == n, "Stale route summary")
    require((info["first"], info["last"]) == (ids[0], ids[-1]), "Incorrect endpoints")
    coords = [stores[k][1] for k in ids]
    points = [stores[k][2] for k in ids]
    chords = [math.isqrt(squared(a, b)) for a, b in zip(points, points[1:])]
    upper = [arc(c, upper=True) for c in chords]
    lo = hi = 0
    for i, row in enumerate(route):
        require(int(row["seq"]) == i + 1, "Invalid sequence")
        low = arc(chords[i - 1]) if i else 0
        high = upper[i - 1] if i else 0
        lo += low
        hi += high
        # CSV values are printed to nine decimals after floating-point summation.
        require(within(row["leg_km"], low, high, 10**5), f"Leg mismatch at stop {i + 1}")
        require(within(row["total_km"], lo, hi, 10**7), f"Total mismatch at stop {i + 1}")
    require(lo <= Fraction(info["distance_km"]) * UNIT <= hi, "Summary outside length interval")

    cert = json.loads((folder / "bounds" / f"{brand}.json").read_bytes(), parse_float=Decimal)
    require(cert["input_sha256"] == summary["stores_sha256"] and cert["brand"] == brand
            and cert["n"] == n and cert["radius_km"] == summary["radius_km"], "Stale certificate")
    require(type(cert["lower_cm"]) is int, "Certificate must report integer centimetres")
    lower = cert["lower_cm"] * (UNIT // 100_000)
    require(0 < lower <= hi and Fraction(lower, UNIT) == cert["lower_km"] == info["lower_km"],
            "Invalid lower bound")
    gap = ((hi - lower) * 10_000 + lower - 1) // lower
    saving = ((hi - lower) * 100 + UNIT - 1) // UNIT
    require(info["gap_ceiling_pct"] == Fraction(gap, 100), "Incorrect gap ceiling")
    require(info["max_saving_km"] == Fraction(saving, 100), "Incorrect savings ceiling")
    return {
        "brand": brand, "stops": n, "first": ids[0], "last": ids[-1],
        "stores_sha256": summary["stores_sha256"], "route_sha256": digest,
        "route_interval_km": [km(lo), km(hi)], "certificate_lower_km": km(lower),
        "gap_ceiling_pct": f"{gap // 100}.{gap % 100:02d}",
        "max_saving_km": f"{saving // 100}.{saving % 100:02d}",
        **reversals(coords, points, chords, upper),
    }


def savings(results):
    """Independent free-end trips need no repositioning between the two brands."""
    by_brand = {r["brand"]: r for r in results}
    require(len(results) == 3 and by_brand.keys() == {"mcd", "kfc", "both"}, "Need all three routes")
    require(len({r["stores_sha256"] for r in results}) == 1, "Different inputs")
    lower, upper = {}, {}
    for k, r in by_brand.items():
        lower[k] = Fraction(r["certificate_lower_km"])
        upper[k] = Fraction(r["route_interval_km"][1])
        require(0 < lower[k] <= upper[k], "Inconsistent length interval")
    # For positive lengths, both S - U and 1 - U / S increase with S
    # (separate optima added together) and decrease with U (joint optimum).
    s0 = lower["mcd"] + lower["kfc"]
    s1 = upper["mcd"] + upper["kfc"]
    lo, hi = s0 - upper["both"], s1 - lower["both"]

    def bracket(a, b):
        return [format(Decimal(math.floor(a * 100)).scaleb(-2), "f"),
                format(Decimal(math.ceil(b * 100)).scaleb(-2), "f")]

    return {"optimal_saving_km": bracket(lo, hi),
            "optimal_saving_pct": bracket(100 * lo / s0, 100 * hi / s1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--brand", choices=("mcd", "kfc", "both"))
    mode.add_argument("--savings", action="store_true", help="Also bracket optimal joint savings")
    args = parser.parse_args()
    summary = json.loads((args.folder / "summary.json").read_bytes(), parse_float=Decimal)
    data = (args.folder / "stores.csv").read_bytes()
    require(summary["radius_km"] == Fraction(RADIUS, UNIT), "Wrong sphere radius")
    require(summary["stores_sha256"] == hashlib.sha256(data).hexdigest(), "Stale store summary")
    stores = {}
    for row in rows(data):
        k, b = row["id"], row["brand"]
        require(k and k not in stores and b in ("mcd", "kfc"), "Invalid store table")
        coords = Decimal(row["lat"]), Decimal(row["lon"])
        stores[k] = (b, coords, project(coords))
    results = []
    for brand in ([args.brand] if args.brand else ("mcd", "kfc", "both")):
        result = audit(args.folder, brand, stores, summary)
        results.append(result)
        print(json.dumps(result), flush=True)
    if args.savings:
        print(json.dumps(savings(results)))


if __name__ == "__main__":
    main()
