"""Join the reviewed registry to the three proved upper bounds. Do not solve routes."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.editions import BASE, BRANDS, digest, summarize
from tools.export_trips import additions, itinerary, record_additions, revised_bounds, revised_stores
from tools.extra import deliver
from tools.resolve import market_for
from tools.verify import distance, expect, rows

COLUMNS = ("id brand country region city address name lat lon single_seq both_seq "
           "single_leg_km both_leg_km single_total_km both_total_km "
           "sources ref flags precision radius_m action url second_url basis").split()
REV = BASE / "revised"


def population(folder):
    base = list(rows(BASE / "stores.csv"))
    older = [*base, *additions(BASE), *record_additions(BASE)]
    archive = {r["id"]: r for r in older}
    expect(len(archive) == len(older), "Duplicate historical ID")
    current, retired = revised_stores(folder, archive)
    return base, current, archive, retired


def changes(folder, archive, current):
    changeset = list(rows(folder / "extra.csv"))
    removed = [r for r in rows(folder / "remove.csv") if r["action"] == "omit"]
    count = Counter(p["action"] for p in changeset + removed)
    expect(len(current) == len(archive) + count["add"] - count["omit"], "Unpaired corrections")
    moved = {p["id"]: distance(archive[p["id"]], p) * 1000
             for p in changeset if p["action"] == "move"}
    return dict(actions=dict(sorted(count.items())), same_as=sum(bool(p["same_as"]) for p in removed),
                precision=dict(sorted(Counter(p["precision"] for p in changeset).items())),
                sources=dict(sorted(Counter(p["source"] for p in changeset).items())),
                median_shift_m=round(statistics.median(moved.values()), 3) if moved else 0,
                max_shift_m=round(max(moved.values(), default=0), 3))


def count_markets(points, brand):
    return Counter(market_for(brand, p["country"]) for p in points if p["brand"] == brand)


def changes_by_market(base, current, brand):
    """Counts relative to the film. Retain negative differences, including new market groupings."""
    delta = count_markets(current, brand)
    delta.subtract(count_markets(base, brand))
    return {k: n for k, n in sorted(delta.items()) if n}


def percent(x, y, upward):
    return str((100 * x / y).quantize(Decimal(".01"), rounding=ROUND_CEILING if upward else ROUND_FLOOR))


def audit_limits(proof):
    lo, hi = ({b: Decimal(proof[b][k]) for b in BRANDS} for k in ("lower_km", "route_ceiling_km"))
    lower_sum, upper_sum = lo["mcd"] + lo["kfc"], hi["mcd"] + hi["kfc"]
    saving = [percent(lower_sum - hi["both"], lower_sum, False),
              percent(upper_sum - lo["both"], upper_sum, True)]
    expect(proof["optimal_saving_pct"] == saving, "Bad bounds on savings")
    return saving


def registry(master, orders):
    """One human-readable row per ID with the relevant single-brand and combined ranks."""
    lookup = {b: {r["id"]: r for r in orders[b]} for b in BRANDS}
    for leg in orders["both"]:
        key = leg["id"]
        site = master[key]
        record = {k: site.get(k, "") for k in COLUMNS}
        record["precision"] = site.get("precision", "reference")
        record["action"] = site.get("action", "carry")
        for prefix, route in (("single", site["brand"]), ("both", "both")):
            for k in ("seq", "leg_km", "total_km"):
                record[prefix + "_" + k] = lookup[route][key][k]
        yield record

def build(folder, write):
    proof = json.loads((folder / "bounds.json").read_bytes())
    lower, upper = audit_limits(proof)
    checked = [json.loads(line) for line in (folder / "audit.jsonl").read_text().splitlines()]
    expect([list(part) for part in checked] == [[k] for k in BRANDS], "Audit brand order")
    base, current, archive, _ = population(folder)
    stats, orders = {}, {}
    for brand, part in zip(BRANDS, checked):
        audit = part[brand]
        csv = folder / (brand + ".csv")
        order = list(rows(csv))
        bound = revised_bounds(folder, brand, order)
        expect(audit["route_sha256"] == digest(csv), "Stale geometry audit")
        row, _ = summarize(brand, current, csv, bound, None)
        expect(audit["stops"] == row["stops"] == bound["n"], "Point totals")
        expect(not audit["geometry"]["pass_through_sites"], "Pass-through")
        expect(row["stops"] - row["co_located"] == audit["sites"], "Duplicate positions")
        expect(all(audit["geometry"][key] == val for key, val in row["geometry"].items()), "Geometry")
        expect(row["first"] == audit["first"] and row["last"] == audit["last"], "Wrong endpoints")
        expect(not row["geometry"]["crossing_pairs"] and not row["geometry"]["overlap_pairs"],
               "Invalidated geometry")
        row["sites"] = audit["sites"]
        row["geometry"] = audit["geometry"]
        if brand != "both":
            row["additional_points"] = changes_by_market(base, current.values(), brand)
        else:
            old = Counter(p["country"] for p in base)
            delta = Counter(p["country"] for p in current.values())
            delta.subtract(old)
            row["additional_points"] = {k: v for k, v in sorted(delta.items()) if v}
        expect(sum(row["additional_points"].values()) ==
               row["stops"] - sum(brand in ("both", p["brand"]) for p in base), "Market delta")
        stats[brand] = row
        orders[brand] = order
    single = sum(stats[k]["distance_km"] for k in ("kfc", "mcd"))
    saved = single - stats["both"]["distance_km"]
    csv_bytes = itinerary(registry(current, orders), COLUMNS)
    expect(len(csv_bytes) > 1000, "Registry is empty")
    markets = {(p["brand"], p["country"]): int(p["snapshot"]) for p in rows(BASE / "markets.csv")}
    for b in ("kfc", "mcd"):
        counts = count_markets(current.values(), b)
        expect(all((b, k) in markets for k in counts), f"Unmatched market for {b}")
        for (brand, country), before in markets.items():
            if b == brand:
                expect(counts[country] == before + stats[b]["additional_points"].get(country, 0),
                       f"Check market accounting for {b} {country}")
    summary = dict(routes=stats, optimal_saving_pct=[lower, upper], saving_km=round(saved, 6),
                   saving_pct=round(saved * 100 / single, 6), revision=changes(folder, archive, current))
    deliver(folder / "stops.csv", csv_bytes, write)
    deliver(folder / "summary.json", (json.dumps(summary, indent=2, allow_nan=False) + "\n").encode(), write)
    for b, r in stats.items():
        print(f"{b}: {r['stops']:,} IDs, {r['sites']:,} unique positions, "
              f"{r['distance_km']:,.3f} km, at most {r['gap_ceiling_pct']:.2f}% above optimal")
    print(f"Compared with the two separate trips, save {saved:,.3f} km. "
          f"If optimised, {lower}–{upper}%.")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--folder", type=Path, default=REV)
    opt = parser.parse_args()
    build(opt.folder, opt.write)
