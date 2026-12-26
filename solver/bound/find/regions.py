"""Search for regional combs starting at a saved find/run.py solution."""

import argparse
import heapq
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from compact import compact
from forest import Master
from lp import report
from prepare import root

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from local import verify


def topology(z, seed, eps=1.0e-7):
    # Prefer short links when merging nearly tight components.
    rng = np.random.default_rng(seed)
    n = z.n
    graph = [{} for _ in range(n)]
    size = [1] * n
    idx = list(range(n))
    pos = np.asarray(z.p, float) / 1e5
    cap = [2.0] * n
    heap = []

    def add(u, v, x):
        graph[u][v] = graph[v][u] = x
        if cap[u] + cap[v] - 2 * x <= 2 + eps:
            base = math.dist(pos[u], pos[v])
            heapq.heappush(heap, (base * (1 + (rng.random() - 0.5) * 0.8), u, v))

    x = z.x[z.idx]
    active = (x > 1.0e-7) & (z.j < n)
    for u, v, w in zip(z.i[active].tolist(), z.j[active].tolist(), x[active].tolist()):
        add(u, v, w)
    h = []
    slack = []
    while heap:
        _, u, v = heapq.heappop(heap)
        if v not in graph[u]:
            continue
        if size[u] < size[v]:
            u, v = v, u
        if size[u] + size[v] > 2000:
            continue
        delta = cap[u] + cap[v] - 2 * graph[u][v]
        if delta > 2 + eps:
            continue
        cap[u] = delta
        pos[u] = (pos[u] * size[u] + pos[v] * size[v]) / (size[u] + size[v])
        size[u] += size[v]
        size[v] = 0
        h.append([idx[u], idx[v], 0])
        slack.append(0.0)
        idx[u] = n + len(h) - 1
        del graph[u][v]
        del graph[v][u]
        for k, x in graph[v].items():
            del graph[k][v]
            add(k, u, x + graph[u].get(k, 0.0))
        graph[v].clear()
    roots = [idx[i] for i in range(n) if size[i]]
    while len(roots) > 1:
        h.append([roots.pop(), roots.pop(), 0])
        slack.append(1.0)
        roots.append(n + len(h) - 1)
    return h, slack[:-1]


class Support:
    """A fractional support graph, with a distinguished final virtual vertex."""

    def __init__(self, n, a, c, x):
        self.n = n
        self.g = g = [{} for _ in range(n + 1)]
        for u, v, w in zip(a.tolist(), c.tolist(), x.tolist()):
            g[u][v] = g[v][u] = w
        self.h = h = [[] for _ in g]
        for u, d in enumerate(g):
            h[u] = [v for v, w in d.items() if w > 0.5000001]
        self.atoms = a
        self.end = c
        self.val = x

    def cuts(self, mode):
        data = (
            str(self.n + 1)
            + " "
            + str(len(self.val))
            + "\n"
            + "\n".join(f"{u} {v} {z:.14g}" for u, v, z in zip(self.atoms, self.end, self.val))
            + "\n"
        )
        run = subprocess.run(
            ["./regions", str(mode)], input=data.encode(), capture_output=True, check=True
        )
        return self.read(run.stdout)

    def read(self, raw):
        for line in raw.splitlines():
            _w, _k, *s = line.split()
            yield set(map(int, s))

    def reduce(self, S):
        # Move vertices incident to two crossing high edges to the other side.
        h = self.h
        g = self.g
        n = self.n
        if n in S:
            S = set(range(n + 1)) - S
        candidates = set(S)
        for a in S:
            candidates.update(h[a])
        while candidates:
            u = candidates.pop()
            if len(h[u]) == 2 and all((v in S) != (u in S) for v in h[u]):
                if u in S:
                    S.remove(u)
                else:
                    S.add(u)
                candidates.update(h[u])
        if n in S:
            S = set(range(n + 1)) - S
        F = []
        value = 0
        for u in S:
            for v, w in g[u].items():
                if v in S:
                    continue
                if w > 0.5000001:
                    F.append((u, v))
                    value += 1 - w
                else:
                    value += w
        if not len(F) % 2 or value >= 1 - 1.0e-7:
            return set(), [], 0.0
        return S, F, value


