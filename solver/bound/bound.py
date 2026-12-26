"""Recompute or replay a complete-graph lower bound for an open spherical tour."""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

R = 637_100_880  # centimetres
S = 10**24
PI_S = 3_141_592_653_589_793_238_462_643
METHOD = "sphere-cm-24-boruvka-cuts-v1"
COMB_METHOD = "sphere-cm-24-combs-v2"


def sincos(value, limit):
    """Fixed-point Taylor series on [-pi, pi], truncating each term separately."""
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?", value):
        raise ValueError("Invalid decimal coordinate")
    angle = Decimal(value)
    if not -limit <= angle <= limit:
        raise ValueError(f"Coordinate outside [-{limit}, {limit}]")
    a, b = angle.as_integer_ratio()
    x = abs(a) * PI_S // (180 * b)
    sine = odd = x
    cosine = even = S
    square = x * x
    for k in range(2, 49, 2):
        even = even * square // (S * S * (k - 1) * k)
        odd = odd * square // (S * S * k * (k + 1))
        if not (even or odd):
            break
        if k % 4:
            cosine -= even
            sine -= odd
        else:
            cosine += even
            sine += odd
    return (-sine if a < 0 else sine), cosine


def project(lat, lon):
    sy, cy = sincos(lat.strip(), 90)
    sx, cx = sincos(lon.strip(), 180)
    return tuple((v * R + S * S // 2) // (S * S) for v in (cy * cx, cy * sx, sy * S))


def read_points(blob, brand):
    seen = set()
    result = []
    for row in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline="")):
        if row["brand"] not in ("mcd", "kfc"):
            raise ValueError("Unexpected brand")
        if brand != "both" and row["brand"] != brand:
            continue
        if not row["id"] or row["id"] in seen:
            raise ValueError("Missing or duplicate store ID")
        seen.add(row["id"])
        result.append(project(row["lat"], row["lon"]))
    if not 1 <= len(result) <= 1_000_000:
        raise ValueError("Expected 1 to 1,000,000 matching records")
    return result


def build(folder, name="dual"):
    binary = Path(folder) / name
    subprocess.run(
        [
            os.environ.get("CXX", "c++"),
            "-std=c++17",
            "-O3",
            str(Path(__file__).with_name(f"{name}.cpp")),
            "-o",
            str(binary),
        ],
        check=True,
    )
    return binary


def solve(binary, points, iterations, witness=None):
    n = len(points)
    if witness is not None:
        if not isinstance(witness, list) or not n <= len(witness) < 2 * n:
            raise ValueError("Invalid witness length")
        if any(type(v) is not int or abs(v) > R * 2 for v in witness):
            raise ValueError("Invalid price")
    if n == 1:
        if witness not in (None, [0]):
            raise ValueError("Invalid singleton witness")
        return 0, 0, [0]
    request = [f"{n} {iterations if witness is None else 0}"]
    request.extend(f"{x} {y} {z}" for x, y, z in points)
    if witness is not None:
        request.extend(map(str, witness))
    out = subprocess.run(
        [binary], input="\n".join(request) + "\n", text=True, capture_output=True, check=True
    ).stdout
    mst, lower, cuts, *proof = map(int, out.split())
    if len(proof) != n + cuts or lower < mst:
        raise ValueError("Inconsistent bound or proof")
    return mst, lower, proof


def integers(values):
    if not isinstance(values, list) or any(type(v) is not int for v in values):
        raise ValueError("Expected an integer array")
    return " ".join(map(str, values))


def append_combs(lines, combs):
    for item in combs:
        if not isinstance(item, list) or not item or type(item[0]) is not int:
            raise ValueError("Invalid comb")
        lines.append(f"{item[0]} {len(item)-1}")
        for group in item[1:]:
            values = integers(group)
            lines.append(f"{len(group)} {values}")


def replay_combs(binary, points, proof):
    """Verify the tree, all its possible replacements, prices and comb inequalities."""
    n = len(points)
    prices, tree, combs = proof["prices_cm"], proof["tree_edges"], proof["combs"]
    if (
        not isinstance(combs, list)
        or not isinstance(prices, list) or len(prices) != n
        or not isinstance(tree, list) or len(tree) != 2 * (n - 1)
    ):
        raise ValueError("Invalid comb certificate shape")
    lines = [f"{n} {len(combs)}"]
    lines.extend(f"{x} {y} {z}" for x, y, z in points)
    lines.append(integers(prices))
    append_combs(lines, combs)
    lines.append(integers(tree))
    result = subprocess.run([binary], input="\n".join(lines) + "\n", text=True, capture_output=True)
    if result.returncode:
        raise ValueError("Invalid prices, comb structure or spanning tree")
    return int(result.stdout)


