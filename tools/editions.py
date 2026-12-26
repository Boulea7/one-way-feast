"""Build a common comparison from raw coordinates, station orders and checked certificates."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from solver.bound.audit_local import audit
from tools.extra import deliver
from tools.verify import distance, expect, geometry, rows

BASE = ROOT / "data"
VERSIONS = {"film": "routes", "plus": "updates", "control": "records/control", "record": "records"}
BRANDS = ("kfc", "mcd", "both")


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def summarize(brand, master, file, witness, seed):
    route = list(rows(file))
    ids = [r["id"] for r in route]
    n = len(ids)
    selected = {k for k, v in master.items() if brand == "both" or v["brand"] == brand}
    expect(n == len(selected) == witness["n"] and set(ids) == selected, str(file))
    points = [master[k] for k in ids]
    pairs = {tuple(sorted(pair)) for pair in zip(ids, ids[1:])}
    expect(len(pairs) == n - 1, str(file))
    # Never use rounded leg values for totals, maxima or saving estimates.
    legs = [0.] + [distance(a, b) for a, b in zip(points, points[1:])]
    total = math.fsum(legs)
    expect(abs(float(witness["route_ceiling_km"]) - total) < 1e-6, str(file))
    far = sorted(range(1, n), key=lambda i: -legs[i])[:4]
    shape = geometry(points)
    supplement = Counter(p["country"] for p in points if p["id"].startswith("add-"))
    return dict(
        stops=n, areas=len({p["country"] for p in points}), first=ids[0], last=ids[-1],
        distance_km=round(total, 8), lower_km=float(witness["lower_km"]),
        route_ceiling_km=witness["route_ceiling_km"], gap_ceiling_pct=float(witness["gap_ceiling_pct"]),
        co_located=legs.count(0.) - 1, median_km=round(statistics.median(legs[1:]), 8),
        over_1000_km=sum(km > 1000 for km in legs),
        top_legs=[dict(seq=i + 1, origin=ids[i-1], destination=ids[i], km=round(legs[i], 8))
                  for i in far], geometry=shape, route_sha256=digest(file),
        additional_points=dict(sorted(supplement.items())),
        brand_changes=sum(a["brand"] != b["brand"] for a, b in zip(points, points[1:])),
        **(dict(changed_links=len(pairs-seed), removed_links=len(seed-pairs)) if seed else {}),
    ), pairs


def compare(witnesses):
    docs = {}
    master, original = {}, {}
    for edition, folder in VERSIONS.items():
        proof = witnesses[{"plus": "updates", "record": "records"}.get(edition, edition)]
        if edition != "control":
            source = BASE / ("stores.csv" if edition == "film" else folder + "/extra.csv")
            for item in rows(source):
                expect(item["id"] not in master, "Duplicate point ID")
                master[item["id"]] = item
        stats = {}
        for b in BRANDS:
            row, pairs = summarize(b, master, BASE/folder/(b+".csv"), proof[b], original.get(b))
            if edition == "plus":
                original[b] = pairs
            stats[b] = row
        separate = sum(stats[k]["distance_km"] for k in ("kfc", "mcd"))
        saved = separate - stats["both"]["distance_km"]
        docs[edition] = dict(
            routes=stats, optimal_saving_pct=proof["optimal_saving_pct"],
            saving_km=round(saved, 6), saving_pct=round(saved*100/separate, 6),
        )
    for b in BRANDS:
        left = docs["plus"]["routes"][b]
        right = docs["control"]["routes"][b]
        expect(left["stops"] == right["stops"] and left["lower_km"] == right["lower_km"], b)
        right["saved_km"] = round(left["distance_km"] - right["distance_km"], 6)
    return docs


def build(write=False):
    proof = audit(BASE, BASE/"records", BASE/"records/control", "regions")
    result = compare(proof)
    deliver(BASE/"records/summary.json",
            (json.dumps(result, indent=2, allow_nan=False)+"\n").encode(), write)
    for edition, stats in result.items():
        print(edition, *(f"{b} {r['stops']:,} / {r['distance_km']:,.2f} km / {r['gap_ceiling_pct']:.2f}%"
                         for b, r in stats["routes"].items()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    build(cli.parse_args().write)
