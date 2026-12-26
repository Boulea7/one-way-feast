"""Reproduce the three free-endpoint searches, then orient them for publication."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from solver.path.solve import distances, sphere

ENGINE = ROOT / "solver/path"
BRANDS = ("kfc", "mcd", "both")


def orient(src, dest, data, brand):
    with data.open(encoding="utf-8", newline="") as f:
        stores = {r["id"]: r for r in csv.DictReader(f)
                  if brand == "both" or r["brand"] == brand}
    with src.open(encoding="utf-8", newline="") as f:
        order = [r["id"] for r in csv.DictReader(f)]
    if len(order) != len(stores) or set(order) != stores.keys():
        raise ValueError("The tour must contain every selected ID once.")
    # Reversing a symmetric path costs nothing. Do not fix an endpoint during search.
    def hawaii(key):
        return stores[key]["country"] == "US" and stores[key]["region"] == "HI"
    if hawaii(order[-1]) and not hawaii(order[0]):
        order.reverse()
    vectors = sphere([(float(stores[k]["lat"]), float(stores[k]["lon"])) for k in order])
    legs = np.r_[0., distances(vectors)]
    total = np.cumsum(legs)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["seq", "id", "leg_km", "total_km"])
        for i, key in enumerate(order):
            writer.writerow([i+1, key, f"{legs[i]:.9f}", f"{total[i]:.9f}"])
    print(f"{brand} {len(order):,} visits {order[0]} → {order[-1]} {total[-1]:,.6f} km")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "data")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--brand", choices=BRANDS)
    p.add_argument("--orient-only", action="store_true",
                   help="Orient completed patches, or stage 2 CSVs if no patch exists.")
    args = p.parse_args()
    data = args.folder / "stores.csv"
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    engine = work / "refiner"
    if not args.orient_only:
        subprocess.run([os.environ.get("CXX", "c++"), "-O3", "-std=c++17",
                        ENGINE / "search.cpp", "-o", engine], check=True)
    for b in [args.brand] if args.brand else BRANDS:
        init, first, final = (work / f"{b}.{stage}.csv" for stage in ("init", "r1", "r2"))
        patched = work / f"{b}.patched.csv"
        if not args.orient_only:
            call = [sys.executable, ENGINE / "solve.py", "--engine", engine, "--input", data, "--brand", b]
            subprocess.run(call + ["--seed", "42", "--starts", "24", "--rounds", "36",
                                   "--neighbors", "40", "--output", init], check=True)
            subprocess.run(call + ["--seed", "42", "--route", init, "--neighbors", "48",
                                   "--refine", "10" if b == "both" else "14", "--output", first], check=True)
            subprocess.run(call + ["--seed", "2026", "--route", first, "--neighbors", "56",
                                   "--refine", "14" if b == "both" else "12", "--output", final], check=True)
            oriented = work / f"{b}.oriented.csv"
            orient(final, oriented, data, b)
            subprocess.run([sys.executable, ENGINE / "patch.py", "--engine", engine,
                            "--input", data, "--brand", b, "--route", oriented,
                            "--output", patched], check=True)
        source = final if args.orient_only and not patched.exists() else patched
        orient(source, args.folder / "routes" / f"{b}.csv", data, b)


if __name__ == "__main__":
    main()
