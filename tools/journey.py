"""Recompute the comparisons in report/journey.md using only four CSV files."""
import argparse
import csv
import math
from itertools import accumulate, pairwise
from pathlib import Path
from statistics import median


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def xyz(store):
    lat, lon = (math.radians(float(store[key])) for key in ("lat", "lon"))
    return math.cos(lat)*math.cos(lon), math.cos(lat)*math.sin(lon), math.sin(lat)


def distance(a, b):
    # On a unit sphere the chord and the chord to the antipode are
    # 2 sin(angle / 2) and 2 cos(angle / 2), including at the date line.
    return 2 * 6371.0088 * math.atan2(math.dist(a, b), math.hypot(*(u+v for u, v in zip(a, b))))


def load_route(folder, stores, points, brand):
    route = list(rows(folder / "routes" / (brand + ".csv")))
    ids = [r["id"] for r in route]
    expected = {k for k, s in stores.items() if brand == "both" or s["brand"] == brand}
    if len(ids) != len(expected) or set(ids) != expected or len(ids) < 2:
        raise ValueError(f"{brand} selection mismatch or no legs")
    legs = [distance(points[a], points[b]) for a, b in pairwise(ids)]
    total = 0
    for seq, (r, leg) in enumerate(zip(route, [0., *legs]), 1):
        total += leg
        if not (int(r["seq"]) == seq and abs(float(r["leg_km"]) - leg) < 1e-6
                and abs(float(r["total_km"]) - total) < 1e-5):
            raise ValueError(f"{brand} distance or sequence mismatch at {seq}")
    return ids, legs


def describe(brand, ids, legs):
    total = math.fsum(legs)
    print(f"{brand} | {len(ids):,} stops | {len(legs):,} legs | {total:,.6f} km")
    print(f"  median {median(legs):,.6f} | mean {total/len(legs):,.6f} km")
    for label, value in [("min", min(legs)), ("max", max(legs))]:
        i = legs.index(value)
        print(f"  {label} {value:,.9f} km | {i+1:,} {ids[i]} -> {i+2:,} {ids[i+1]}")
    return total


def details(stores, ids, legs):
    total = math.fsum(legs)
    ordered = sorted(legs)
    n = len(legs)
    # Check both sides of each threshold with compensated sums.
    k = next(i for i, s in enumerate(accumulate(ordered)) if s >= ordered[-1])
    half = next(i for i, s in enumerate(accumulate(reversed(ordered)), 1) if s >= total/2)
    if not (math.fsum(ordered[:k]) < ordered[-1] <= math.fsum(ordered[:k+1])
            and math.fsum(ordered[n-half+1:]) < total/2 <= math.fsum(ordered[n-half:])):
        raise ArithmeticError("Recheck threshold rounding")
    for j in (k, k+1):
        print(f"  shortest {j:,} = {math.fsum(ordered[:j]):,.6f} km")
    for j in (half-1, half):
        print(f"  longest {j:,} ({j/n:.4%}) = {math.fsum(ordered[n-j:]):,.6f} km")
    print(f"  half = {total/2:,.6f} km | shortest of top {half:,} = {ordered[n-half]:,.6f} km")
    short = [x for x in legs if x < 1]
    switches = [d for (i, j), d in zip(pairwise(ids), legs) if stores[i]["brand"] != stores[j]["brand"]]
    print(f"  <1 km | {len(short):,} ({len(short)/n:.4%}) | {math.fsum(short):,.6f} km "
          f"({math.fsum(short)/total:.4%} of distance)")
    print(f"  brand changes | {len(switches):,} ({len(switches)/n:.4%}) | "
          f"{sum(x<1 for x in switches):,} under 1 km")
    print(f"  zero legs | {legs.count(0)}")
    for (i, j), d in zip(pairwise(ids), legs):
        if d == 0:
            for key in (i, j):
                s = stores[key]
                print("   ", key, s["brand"], s["city"], s["name"], s["lat"], s["lon"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    folder = cli.parse_args().data
    stores = {}
    for r in rows(folder / "stores.csv"):
        if r["id"] in stores:
            raise ValueError("Duplicate store ID")
        stores[r["id"]] = r
    points = {key: xyz(s) for key, s in stores.items()}
    lengths, edges = {}, {}
    for brand in ("kfc", "mcd", "both"):
        ids, legs = load_route(folder, stores, points, brand)
        lengths[brand] = describe(brand, ids, legs)
        edges[brand] = {tuple(sorted(pair)): d for pair, d in zip(pairwise(ids), legs)}
        if brand == "both":
            details(stores, ids, legs)
    apart = edges["kfc"] | edges["mcd"]
    merged = edges["both"]
    for label, group in [("retained", apart.keys() & merged.keys()),
                         ("removed", apart.keys() - merged.keys()),
                         ("added", merged.keys() - apart.keys())]:
        source = apart if label == "removed" else merged
        print(f"{label} {len(group):,} legs = {math.fsum(source[key] for key in group):,.6f} km")
    separate = lengths["kfc"] + lengths["mcd"]
    delta = separate - lengths["both"]
    print(f"Two independent paths | {separate:,.6f} km | difference {delta:,.6f} km ({delta/separate:.4%})")


if __name__ == "__main__":
    main()
