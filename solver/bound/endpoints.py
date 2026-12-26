"""Additional certified lower cost when one or both endpoints are fixed."""

import argparse
import csv
import io
import json
import sys
import tempfile
from pathlib import Path

try:
    from . import bound, local
except ImportError:
    import bound
    import local


def effective_prices(proof):
    prices = list(proof["prices_cm"])
    for reward, *sets in proof["combs"]:
        for vertices in sets:
            for i in vertices:
                prices[i] -= reward
    for reward, _, edges in proof["path_cuts"]:
        peak = {}
        for a, b, weight in edges:
            peak[a] = max(peak.get(a, 0), weight)
            peak[b] = max(peak.get(b, 0), weight)
        for group, weight in peak.items():
            for i in proof["groups"][group]:
                prices[i] -= reward * weight
    return prices


def increases(prices, start=None, end=None):
    first, second = sorted(prices)[:2]
    if start is None:
        if end is not None:
            raise ValueError("Supply a start when specifying the end")
        return [max(0, value - second) for value in prices]
    if end is None:
        return max(0, prices[start] - second)
    if start == end:
        raise ValueError("An open visit to two or more stops has distinct endpoints")
    return prices[start] + prices[end] - first - second


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, default=Path("data/stores.csv"))
    cli.add_argument("--brand", required=True, choices=["kfc", "mcd", "both"])
    cli.add_argument("--start", help="A stop ID. If absent, emit all starts in CSV order.")
    cli.add_argument("--end", help="A different stop ID")
    cli.add_argument("proof", type=Path)
    args = cli.parse_args()
    blob = args.input.read_bytes()
    proof = json.loads(args.proof.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        info = local.verify(bound.build(tmp, "check"), blob, args.brand, proof)
    rows = csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline=""))
    ids = [r["id"] for r in rows if args.brand == "both" or r["brand"] == args.brand]
    indices = {code: i for i, code in enumerate(ids)}
    prices = effective_prices(proof)
    for code in (args.start, args.end):
        if code is not None and code not in indices:
            cli.error(f"No such stop in this route: {code}")
    extra = increases(prices, indices.get(args.start), indices.get(args.end))
    if isinstance(extra, list):
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["id", "addition_cm", "lower_cm"])
        for code, value in zip(ids, extra):
            writer.writerow((code, value, info["lower_cm"] + value))
    else:
        print(
            json.dumps(
                {
                    "brand": args.brand,
                    "start": args.start,
                    "end": args.end,
                    "base_cm": info["lower_cm"],
                    "addition_cm": extra,
                    "lower_cm": info["lower_cm"] + extra,
                }
            )
        )


if __name__ == "__main__":
    main()
