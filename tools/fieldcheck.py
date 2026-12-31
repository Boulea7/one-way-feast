"""Join the next review to the published register and solver/followup output.

Run with --write after solving, or --check (the default) for a read-only replay.
The solver independently verifies the actual lower-bound certificates. Here we
bind the summary to the ordered IDs, coordinates, route bytes and geometry audit.
"""
import argparse
from collections import Counter
from decimal import Decimal
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from solver.revised_path.audit import normalized
from tools.editions import BASE, BRANDS, summarize
from tools.export_trips import COLUMNS as ROUTE_FIELDS
from tools.export_trips import PRECISION, itinerary, revised_bounds
from tools.extra import deliver
from tools.revised_points import EXTRA, REMOVE, evidence, read
from tools.revised_summary import (COLUMNS, REV, audit_limits, changes_by_market,
                                   count_markets, registry)
from tools.verify import distance, expect, rows

DEST = BASE / "fieldcheck"


def revision(old, extra, drops):
    """Count a paired correction once, excluding actions inherited from older releases."""
    omitted = [p for p in drops.values() if p["action"] == "omit"]
    shifts = [distance(old[p["id"]], p) * 1000 for p in extra if p["action"] == "move"]

    def counts(field, records):
        return dict(sorted(Counter(p[field] for p in records).items()))

    return dict(actions=counts("action", extra + omitted), same_as=sum(bool(p["same_as"]) for p in omitted),
                precision=counts("precision", extra), sources=counts("source", extra),
                median_shift_m=round(statistics.median(shifts), 3) if shifts else 0,
                max_shift_m=round(max(shifts, default=0), 3))


def merge(folder, previous=REV):
    """Keep the previous edition's references. Apply paired changes by stable ID."""
    old = {}
    for p in read(previous / "stops.csv", COLUMNS):
        key = p["id"]
        expect(key and key not in old and p["brand"] in BRANDS[:2], f"Invalid previous ID {key}")
        old[key] = p
    active = old.copy()
    drops = {}
    for p in read(folder / "remove.csv", REMOVE):
        key = p["id"]
        expect(key in active, f"Unknown or repeated removal {key}")
        expect(p["action"] in ("omit", "edit", "move"), f"Invalid removal action for {key}")
        evidence(p)
        drops[key] = p
        del active[key]
    extra = list(read(folder / "extra.csv", EXTRA))
    for p in extra:
        key, brand, action = p["id"], p["brand"], p["action"]
        expect(brand in BRANDS[:2] and key not in active, f"Duplicate ID or invalid brand {key}")
        expect(re.fullmatch(rf"(?:{brand[0]}|add)-[0-9a-f]{{13}}", key), f"Invalid ID {key}")
        expect(re.fullmatch("[A-Z]{2}", p["country"]) and -90 <= float(p["lat"]) <= 90
               and -180 <= float(p["lon"]) <= 180, f"Invalid location for {key}")
        evidence(p)
        expect(p["precision"] in PRECISION and all(p[k].strip() for k in ("source", "source_id", "basis")),
               f"Incomplete evidence for {key}")
        if p["radius_m"]:
            radius = float(p["radius_m"])
            expect(math.isfinite(radius) and radius > 0, f"Invalid radius for {key}")
        if action == "add":
            expect(key not in old, f"Cannot reuse retired ID {key}")
        else:
            expect(action in ("move", "edit") and key in drops and drops[key]["action"] == action
                   and brand == old[key]["brand"], f"Unpaired correction for {key}")
            expect((normalized(p) != normalized(old[key])) == (action == "move"),
                   f"Correction disagrees with coordinates for {key}")
        point = dict(p, sources=p["source"], ref=p["source_id"])
        # The evidence file identifies the record used for the amendment.
        # A spelling fix must not turn a restaurant number into a crawler key.
        if action == "edit" and old[key]["country"] == p["country"]:
            prior = old[key]
            point["region"] = prior["region"]
            if p["source"] in prior["sources"].split("|"):
                point["ref"] = prior["ref"] or p["source_id"]
                point["sources"] = prior["sources"]
                if "inferred" in prior["flags"].split("|") and "inferred" not in p["flags"].split("|"):
                    point["flags"] += "|inferred"
        active[key] = point
    for key, p in drops.items():
        expect((key in active) == (p["action"] != "omit"), f"Unpaired removal {key}")
        peer = p["same_as"]
        if peer:
            expect(p["action"] == "omit" and peer in active and active[peer]["brand"] == old[key]["brand"],
                   f"Invalid same_as for {key}")
    return active, revision(old, extra, drops)