def scaled(z, geo=20, seed=None, threshold=1.0e-7):
    n = z.n
    if seed is None:
        h = z.h
        slack = np.r_[z.x[z.m : z.m + n - 2], 1]
    else:
        h, y = topology(z, seed)
        slack = y + [1]
    lo = np.zeros((2 * n - 1, 3))
    lo[:n] = np.asarray(z.p) / 1.0e5
    hi = lo.copy()
    tight = np.zeros(2 * n - 1, dtype=bool)
    tight[:n] = True
    size = np.ones(2 * n - 1, int)
    for k, (a, b, _) in enumerate(h):
        r = n + k
        lo[r] = np.minimum(lo[a], lo[b])
        hi[r] = np.maximum(hi[a], hi[b])
        size[r] = size[a] + size[b]
        if slack[k] < threshold and size[r] <= 2500 and math.dist(lo[r], hi[r]) <= geo:
            tight[r] = True
    parent = np.full(2 * n - 1, -1)
    for k in range(n - 2, -1, -1):
        t = n + k
        if parent[t] < 0 and tight[t]:
            parent[t] = t
        a, b, _ = h[k]
        parent[a] = parent[b] = parent[t]
    groups = [[] for _ in range(2 * n - 1)]
    for v, t in enumerate(parent[:n]):
        groups[max(v, t)].append(v)
    left = [g for g in groups if g]
    left.append([n])
    size = len(left)
    nodes = np.empty(n + 1, int)
    for k, g in enumerate(left):
        nodes[g] = k
    val = z.x[z.idx]
    a = nodes[z.i]
    b = nodes[z.j]
    ok = (a != b) & (val > 1.0e-7)
    pairs = np.minimum(a[ok], b[ok]) * size + np.maximum(a[ok], b[ok])
    ids, idx = np.unique(pairs, return_inverse=True)
    x = np.bincount(idx, weights=val[ok])
    return left, Support(size - 1, ids // size, ids % size, x)


def add(z, left, sup, cap=2048):
    fresh = {}

    def gather(ids):
        return tuple(sorted(v for g in ids for v in left[g]))

    cuts = sup.cuts(1)
    detail = {}
    for S in cuts:
        S, F, val = sup.reduce(S)
        if not 2 <= len(S) <= cap or len(F) > 97 or not len(F) % 2 or len(F) < 3:
            continue
        if any(sup.n in f for f in F) or len(F) * 2 != len({a for pair in F for a in pair}):
            continue
        handle = gather(S)
        if len(handle) > cap:
            continue
        teeth = [gather(f) for f in F]
        if max(map(len, teeth)) > cap or sum(map(len, teeth)) + len(handle) > 2 * cap:
            continue
        # A self-pair with unit weight charges the set boundary once.
        # With m such sets and z=2-m, the RHS 2m-z becomes 3m-2.
        groups = [z.group(handle)] + sorted(z.group(f) for f in teeth)
        E = tuple((v, v, 1) for v in groups)
        if E not in z.seen:
            fresh[E] = 2 - len(groups)
            detail[E] = (len(handle), sum(map(len, teeth)), val)
    report(
        "combs",
        len(fresh),
        "inc",
        sum(a + b for a, b, v in detail.values()),
        "mass",
        round(sum(1 - v for a, b, v in detail.values()), 2),
    )
    return fresh


def singleton(z):
    active = z.x[z.idx] > 1.0e-7
    return [[k] for k in range(z.n + 1)], Support(z.n, z.i[active], z.j[active], z.x[z.idx][active])


def subtours(z, left, sup, maxhandle=4096):
    fresh = {}
    for S in sup.cuts(0):
        if sup.n in S:
            S = set(range(sup.n + 1)) - S
        handle = tuple(sorted(v for g in S for v in left[g]))
        if not 2 <= len(handle) <= maxhandle:
            continue
        g = z.group(handle)
        # A single boundary and z=0 impose the ordinary subtour cut.
        E = ((g, g, 1),)
        if E not in z.seen:
            fresh[E] = 0
    report("SEC", len(fresh))
    return fresh


def candidates2(z, t):
    fresh = {}
    left, sup = singleton(z)
    fresh.update(subtours(z, left, sup))
    fresh.update(add(z, left, sup))
    for geo in (10, 50, 200, 1000):
        left, sup = scaled(z, geo, None if t % 2 == 0 else t)
        report("scale", geo, len(left))
        fresh.update(add(z, left, sup))
    return [(v, E) for E, v in fresh.items()]


def batch(z, t):
    out = {}
    if t % 2 == 0:
        scales = [30, 100, 320, 1000, 3000]
        seed = None
    else:
        scales = [20, 80, 250, 750, 2000]
        seed = t
    left, sup = singleton(z)
    out.update(subtours(z, left, sup))
    for geo in scales:
        left, sup = scaled(z, geo, seed)
        report("scale", geo, len(left))
        out.update(add(z, left, sup))
        if geo in (320, 250):
            out.update(subtours(z, left, sup))
    return [(v, E) for E, v in out.items()]


def run(b, rounds):
    # Our earlier search used a different starting graph for each brand.
    base = "r24" if b == "kfc" else "end"
    if not Path("work", base + ".basis").is_file():
        raise ValueError("Run find/run.py for this brand first")
    z = Master(
        b, {"kfc": 0.3, "mcd": 0.125, "both": 0.08}[b], 4, base=base, cache="work", max_iter=1000000
    )
    z.hi.setOptionValue("time_limit", 1800.0)
    if b != "kfc":
        z.hi.setOptionValue("simplex_dual_edge_weight_strategy", 1)
    z.solve()
    for t in range(rounds):
        new = candidates2(z, t) if b == "kfc" else batch(z, t)
        if b == "kfc" and t:
            z.addcolumns(z.price())
        z.addcuts(new)
        z.solve()
        z.backup(f"region{t}")
        if b != "kfc" and t + 1 < rounds and t % 2:
            for _ in range(2):
                cols = z.price()
                if not len(cols):
                    break
                z.hi.setOptionValue("simplex_strategy", 4)
                z.addcolumns(cols)
                z.solve()
            z.hi.setOptionValue("simplex_strategy", 1)
    for _ in range(15):
        cols = z.price()
        if not len(cols) or -sum(cols[:, 4]) < 150:
            break
        z.hi.setOptionValue("simplex_strategy", 4)
        z.addcolumns(cols)
        z.solve()
    z.backup("regional")
    doc = compact(z.certify("regional"))
    info = verify(Path.cwd() / "recheck", (root / "data/stores.csv").read_bytes(), b, doc)
    report("verified", info["lower_km"])
    Path("regions.json").write_text(json.dumps(doc, separators=(",", ":")) + "\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("brand", choices=("kfc", "mcd", "both"))
    cli.add_argument("scratch", type=Path, help="Existing output folder of find/run.py")
    cli.add_argument("--rounds", type=int, default=3)
    args = cli.parse_args()
    if args.rounds < 0:
        cli.error("Expected a nonnegative number of rounds")
    here = Path(__file__).resolve().parent
    os.chdir(args.scratch)
    if Path("regions.json").exists():
        raise FileExistsError("regions.json already exists")
    for name in ("regions", "price", "check"):
        source = here if name != "check" else here.parent
        target = name if name != "check" else "recheck"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O3",
                "-I",
                here.parent,
                source / (name + ".cpp"),
                "-o",
                target,
            ],
            check=True,
        )
    run(args.brand, args.rounds)


if __name__ == "__main__":
    main()
