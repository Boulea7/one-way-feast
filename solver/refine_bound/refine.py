"""Verify full local-path certificates or search again on a revised point set."""

import argparse
import csv
import io
import json
import math
import sys
import tempfile
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from solver.bound import audit_local, bound, local
from solver.revised_dual import revise
from tools import audit as geo


def edition(tables, brand):
    """Keep the slots of same-ID replacements. Return original and surviving indices."""
    original, drop, additions = tables
    rows = [r for r in original if brand == "both" or r["brand"] == brand]
    new = {r["id"]: r for r in additions if brand == "both" or r["brand"] == brand}
    gone = set()
    kept = []
    for i, r in enumerate(rows):
        key = r["id"]
        if key not in drop:
            kept.append(r)
        elif key in new:
            kept.append(new.pop(key))
        else:
            gone.add(i)
    return kept + list(new.values()), len(rows), gone


def arc_ceiling(a, b):
    """Upper bound on a minor arc, including antipodal or coincident points."""
    chord = math.isqrt(geo.squared(a, b))
    if 2 * (chord + 5) ** 2 < geo.DIAMETER**2:
        return geo.arc(chord, upper=True)
    # Near the antipode use a lower bound on the complementary arc. PI is
    # rounded down and each component of -b has the same error bound as b.
    opposite = tuple(-x for x in b)
    other = math.isqrt(geo.squared(a, opposite))
    half = ((geo.PI + 1) * geo.RADIUS + geo.SCALE - 1) // geo.SCALE
    return half - geo.arc(other)


def route_ceiling(rows, raw):
    """Read the sequence once from exactly the bytes hashed for the report."""
    points = {r["id"]: geo.project((Decimal(r["lat"]), Decimal(r["lon"]))) for r in rows}
    route = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    header = route.fieldnames or []
    if len(points) != len(rows) or not {"seq", "id"} <= set(header) or len(set(header)) != len(header):
        raise ValueError("Invalid points or route header")
    total, previous = 0, None
    for seq, row in enumerate(route, 1):
        if None in row or row["id"] not in points or int(row["seq"]) != seq:
            raise ValueError(f"Unexpected route row {seq}")
        p = points.pop(row["id"])
        if previous is not None:
            total += arc_ceiling(previous, p)
        previous = p
    if points:
        raise ValueError("Missing route IDs")
    return total


def report(rows, low_cm, route):
    low = low_cm * (geo.UNIT // 100000)
    if low <= 0:
        raise ValueError("No positive lower bound")
    result = dict(n=len(rows), lower_km=geo.km(low))
    if route is None:
        return result, None
    raw = route.read_bytes()
    high = route_ceiling(rows, raw)
    if high < low:
        raise ValueError("Inconsistent length bounds")
    result.update(route_sha256=revise.digest(raw),
                  route_ceiling_km=geo.km(high),
                  gap_ceiling_pct=audit_local.percent(high - low, low))
    return result, (low, high)


def run(args):
    tables = revise.inputs(args.data, args.changes)
    brands = (args.brand,) if args.brand else revise.BRANDS
    result = {}
    limits = {}
    folder = args.write or args.verify
    if args.write:
        folder.mkdir(parents=True, exist_ok=True)
        if any((folder / f"{b}.json").exists() for b in brands):
            raise FileExistsError("Expected fresh output files")
        if args.rounds < 0:
            raise ValueError("Expected a nonnegative number of rounds")
    with tempfile.TemporaryDirectory() as tmp:
        checker = bound.build(tmp, "check")
        if args.write:
            from solver.refine_bound import search
            search.compile_tools(Path(tmp))
        for b in brands:
            path = folder / f"{b}.json"
            rows, old_count, gone = edition(tables, b)
            if len(rows) < 2:
                raise ValueError("Expected at least two stations per selected problem")
            blob = revise.canonical(rows)
            route = args.routes / f"{b}.csv" if args.routes else None
            if args.write:
                with redirect_stdout(sys.stderr):
                    doc = search.solve(args, b, rows, old_count, gone, Path(tmp), checker)
            else:
                doc = json.loads(path.read_bytes())
            info = local.verify(checker, blob, b, doc)
            result[b], pair = report(rows, info["lower_cm"], route)
            if pair:
                limits[b] = pair
            if args.write:
                with path.open("x", encoding="utf-8") as f:
                    json.dump(doc, f, separators=(",", ":"))
                    f.write("\n")
            print(f"{b} verified, lower bound {result[b]['lower_km']} km", file=sys.stderr)
    if len(limits) == 3:
        lo_sum, hi_sum = map(sum, zip(limits["kfc"], limits["mcd"]))
        lo, hi = limits["both"]
        result["optimal_saving_pct"] = [
            audit_local.percent(lo_sum - hi, lo_sum, upward=False),
            audit_local.percent(hi_sum - lo, hi_sum),
        ]
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=ROOT / "data")
    cli.add_argument("--changes", type=Path, required=True)
    cli.add_argument("--routes", type=Path)
    cli.add_argument("--brand", choices=revise.BRANDS)
    cli.add_argument("--rounds", type=int, default=3)
    cli.add_argument("--seed", type=Path, help="Start search at a verified full certificate")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", type=Path)
    group.add_argument("--verify", type=Path)
    args = cli.parse_args()
    if args.verify and args.seed:
        cli.error("--seed requires --write")
    print(json.dumps(run(args), indent=2))