def route(folder, brand, active, audit):
    path = folder / f"{brand}.csv"
    order = list(read(path, ROUTE_FIELDS))
    expect(order, f"Empty {brand} route")
    bound = revised_bounds(folder, brand, order)
    stats, _ = summarize(brand, active, path, bound, None)
    for field in ("route_sha256", "first", "last", "stops"):
        expect(stats[field] == audit[field], f"Stale {brand} audit: {field}")
    # The certificate pins the total. Also check each value destined for stops.csv.
    sites = set()
    last = None
    total = 0.
    for i, r in enumerate(order, 1):
        p = active[r["id"]]
        point = normalized(p)
        if point in sites:
            expect(last and normalized(last) == point, f"Repeated site in {brand} at {i}")
        sites.add(point)
        leg = distance(last, p) if last else 0.
        total += leg
        expect(r["seq"] == str(i) and abs(float(r["leg_km"]) - leg) < 1e-6
               and abs(float(r["total_km"]) - total) < 1e-5, f"Invalid {brand} leg {i}")
        last = p
    expect(len(sites) == audit["sites"] == stats["stops"] - stats["co_located"],
           f"Invalid site count for {brand}")
    shape = audit["geometry"]
    expect(all(shape[k] == v for k, v in stats["geometry"].items())
           and shape["nonzero_legs"] == len(sites) - 1
           and not any(shape[k] for k in ("crossing_pairs", "overlap_pairs", "pass_through_sites")),
           f"Invalid geometry for {brand}")
    expect(Decimal(audit["route_interval_km"][1]) == Decimal(bound["route_ceiling_km"]),
           f"Different audit and certificate length for {brand}")
    stats.update(sites=len(sites), geometry=shape)
    return stats, order


def market_deltas(active, baseline=BASE):
    """The web atlas adds these deltas to film counts, not to the prior revision."""
    film = [{"brand": r["brand"], "country": r["country"]} for r in rows(baseline / "stores.csv")]
    markets = {(r["brand"], r["country"]): int(r["snapshot"]) for r in rows(baseline / "markets.csv")}
    result = {}
    for b in BRANDS[:2]:
        counts = count_markets(active.values(), b)
        result[b] = changes_by_market(film, active.values(), b)
        # KFC in Andorra and Norway is missing from the comparison.
        # Preserve a null company count and separate the later map additions.
        for k, n in counts.items():
            if (b, k) not in markets:
                expect(b == "kfc" and k in {"AD", "NO"} and result[b].get(k) == n,
                       f"Unmatched market for {b} {k}")
        for (brand, country), before in markets.items():
            if b == brand:
                expect(counts[country] == before + result[b].get(country, 0),
                       f"Market accounting for {b} {country}")
    delta = Counter(p["country"] for p in active.values())
    delta.subtract(p["country"] for p in film)
    result["both"] = {k: v for k, v in sorted(delta.items()) if v}
    return result


def build(folder=DEST, write=False, previous=REV):
    expect(folder.resolve() != previous.resolve(), "Use a different folder from the previous edition")
    active, revision = merge(folder, previous)
    saving = audit_limits(json.loads((folder / "bounds.json").read_bytes()))
    audits = [json.loads(line) for line in (folder / "audit.jsonl").read_text().splitlines()]
    expect([list(a) for a in audits] == [[b] for b in BRANDS], "Audit brand order")
    deltas = market_deltas(active, BASE)
    stats, orders = {}, {}
    for b, report in zip(BRANDS, audits):
        stats[b], orders[b] = route(folder, b, active, report[b])
        stats[b]["additional_points"] = deltas[b]
    separate = stats["kfc"]["distance_km"] + stats["mcd"]["distance_km"]
    saved = separate - stats["both"]["distance_km"]
    summary = dict(routes=stats, optimal_saving_pct=saving, saving_km=round(saved, 6),
                   saving_pct=round(saved * 100 / separate, 6), revision=revision)
    report = (json.dumps(summary, indent=2, allow_nan=False) + "\n").encode()
    deliver(folder / "stops.csv", itinerary(registry(active, orders), COLUMNS), write)
    deliver(folder / "summary.json", report, write)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEST)
    parser.add_argument("--previous", type=Path, default=REV)
    task = parser.add_mutually_exclusive_group()
    task.add_argument("--write", action="store_true")
    task.add_argument("--check", action="store_true", help="Compare both products byte-for-byte (default)")
    args = parser.parse_args()
    result = build(args.folder, args.write, args.previous)
    for key, r in result["routes"].items():
        print(f"{key}: {r['stops']:,} IDs, {r['sites']:,} sites, {r['distance_km']:,.3f} km, "
              f"gap at most {r['gap_ceiling_pct']:.2f}%")
    print(f"Saving {result['saving_km']:,.3f} km ({result['saving_pct']:.2f}%)")