def optimize_combs(binary, points, prices, lower, rounds):
    """The supplied price vector is a warm start. Recheck the output separately."""
    proof = {"prices_cm": prices, "combs": []}
    for offset in range(0, rounds, 32):
        lower, proof = comb_batch(binary, points, lower, proof, offset, min(32, rounds - offset))
    return lower, proof


def comb_batch(binary, points, lower, proof, offset, rounds):
    n = len(points)
    request = [f"{n} {lower} {rounds}"]
    request.extend(f"{x} {y} {z}" for x, y, z in points)
    request.append(integers(proof["prices_cm"][:n]))
    request.append(f"{offset} {len(proof['combs'])}")
    append_combs(request, proof["combs"])
    raw = subprocess.run(
        [binary], input="\n".join(request) + "\n", text=True, stdout=subprocess.PIPE, check=True
    ).stdout.splitlines()
    claimed, count = map(int, raw[0].split())
    if count != n or claimed < lower:
        raise ValueError("Inconsistent comb result")
    combs = []
    for line in raw[3:]:
        values = iter(map(int, line.split()))
        item = [next(values)]
        groups = next(values)
        for _ in range(groups):
            size = next(values)
            item.append([next(values) for _ in range(size)])
        if next(values, None) is not None:
            raise ValueError("Surplus comb data")
        combs.append(item)
    return claimed, {
        "prices_cm": list(map(int, raw[1].split())),
        "tree_edges": list(map(int, raw[2].split())),
        "combs": combs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--brand", required=True, choices=["mcd", "kfc", "both"])
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--comb-rounds", type=int, default=0)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output", type=Path)
    target.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if not 1 <= args.iterations <= 100000:
        parser.error("iterations must be between 1 and 100000")
    if not 0 <= args.comb_rounds <= 100:
        parser.error("comb-rounds must be between 0 and 100")
    if args.verify and args.comb_rounds:
        parser.error("verify detects the certificate method automatically")
    blob = args.input.read_bytes()
    points = read_points(blob, args.brand)
    existing = json.loads(args.verify.read_text(encoding="utf8")) if args.verify else None
    if args.verify:
        if not isinstance(existing, dict) or existing.get("method") not in (METHOD, COMB_METHOD):
            raise ValueError("Unknown certificate method")
        sizes = ("n", "lower_cm", "comb_count" if existing["method"] == COMB_METHOD else "cuts")
        if any(type(existing.get(field)) is not int for field in sizes):
            raise ValueError("Certificate counts and centimetres must be integers")
    use_combs = existing["method"] == COMB_METHOD if args.verify else bool(args.comb_rounds)
    if use_combs and len(points) == 1:
        parser.error("use the default singleton certificate for a single point")
    with tempfile.TemporaryDirectory() as folder:
        if use_combs:
            if args.verify:
                witness = {key: existing[key] for key in ("prices_cm", "tree_edges", "combs")}
                claimed = existing["lower_cm"]
            else:
                _, base, prices = solve(build(folder), points, args.iterations)
                claimed, witness = optimize_combs(
                    build(folder, "comb"), points, prices, base, args.comb_rounds
                )
            lower = replay_combs(build(folder, "check"), points, witness)
            if lower != claimed:
                raise ValueError("Comb bound failed independent verification")
            details = {"comb_count": len(witness["combs"])}
        else:
            mst, lower, proof = solve(
                build(folder), points, args.iterations, existing["prices_cm"] if args.verify else None
            )
            details = {"mst_lower_km": mst / 100000, "cuts": len(proof) - len(points)}
            witness = {"prices_cm": proof}
    report = {
        "method": COMB_METHOD if use_combs else METHOD,
        "input_sha256": hashlib.sha256(blob).hexdigest(),
        "brand": args.brand,
        "n": len(points),
        "radius_km": R / 100000,
        "lower_km": lower / 100000,
        "lower_cm": lower,
        **details,
    }
    if args.verify:
        if existing != dict(report, **witness):
            raise ValueError("Witness or claimed lower bound does not match the input")
    else:
        if args.input.resolve() == args.output.resolve():
            parser.error("input and output must differ")
        body = json.dumps(dict(report, **witness), separators=(",", ":"))
        args.output.write_text(body + "\n", encoding="utf8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
