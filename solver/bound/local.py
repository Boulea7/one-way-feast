"""Verify local path inequalities without the LP or any optimization code."""

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

try:
    from . import bound
except ImportError:
    import bound

METHOD = "sphere-cm-24-local-paths-v3"


def lines_for(points, proof):
    n = len(points)
    combs, atoms, terms = proof["combs"], proof["groups"], proof["path_cuts"]
    if n < 2 or not all(isinstance(v, list) for v in (combs, atoms, terms)):
        raise ValueError("Expected a nontrivial instance and lists of inequalities")
    if len(proof["prices_cm"]) != n or len(proof["tree_edges"]) != 2 * (n - 1):
        raise ValueError("Wrong price or edge count")
    lines = [f"{n} {len(combs)}"]
    lines.extend(f"{x} {y} {z}" for x, y, z in points)
    lines.append(bound.integers(proof["prices_cm"]))
    bound.append_combs(lines, combs)
    lines.append(f"{len(atoms)} {len(terms)}")
    lines.extend(f"{len(a)} {bound.integers(a)}" for a in atoms)
    for reward, maximum, edges in terms:
        if type(reward) is not int or type(maximum) is not int:
            raise ValueError("Expected integer rewards and path weights")
        if not isinstance(edges, list) or not all(len(e) == 3 for e in edges):
            raise ValueError("Malformed path inequality")
        lines.append(f"{reward} {maximum} {len(edges)}")
        lines.extend(bound.integers(e) for e in edges)
    lines.append(bound.integers(proof["tree_edges"]))
    return lines


def replay(binary, points, proof):
    lines = lines_for(points, proof)
    proc = subprocess.run(
        [binary, "--forests"],
        input="\n".join(lines) + "\n",
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode:
        raise ValueError("Invalid local path certificate")
    return int(proc.stdout)


def validate(blob, brand, proof, points, lower):
    counts = ("n", "comb_count", "path_cut_count", "lower_cm")
    if not isinstance(proof, dict) or any(type(proof.get(k)) is not int for k in counts):
        raise ValueError("Expected integer counts and centimetres")
    info = {
        "method": METHOD,
        "input_sha256": hashlib.sha256(blob).hexdigest(),
        "brand": brand,
        "n": len(points),
        "lower_cm": lower,
        "lower_km": lower / 100000,
        "radius_km": bound.R / 100000,
        "comb_count": len(proof["combs"]),
        "path_cut_count": len(proof["path_cuts"]),
    }
    required = ("combs", "groups", "path_cuts", "prices_cm", "tree_edges")
    if proof != dict(info, **{k: proof[k] for k in required}):
        raise ValueError("Claimed lower bound or metadata differs from replay")
    return info


def verify(binary, blob, brand, proof):
    points = bound.read_points(blob, brand)
    return validate(blob, brand, proof, points, replay(binary, points, proof))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/stores.csv"))
    parser.add_argument("--brand", required=True, choices=["kfc", "mcd", "both"])
    parser.add_argument("proof", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        binary = bound.build(tmp, "check")
        result = verify(
            binary,
            args.input.read_bytes(),
            args.brand,
            json.loads(args.proof.read_text(encoding="utf-8")),
        )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
