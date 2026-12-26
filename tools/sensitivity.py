"""Rerun matching at three scales. Compare IDs, never treat a cluster as confirmed."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from collections import defaultdict, Counter

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.resolve import market_for, records

SCALES = ("0.75", "1.00", "1.25")
DATA = ROOT / "data"


def members(folder):
    evidence = defaultdict(set)
    for row in records(folder / "lineage.csv.gz"):
        if row["disposition"] in {"anchor", "linked"}:
            evidence[row["id"]].add((row["source"], row["source_id"]))
    return evidence


def measure(folder):
    result = defaultdict(set)
    for r in records(folder / "stores.csv"):
        b = r["brand"]
        result[b, market_for(b, r["country"])].add(r["id"])
    return result


def common_origins():
    """Find repeated primary source IDs in the same published cluster."""
    src = {}
    for r in records(DATA / "lineage.csv.gz"):
        if r["disposition"] in {"linked", "anchor"}:
            src[r["source"], r["source_id"]] = r["id"]
    shared = defaultdict(set)
    for r in records(ROOT / "sources/overture/upstream.csv.gz"):
        rid = r["record_id"]
        code = r["dataset"].lower()
        if r["property"] or not rid or code not in ("alltheplaces", "foursquare"):
            continue
        store = src.get(("overture", r["source_id"]))
        pair = ("fsq", rid) if code == "foursquare" else ("atp", "atp:" + rid)
        if store and src.get(pair) == store:
            shared[code].add(store)
    print("Repeated upstream IDs by primary feed", {k: len(v) for k, v in shared.items()})
    return set().union(*shared.values())


def study(work, reuse):
    for s in SCALES:
        folder = work / s
        if not reuse:
            folder.mkdir(parents=True, exist_ok=False)
            subprocess.run([sys.executable, "-B", ROOT / "tools/resolve.py", "--scale", s,
                            "--output", folder], check=True, stdout=subprocess.DEVNULL)
        info = json.loads((folder / "selection.json").read_text())
        if info["radius_scale"] != float(s):
            raise ValueError("Unexpected radius scale")
        print(s, info["geocoded"], "held clusters", info["review_clusters"],
              "linked records", info["decisions"]["linked"])
    for name in ("stores.csv", "markets.csv", "selection.json", "lineage.csv.gz",
                 "review.csv.gz", "unlocated.csv"):
        # Ignore gzip header/compressor differences between platforms.
        read = gzip.open if name.endswith(".gz") else open
        with read(DATA / name, "rb") as published, read(work / "1.00" / name, "rb") as rebuilt:
            if published.read() != rebuilt.read():
                raise ValueError(f"Baseline differs from frozen data: {name}")
    low, ref, high = [measure(work / s) for s in SCALES]
    before = members(DATA)
    stable = set(before)
    for scale in ("0.75", "1.25"):
        after = members(work / scale)
        stable.intersection_update(k for k in before if before[k] == after.get(k))
    del before, after
    shared = common_origins()
    markets = list(records(DATA / "markets.csv"))
    if any(set(run) - {(r["brand"], r["country"]) for r in markets}
           for run in (low, ref, high)):
        raise ValueError("Unexpected market outside benchmark")
    rows = []
    for r in markets:
        key = r["brand"], r["country"]
        a, b, c = low[key], ref[key], high[key]
        if len(b) != int(r["snapshot"]):
            raise ValueError(key)
        item = {k: r[k] for k in ("brand", "country", "market", "benchmark", "as_of")}
        item.update(n075=len(a), n100=len(b), n125=len(c),
                    lost075=len(b-a), new075=len(a-b), lost125=len(b-c), new125=len(c-b),
                    common=len(a & b & c), unchanged=len(b & stable), single=int(r["single_source"]),
                    repeated_upstream=len(b & shared), delta=len(b)-int(r["benchmark"]))
        rows.append(item)
    for brand in ("mcd", "kfc", "both"):
        group = [r for r in rows if brand == "both" or r["brand"] == brand]
        metrics = list(rows[0])[5:-1]
        print(brand, {k: sum(r[k] for r in group) for k in metrics})
        print("Signs of deviations", Counter((r["delta"] > 0)-(r["delta"] < 0) for r in group))
        for fn in (min, max):
            r = fn(group, key=lambda z: z["delta"])
            print(r["brand"], r["country"], r["delta"])
        r = max(group, key=lambda z: abs(z["n125"]-z["n075"]))
        print("Largest endpoint difference", r["brand"], r["country"], r["n075"], r["n125"])
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--work", type=Path, required=True, help="Fresh scratch directory")
    cli.add_argument("--reuse", action="store_true", help="Use the three existing scratch runs")
    cli.add_argument("--output", type=Path, help="Write a new CSV instead of checking the published one")
    args = cli.parse_args()
    rows = study(args.work.resolve(), args.reuse)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        expected = list(records(ROOT / "report/sensitivity.csv"))
        if expected != [{k: str(v) for k, v in row.items()} for row in rows]:
            raise ValueError("Results differ from published sensitivity.csv")
        print("All market rows matched.")


if __name__ == "__main__":
    main()
