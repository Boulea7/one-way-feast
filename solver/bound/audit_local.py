"""Replay the bounds and compute route cost ceilings from the actual coordinates."""

import argparse
import csv
import json
import math
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

try:
    from . import bound, expanded
except ImportError:
    import bound
    import expanded

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import audit as geo


def upper(table, expected_n, points):
    # CSV lengths are for display. Use independent outward-rounded integer
    # arcs and check that each expected stop ID occurs exactly once.
    remaining = dict(points)
    if len(remaining) != expected_n:
        raise ValueError(f"Unexpected stop count in {table}")
    high, previous = 0, None
    with table.open(encoding="utf-8-sig", newline="") as fp:
        for count, row in enumerate(csv.DictReader(fp), 1):
            if int(row["seq"]) != count or row["id"] not in remaining:
                raise ValueError(f"Unexpected row or duplicate ID in {table}")
            point = remaining.pop(row["id"])
            if previous is not None:
                chord = math.isqrt(geo.squared(previous, point))
                high += geo.arc(chord, upper=True)
            previous = point
    if remaining:
        raise ValueError(f"Missing stops in {table}")
    return high


def percent(numerator, denominator, upward=True):
    units = (10000 * numerator + (denominator - 1 if upward else 0)) // denominator
    return f"{Decimal(units) / 100:.2f}"


def audit(data, records=None, control=None, model='local'):
    certs = data / 'bounds' / model
    blob = (data / "stores.csv").read_bytes()
    extra = (data / "updates/extra.csv").read_bytes()
    result = {"film": {}, "updates": {}}
    batches = {"film": blob, "updates": extra}
    if control is not None:
        result["control"] = {}
    if records is not None:
        result["records"] = {}
        batches["records"] = (data / "records/extra.csv").read_bytes()
    limits = {edition: {} for edition in result}
    stores = {}
    for edition, raw in batches.items():
        stores[edition] = {
            r["id"]: (r["brand"], geo.project((Decimal(r["lat"]), Decimal(r["lon"]))))
            for r in geo.rows(raw)
        }
    with tempfile.TemporaryDirectory() as tmp:
        binary = bound.build(tmp, "check")
        for b in ("kfc", "mcd", "both"):
            proof = json.loads((certs / f"{b}.json").read_text(encoding="utf-8"))
            add = expanded.certify(binary, blob, extra, b, proof)
            stored = json.loads((certs / f"{b}.extra.json").read_text(encoding="utf-8"))
            if add != stored:
                raise ValueError(f"{b}: expanded certificate mismatch")
            runs = [("film", data / "routes", proof), ("updates", data / "updates", add)]
            if control is not None:
                # Same point set, different order. No new batch of coordinates.
                stores["control"] = {}
                runs.append(("control", control, add))
            if records is not None:
                new = expanded.certify(binary, blob, extra, b, proof, batches["records"])
                expected = json.loads((certs / f"{b}.records.json").read_text(encoding="utf-8"))
                if new != expected:
                    raise ValueError(f"{b}: second expansion certificate mismatch")
                runs.append(("records", records, new))
            points = {}
            for edition, folder, doc in runs:
                for key, (brand, point) in stores[edition].items():
                    if b == "both" or b == brand:
                        points[key] = point
                high = upper(folder / f"{b}.csv", doc["n"], points)
                low = doc["lower_cm"] * (geo.UNIT // 100000)
                if not (0 < low <= high):
                    raise ValueError(f"{b}: inconsistent route or bound")
                limits[edition][b] = (low, high)
                result[edition][b] = {
                    "n": doc["n"],
                    "lower_km": geo.km(low),
                    "route_ceiling_km": geo.km(high),
                    "gap_ceiling_pct": percent(high - low, low),
                }
    for edition, rows in limits.items():
        separate_low, separate_high = map(sum, zip(rows["kfc"], rows["mcd"]))
        low, high = rows["both"]
        result[edition]["optimal_saving_pct"] = [
            percent(separate_low - high, separate_low, upward=False),
            percent(separate_high - low, separate_high),
        ]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, help="Free reordering of the 35-stop supplement")
    parser.add_argument(
        "--records",
        type=Path,
        help="Additional route directory with kfc.csv, mcd.csv and both.csv in seq,id order",
    )
    parser.add_argument('--model', choices=['local','regions'], default='local')
    options = parser.parse_args()
    print(
        json.dumps(audit(Path(__file__).resolve().parents[2] / "data",
                         options.records, options.control, options.model), indent=2)
    )
