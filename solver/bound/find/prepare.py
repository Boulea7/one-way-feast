"""Seed a restricted support graph from the earlier full-tree witness."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "solver/bound"))
import bound


def setup(b="kfc"):
    doc = json.loads((root / "data/bounds" / (b + ".json")).read_text())
    points = bound.read_points((root / "data/stores.csv").read_bytes(), b)
    return doc, points


def encode(doc, points):
    lines = [f"{len(points)} {len(doc['combs'])}"]
    lines.extend(" ".join(map(str, p)) for p in points)
    lines.append(bound.integers(doc["prices_cm"]))
    bound.append_combs(lines, doc["combs"])
    return ("\n".join(lines) + "\n").encode()


def compute(doc, points, k=None):
    run = subprocess.run(
        ["./alpha"] + ([str(k)] if k is not None else []),
        input=encode(doc, points),
        capture_output=True,
        check=True,
    )
    value, edges, body = run.stdout.split(b"\n", 2)
    value = int(value)
    n = len(points)
    tree = np.fromstring(edges, sep=" ", dtype=np.int32).reshape(n - 1, 2)
    doc.update(
        lower_cm=value,
        lower_km=value / 1e5,
        tree_edges=tree.ravel().tolist(),
        comb_count=len(doc["combs"]),
    )
    if k is None:
        return value
    vals = np.fromstring(body, sep=" ", dtype=np.int64)
    hier = vals[: 3 * (n - 1)].reshape(n - 1, 3)
    candidates = vals[3 * (n - 1) :].reshape(-1, 5)
    return tree, hier, candidates


if __name__ == "__main__":
    b = sys.argv[1] if len(sys.argv) > 1 else "kfc"
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    d, p = setup(b)
    Path(b + ".points").write_text(json.dumps(p))
    low = d["lower_cm"]
    tr, hi, ed = compute(d, p, k)
    assert d["lower_cm"] == low
    np.savez(b + ".npz", tree=tr, hier=hi, edges=ed)
    print("edges", len(ed), "hier", hi.shape)
    print(
        "n alpha below",
        [
            (i, np.count_nonzero(ed[:, 4] <= i * 1e5))
            for i in [0, 0.001, 0.01, 0.1, 0.5, 1, 2, 5, 10, 20, 50, 100, 200]
        ],
    )
    print("distinct heights", len(set(hi[:, 2])))
    print("stats", np.percentile(ed[:, 4], [0, 10, 25, 40, 50, 60, 70, 90, 100]) / 1e5)
