"""Plan an open tour of one or both brands using spherical distances."""

import argparse
import csv
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import cKDTree


def load(path, brand, start):
    groups = {}
    ids = set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if brand != "both" and row["brand"] != brand:
                continue
            key = row["id"]
            if not key or key in ids or row["brand"] not in ("mcd", "kfc"):
                raise ValueError(f"Invalid brand or empty/duplicate ID: {key!r}")
            ids.add(key)
            lat, lon = float(row["lat"]), float(row["lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError(f"Invalid latitude or longitude at {key!r}")
            if abs(lat) == 90 or lon == 180:
                lon = 0 if abs(lat) == 90 else -180
            groups.setdefault((lat, lon), []).append(key)
    if not ids:
        raise ValueError("No stores selected")
    if start is not None and start not in ids:
        raise ValueError(f"Start ID {start!r} is absent from this selection")
    return groups


def sphere(coords):
    lat, lon = np.radians(coords).T
    return np.column_stack((np.cos(lat) * np.cos(lon),
                            np.cos(lat) * np.sin(lon), np.sin(lat)))


def distances(v):
    # atan2 is well-conditioned for both tiny and near-antipodal legs.
    a, b = v[:-1], v[1:]
    return 6371.0088 * np.arctan2(np.linalg.norm(np.cross(a, b), axis=1),
                                 np.einsum("ij,ij->i", a, b))


def write_instance(stream, vectors, args, seed):
    n = len(vectors)
    np.asarray([n, args.rounds, seed, int(args.start is not None)],
               dtype=np.int32).tofile(stream)
    vectors.astype(np.float64).tofile(stream)
    if n <= 17:
        return
    stages = [n]
    while not getattr(args, "route", None) and stages[-1] > 120:
        stages.append((stages[-1] + 1) // 2)
    for size in reversed(stages):
        tree = cKDTree(vectors[:size])
        k = min(size - 1, args.neighbors)
        np.asarray([size, k], dtype=np.int32).tofile(stream)
        for offset in range(0, size, 8192):
            end = min(size, offset + 8192)
            _, indices = tree.query(vectors[offset:end], k=k + 1)
            # Drop self, accounting for ties at machine precision.
            others = indices != np.arange(offset, end)[:, None]
            others[:, -1] &= ~others[:, :-1].all(axis=1)
            indices[others].reshape(-1, k).astype(np.int32).tofile(stream)


def read_route(path, groups, start):
    places = {name: point for point, group in groups.items() for name in group}
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if "id" not in (rows.fieldnames or []):
            raise ValueError("Route requires an id column")
        names = [row["id"] for row in rows]
    if len(names) != len(places) or set(names) != places.keys():
        raise ValueError("Input route must visit each selected ID exactly once")
    if start is not None and names[0] != start:
        raise ValueError("Input route must begin at the requested stop")
    return list(dict.fromkeys(places[name] for name in names))


def solve(args):
    groups = load(args.input, args.brand, args.start)
    route = getattr(args, "route", None)
    refine = getattr(args, "refine", 0)
    patch = getattr(args, "patch", None)
    if route and (args.starts != 1 or (refine < 1 and not patch)):
        raise ValueError("--route requires --starts 1 and positive --refine")
    if route and Path(args.output).resolve() == Path(route).resolve():
        raise ValueError("Refusing to overwrite the supplied route")
    with tempfile.TemporaryDirectory(prefix="feast-") as tmp:
        engine = Path(tmp) / "search"
        instance = Path(tmp) / "points.bin"
        if args.engine:
            engine = Path(args.engine).resolve()
        else:
            subprocess.run([os.environ.get("CXX", "c++"), "-O3", "-std=c++17",
                            Path(__file__).with_name("search.cpp"), "-o", engine],
                           check=True)
        starts = 1 if len(groups) <= 17 else args.starts
        incumbent = None
        best = math.inf
        for seed in range(args.seed, args.seed + starts):
            if route:
                coords = read_route(route, groups, args.start)
                best = math.fsum(distances(sphere(coords)))
            else:
                coords = sorted(groups)
                np.random.default_rng(seed).shuffle(coords)
            if args.start is not None:
                i = next(i for i, p in enumerate(coords) if args.start in groups[p])
                coords[0], coords[i] = coords[i], coords[0]
            vectors = sphere(coords)
            with instance.open("wb") as stream:
                write_instance(stream, vectors, args, seed)
                if incumbent is not None:
                    indices = {coord: i for i, coord in enumerate(coords)}
                    np.asarray([indices[p] for p in incumbent], dtype=np.int32).tofile(stream)
            command = [engine, instance]
            if patch:
                command.extend(["patch", *map(str, patch)])
            elif refine and seed + 1 == args.seed + starts:
                command.append(str(refine))
                if route:
                    command.append(getattr(args, "resume_mode", "resume"))
            order = list(map(int, subprocess.check_output(command).split()))
            if sorted(order) != list(range(len(coords))) or (args.start and order[0] != 0):
                raise RuntimeError("Search did not return the expected permutation")
            legs = np.r_[0., distances(vectors[order])]
            length = math.fsum(legs)
            if length > best + 1e-5:
                raise RuntimeError("Merging worsened the incumbent")
            best = length
            incumbent = [coords[i] for i in order]
            print(f"seed {seed} cumulative best {length:.6f} km", file=sys.stderr)
    rows = []
    for i, leg, total in zip(order, legs, np.cumsum(legs)):
        for key in sorted(groups[coords[i]], key=lambda key: (key != args.start, key)):
            rows.append([len(rows) + 1, key, f"{leg:.9f}", f"{total:.9f}"])
            leg = 0.
    if Path(args.output).resolve() == Path(args.input).resolve():
        raise ValueError("Refusing to overwrite input")
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["seq", "id", "leg_km", "total_km"])
        writer.writerows(rows)
    method = "exact DP" if len(order) <= 17 else "heuristic"
    print(f"{args.brand} {len(rows)} IDs / {len(coords)} positions, "
          f"{math.fsum(legs):.6f} km ({method}), {rows[0][1]} -> {rows[-1][1]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--brand", choices=["mcd", "kfc", "both"], required=True)
    parser.add_argument("--start", help="Require this store ID to be first")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--starts", type=int, default=1, help="Sequential starts with crossover")
    parser.add_argument("--neighbors", type=int, default=24)
    parser.add_argument("--rounds", type=int, default=8)
    parser.add_argument("--refine", type=int, default=0,
                        help="Multiscale exchange passes after the final start")
    parser.add_argument("--route", help="Refine this CSV route instead of generating one")
    parser.add_argument("--engine", help="Optional precompiled search executable")
    args = parser.parse_args()
    if not (1 <= args.starts <= 10000 and 0 <= args.seed <= 2**31 - args.starts
            and 0 <= args.rounds <= 10000
            and 4 <= args.neighbors <= 256):
        parser.error("Expected seeds in [0,2^31), starts 1..10000, rounds 0..10000, neighbors 4..256")
    if not 0 <= args.refine <= 1000:
        parser.error("Expected --refine in 0..1000")
    if args.route and (not args.refine or args.starts != 1):
        parser.error("--route requires --starts 1 and positive --refine")
    solve(args)


if __name__ == "__main__":
    main()
