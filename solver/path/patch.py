"""Improve an existing route by jointly reconnecting geographic neighborhoods."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from solve import solve

# Width, node budget, first and exclusive last count of exposed links,
# endpoint price weight, coverage, second-end sampling, singleton bound.
# An integer instead of a tuple requests that many standard refinement rounds.
PASSES = (
    (24, 28000, 96, 7000, 0, 2, 0, 0),
    (28, 36000, 96, 13000, 0, 2, 0, 0),
    (24, 18000, 72, 24000, .36, 3, 2, 1),
    (23, 9500, 114, 2000000, .18, 3, 0, 1),
    2,
    (27, 21000, 128, 30000, .51, 4, 0, 1),
    (30, 140000, 105, 4000, .10, 4, 1, 1),
    2,
    (30, 180000, 78, 6600, .21, 4, 0, 1),
    (29, 46000, 98, 28000, .30, 5, 1, 1),
    6,
)


def run(args):
    if not (1 <= args.first <= args.last <= len(PASSES)):
        raise ValueError("Invalid pass range")
    if args.output.resolve() in (args.input.resolve(), args.route.resolve()):
        raise ValueError("Refusing to overwrite input or supplied route")
    with tempfile.TemporaryDirectory(prefix="feast-patch-") as folder:
        engine = args.engine
        if not engine:
            engine = Path(folder) / "search"
            subprocess.run([os.environ.get("CXX", "c++"), "-O3", "-std=c++17",
                            Path(__file__).with_name("search.cpp"), "-o", engine], check=True)
        current = args.route
        for step in range(args.first, args.last + 1):
            settings = PASSES[step-1]
            refine = settings if isinstance(settings, int) else 0
            target = args.output if step == args.last else Path(folder) / f"{step}.csv"
            solve(argparse.Namespace(input=args.input, route=current, output=target,
                                     brand=args.brand, start=args.start, seed=args.seed,
                                     starts=1, neighbors=36, rounds=0, engine=engine,
                                     patch=None if refine else settings, refine=refine))
            current = target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--route", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--brand", choices=("kfc", "mcd", "both"), required=True)
    parser.add_argument("--start")
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--first", type=int, default=1, help="Resume at this pass (1-based)")
    parser.add_argument("--last", type=int, default=len(PASSES), help="Last pass to run (inclusive)")
    args = parser.parse_args()
    if not 0 <= args.seed < 2**31:
        parser.error("Expected a nonnegative 32-bit signed seed")
    run(args)


if __name__ == "__main__":
    main()
