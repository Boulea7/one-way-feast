"""Rebuild a v3 certificate from a v2 witness in a fresh scratch directory."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PROJECT = BASE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brand", choices=["kfc", "mcd", "both"])
    parser.add_argument("scratch", type=Path, help="A new directory, outside the source tree")
    args = parser.parse_args()
    out = args.scratch.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy()
    for name in (
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "OMP_NUM_THREADS",
    ):
        env[name] = "1"

    def call(*argv):
        print(*argv, flush=True)
        subprocess.run(argv, cwd=out, env=env, check=True)

    def py(script, *argv):
        call(sys.executable, "-B", HERE / script, *map(str, argv))

    for name in ["alpha", "price", "separate", "check"]:
        folder = BASE if name == "check" else HERE
        target = "recheck" if name == "check" else name
        call(
            env.get("CXX", "c++"),
            "-std=c++17",
            "-O3",
            "-I",
            BASE,
            folder / (name + ".cpp"),
            "-o",
            target,
        )

    b = args.brand
    py("prepare.py", b, 8 if b == "both" else 12)
    if b == "kfc":

        def stage(first, last, width, times, geo, cap, interval):
            options = ["--base", "r" + str(first)] if first else []
            py(
                "forest.py",
                "--cache",
                "work",
                "--start",
                first,
                "--rounds",
                last,
                "--reps",
                times,
                "--size",
                width,
                "--cap",
                cap,
                "--geo",
                geo,
                "--report",
                interval,
                *options,
            )

        stage(0, 5, 9, 2, 0, 1500, 1)
        stage(5, 11, 10, 4, 60, 26000, 3)
        stage(11, 16, 0, 1, 0, 2000, 3)
        stage(16, 20, 12, 5, 280, 26000, 4)
        stage(20, 24, 0, 1, 0, 2000, 4)
        py("compact.py", "work/r24.json", "candidate.json")
    else:
        py(
            "batch.py",
            b,
            "work",
            "--rounds",
            9 if b == "mcd" else 8,
            "--alpha",
            0.125 if b == "mcd" else 0.08,
            "--verify-every",
            6,
        )
        (out / "candidate.json").write_bytes((out / "work/best.json").read_bytes())
    py(BASE / "local.py", "--input", PROJECT / "data/stores.csv", "--brand", b, "candidate.json")


if __name__ == "__main__":
    main()
