"""Continue a geometric local separation experiment, saving the best witness."""

import argparse
import json
import resource
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from local import verify

from compact import compact
from forest import Master
from lp import report
from prepare import root


def run(b, out, k0, rounds, alpha, degree, loadname, verify_every=0):
    rootp = Path(out)

    def peak():
        divisor = 1e6 if sys.platform == "darwin" else 1e3
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / divisor)

    z = Master(b, alpha, degree, base=loadname, cache=out, max_iter=1000000)
    z.hi.setOptionValue("time_limit", 2400.0)
    certified = -1
    best_path = rootp / "best.json"
    if best_path.exists():
        certified = json.loads(best_path.read_bytes())["lower_cm"]

    def verify_doc(tag):
        nonlocal certified
        doc = compact(z.certify(tag))
        info = verify(Path.cwd() / "recheck", (root / "data/stores.csv").read_bytes(), b, doc)
        if info["lower_cm"] > certified:
            certified = info["lower_cm"]
            best_path.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
        report("verified", tag, info["lower_km"], "peak MB", peak())

    z.solve()
    z.backup(f"r{k0}")
    for k in range(k0, rounds):
        if peak() > 1510:
            report("switching to pricing early because of memory", peak())
            break
        # Switch spatial resolutions, then try denser windows on longer links.
        if k == 0:
            size, rep, geo = 9, 2, 12
        elif k < 5:
            size, rep, geo = 10, 3, 60
        elif k < 8:
            size, rep, geo = 11, 3, 160
        else:
            size, rep, geo = 12, 4, 280
        cuts = z.candidates(size, rep, 26000, geo)
        e = z.price()
        z.addcolumns(e)
        z.addcuts(cuts)
        z.solve()
        z.backup(f"r{k + 1}")
        report("iteration", k + 1, "peak MB", peak(), "nnz", z.hi.getNumNz())
        if verify_every and (k + 1) % verify_every == 0:
            verify_doc(f"r{k + 1}")
    for j in range(10):
        e = z.price()
        if not len(e) or -sum(e[:, 4]) < 200:
            break
        z.hi.setOptionValue("simplex_strategy", 4)
        z.addcolumns(e)
        z.solve()
        z.backup(f"p{j}")
        report("pricing round", j, "peak MB", peak())
    z.backup("end")
    verify_doc("end")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("b")
    cli.add_argument("out")
    cli.add_argument("--start", default=0, type=int)
    cli.add_argument("--rounds", default=8, type=int)
    cli.add_argument("--alpha", default=0.125, type=float)
    cli.add_argument("--degree", default=4, type=int)
    cli.add_argument("--base", default=None)
    cli.add_argument("--verify-every", default=0, type=int)
    args = cli.parse_args()
    run(
        args.b,
        args.out,
        args.start,
        args.rounds,
        args.alpha,
        args.degree,
        args.base,
        args.verify_every,
    )
