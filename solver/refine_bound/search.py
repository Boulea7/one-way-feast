"""Floating-point search for a full local-path certificate, never used for replay."""

import json
import os
import resource
import subprocess
import sys
import tempfile
from collections import defaultdict
from contextlib import contextmanager
from itertools import pairwise
from pathlib import Path

import highspy as hp
import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree

from solver.bound import bound, local
from solver.revised_dual import revise

HERE = Path(__file__).resolve().parent
FIND = HERE.parent / "bound/find"
sys.path.insert(0, str(FIND))
import forest
import regions
from lp import report


def compile_tools(folder):
    sources = [HERE / "price.cpp", FIND / "regions.cpp", FIND / "separate.cpp"]
    for path in sources:
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O3",
                        "-I", FIND.parent, path, "-o", folder / path.stem], check=True)


def initialize(data, brand, points, old_count, gone):
    """Project old inequalities and extend them to full groups of revised vertices."""
    old = json.loads((data / "bounds/regions" / f"{brand}.json").read_bytes())
    if (old["input_sha256"] != revise.digest((data / "stores.csv").read_bytes())
            or old["brand"] != brand or old["n"] != old_count or old["method"] != local.METHOD):
        raise ValueError("Mismatched regional seed")
    doc, edges = revise.project(old, gone)
    n = len(doc["prices_cm"])
    if not n:
        raise ValueError("At least one original station is needed for this search")
    copies = defaultdict(list)
    if len(points) > n:
        anchors = cKDTree(points[:n]).query(points[n:], workers=1)[1]
        for v, u in enumerate(anchors.tolist(), n):
            copies[u].append(v)
            edges.add((u, v))
            doc["prices_cm"].append(doc["prices_cm"][u])

    def extend(group, cap):
        new = sorted(v for a in group for v in copies.get(a, ()))
        return group + new[:max(0, cap - len(group))]

    doc["groups"] = [extend(g, len(points)) for g in doc["groups"]]
    doc["combs"] = [[q, *[extend(g, 2048) for g in sets]] for q, *sets in doc["combs"]]
    doc["tree_edges"] = [u for e in sorted(edges) for u in e]
    return doc


def initial_path(rows, data, brand, routes):
    ids = {row["id"]: i for i, row in enumerate(rows)}
    route = (routes or data / "records") / f"{brand}.csv"
    order = [ids[r["id"]] for r in revise.read(route, ["id"]) if r["id"] in ids]
    if not routes:
        order.extend(sorted(set(ids.values()) - set(order)))
    if sorted(order) != list(range(len(rows))):
        raise ValueError("Invalid search path")
    return order


def encode(points, doc, h=None):
    n = len(points)
    combs = doc["combs"]
    lines = [f"{n} {len(combs)} 0"]
    lines.extend(f"{a} {b} {c}" for a, b, c in points)
    lines.append(bound.integers(doc["prices_cm"]))
    if h is None:
        lines.extend(["0 0 0"] * (n - 1))
    else:
        lines.extend(f"{a} {b} {c}" for a, b, c in h)
    bound.append_combs(lines, combs)
    groups, cuts = doc["groups"], doc["path_cuts"]
    lines.append(f"{len(groups)} {len(cuts)}")
    lines.extend(f"{len(g)} {bound.integers(g)}" for g in groups)
    for q, mx, edges in cuts:
        lines.append(f"{q} {mx} {len(edges)}")
        lines.extend(f"{u} {v} {w}" for u, v, w in edges)
    return lines


def invoke(binary, lines, *options):
    payload = ("\n".join(lines) + "\n").encode()
    if options == ("seed",):
        # price writes the MST before it reads the order. With two full
        # pipes macOS can block both writers. A seekable stdin removes the
        # circular wait without changing a byte of the pricing protocol.
        with tempfile.TemporaryFile() as stream:
            stream.write(payload)
            stream.seek(0)
            out = subprocess.run([binary, *options], stdin=stream,
                                 stdout=subprocess.PIPE, check=True).stdout
    else:
        out = subprocess.run([binary, *options], input=payload,
                             stdout=subprocess.PIPE, check=True).stdout
    return np.fromstring(out, dtype=np.int64, sep=" ")


def support(binary, points, doc, order):
    n = len(points)
    pool = revise.links(doc["tree_edges"]) | {tuple(sorted(e)) for e in pairwise(order)}
    nearest = cKDTree(points).query(points, k=min(5, n), workers=1)[1]
    pool.update((min(u, v), max(u, v)) for u, row in enumerate(nearest.tolist())
                for v in row if u != v)
    lines = encode(points, doc)
    lines.append(str(len(pool)))
    lines.extend(f"{i} {j}" for i, j in sorted(pool))
    lines.extend(["4000 3", bound.integers(order)])
    out = invoke(binary, lines, "seed")
    h = out[2*n-1:5*n-4].reshape(-1, 3).copy()
    candidates = out[5*n-4:].reshape(-1, 5)
    _, index = np.unique(candidates[:, 0] * (n + 1) + candidates[:, 1], return_index=True)
    edges = candidates[index]
    report("support", n, len(edges), "initial tree", out[0] / 1e5)
    return h, edges, int(out[0])


class Boundaries:
    """Lazily take the symmetric difference of edge sets for one group."""

    def __init__(self, n, groups, i, j):
        self.groups = groups
        self.adj = adj = [set() for _ in range(n + 1)]
        for e, (u, v) in enumerate(zip(i.tolist(), j.tolist())):
            adj[u].add(e)
            adj[v].add(e)

    def __getitem__(self, index):
        edges = set()
        for u in self.groups[index]:
            edges ^= self.adj[u]
        return edges


def require(status):
    if status != hp.HighsStatus.kOk:
        raise RuntimeError(str(status))


def peak_mb():
    divisor = 1e6 if sys.platform == "darwin" else 1e3
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / divisor)


@contextmanager
def working_folder(folder):
    # The original region separator calls ./regions in its working directory.
    old = Path.cwd()
    try:
        os.chdir(folder)
        yield
    finally:
        os.chdir(old)


class Search:
    def group(self, members):
        key = tuple(members)
        if key not in self.labels:
            self.labels[key] = len(self.groups)
            self.groups.append(key)
        return self.labels[key]

    def load_cuts(self, doc):
        self.labels = {}
        self.groups = []
        self.cuts = []
        prices = []
        for q, *sets in doc["combs"]:
            ids = [self.group(sorted(s)) for s in sets]
            row = tuple((i, i, 1) for i in ids)
            self.cuts.append((2 - len(row), row))
            prices.append(q)
        labels = [self.group(s) for s in doc["groups"]]
        for q, mx, edges in doc["path_cuts"]:
            row = tuple(sorted((*sorted((labels[u], labels[v])), w) for u, v, w in edges))
            self.cuts.append((mx, row))
            prices.append(q)
        self.seen = {row for _, row in self.cuts}
        self.initial = np.array(prices, dtype=np.int64)

    def columns(self, edges):
        n = self.n
        i, j, distance, t, _ = edges.T
        real = np.flatnonzero(j < n)
        m = len(edges)
        row = np.r_[i, j, 1 + t[real]]
        col = np.r_[np.arange(m), np.arange(m), real]
        degree_tree = sp.csr_matrix((np.ones(len(row)), (row, col)), shape=(2 * n, m))
        bags = Boundaries(n, self.groups, i, j)
        cuts, rhs = forest.coefficients(self.cuts, bags, m)
        heights = np.full(m, self.p0, dtype=np.int64)
        heights[real] = self.h[t[real] - n, 2]
        # Use the initial (fixed) dual shift even for late columns.
        discount = cuts[:len(self.initial)].T @ self.initial
        cost = distance + self.prices[i] + self.prices[j] - discount - heights
        return degree_tree, cuts, rhs, cost

    def __init__(self, tmp, points, doc, order):
        self.tmp = tmp
        self.binary = tmp / "price"
        self.p = points
        self.n = n = len(points)
        self.h, edges, self.base = support(self.binary, points, doc, order)
        self.load_cuts(doc)
        self.prices = np.array(doc["prices_cm"] + [0], dtype=np.int64)
        self.i, self.j = edges[:, :2].T.copy()
        self.keys = set((self.i * (n + 1) + self.j).tolist())
        self.m = m = len(edges)
        self.idx = np.arange(m)
        self.vars = self.idx.copy()
        self.p0 = 0
        top, cuts, rhs, cost = self.columns(edges)
        dummy = np.flatnonzero(self.j == n)
        self.p0 = int(np.partition(cost[dummy], 1)[1])
        self.base += self.p0 - int(cost[dummy].min())
        cost[dummy] -= self.p0
        if not np.array_equal(cost, edges[:, 4]):
            raise ValueError("Seed edge prices disagree")
        # x(LCA=t) + slack(t) - slack(left) - slack(right) = 1.
        parent = np.full(2 * n - 1, -1)
        parent[self.h[:, 0]] = parent[self.h[:, 1]] = np.arange(n, 2 * n - 1)
        gap = self.h[parent[n:-1] - n, 2] - self.h[:-1, 2]
        links = sp.csr_matrix((np.ones(n-2), (parent[n:-1] + 1, np.arange(n-2))),
                              shape=(2*n, n-2))
        slack = sp.eye(2*n, n-2, k=-n-1, format="csr") - links
        A = sp.bmat([[top, slack, None], [cuts, None, -sp.eye(len(rhs))]], format="csr")
        obj = np.r_[cost, gap, self.initial] / 1e5
        b = np.r_[np.full(n + 1, 2.), np.ones(n - 1), rhs]
        hi = np.full(len(obj), hp.kHighsInf)
        hi[:m] = 1
        self.tree_slack = slice(m, m + n - 2)
        self.lp = H = hp.Highs()
        for key, val in {"threads": 1, "parallel": "off", "solver": "simplex",
                         "output_flag": False, "time_limit": 3600.0}.items():
            require(H.setOptionValue(key, val))
        require(H.addCols(len(obj), obj, np.zeros(len(obj)), hi, 0, [], [], []))
        require(H.addRows(len(b), b, b, A.nnz, A.indptr, A.indices, A.data))
        report("model", A.shape, A.nnz, "dummy", len(dummy))

    def optimize(self, primal=False):
        H = self.lp
        require(H.setOptionValue("simplex_strategy", 4 if primal else 1))
        H.run()
        if H.getModelStatus() != hp.HighsModelStatus.kOptimal:
            raise ValueError(str(H.getModelStatus()))
        sol = H.getSolution()
        self.dual = np.rint(np.array(sol.row_dual) * 1e5).astype(np.int64)
        values = np.array(sol.col_value)
        self.x = np.r_[values[self.vars], values[self.tree_slack]]
        report("pivots", H.getInfo().simplex_iteration_count, "LP estimate",
               round(self.base / 1e5 + H.getObjectiveValue(), 4),
               "peak MB", peak_mb())

    def local_paths(self, turn):
        # Alternate between the LP merge tree and short edges contracted
        # anew on the current fractional solution. The separator returns
        # node indices in THIS hierarchy only. Persist the actual sets.
        if turn % 2:
            h, slack = regions.topology(self, turn)
        else:
            h, slack = self.h, self.x[self.m:]
        data = forest.req(self.n, h, self.i, self.j, self.x[:self.m], slack)
        data += ("\n".join(f"{x} {y} {z}" for x, y, z in self.p) + "\n").encode()
        widths = [(9, 2, 12), (10, 2, 36), (10, 3, 60), (11, 3, 96),
                  (11, 3, 160), (12, 3, 280), (12, 4, 280), (13, 3, 500)]
        size, repetitions, minimum = widths[min(turn, len(widths) - 1)]
        proc = subprocess.run(
            [self.tmp / "separate", str(size), str(repetitions), "26000", str(minimum)],
            input=data, capture_output=True, check=True,
        )
        labels = {}

        def expand(t):
            if t not in labels:
                stack, group = [t], []
                while stack:
                    v = stack.pop()
                    if v < self.n:
                        group.append(int(v))
                    else:
                        stack.extend(h[v - self.n][:2])
                labels[t] = self.group(sorted(group))
            return labels[t]

        fresh = {}
        for line in proc.stdout.splitlines():
            rhs, m, *values = map(int, line.split())
            if m < 1 or len(values) != 3 * m:
                raise ValueError("Malformed separator output")
            edges = zip(*[iter(values)] * 3, strict=True)
            row = tuple(sorted((*sorted((expand(a), expand(b))), w) for a, b, w in edges))
            if row not in self.seen:
                fresh[row] = rhs
        report("local paths", size, repetitions, "new", len(fresh))
        return [(rhs, row) for row, rhs in fresh.items()]

    def reprice(self, passes):
        for _ in range(passes):
            edges = self.price()
            if not len(edges) or -edges[:, 4].sum() <= 100:
                break
            self.add_columns(edges)
            self.optimize(primal=True)

    def witness(self, tree=False):
        n = self.n
        p = self.prices[:n] - self.dual[:n]
        q = self.dual[2*n:].copy()
        q[:len(self.initial)] += self.initial
        groups, labels, combs, paths = [], {}, [], []

        def name(i):
            if i not in labels:
                labels[i] = len(groups)
                groups.append(list(self.groups[i]))
            return labels[i]

        for w, (mx, edges) in zip(q.tolist(), self.cuts, strict=True):
            if w <= 0:
                continue
            if edges[0][0] != edges[0][1]:
                paths.append([w, mx, [[name(u), name(v), z] for u, v, z in edges]])
            elif tree and len(edges) == 1:
                # Absorb a subtour into vertex prices for the full MST replay.
                p[list(self.groups[edges[0][0]])] -= w
            else:
                combs.append([w, *[list(self.groups[u]) for u, _, _ in edges]])
        return dict(prices_cm=p.tolist(), combs=combs, groups=groups, path_cuts=paths)

    def price(self):
        h = self.h.copy()
        h[:, 2] += self.dual[self.n + 1:2*self.n]
        lines = encode(self.p, self.witness(), h)
        lines.append(str(self.p0 + self.dual[self.n]))
        edges = invoke(self.binary, lines).reshape(-1, 5)
        keys = (edges[:, 0] * (self.n + 1) + edges[:, 1]).tolist()
        missing = np.array([v not in self.keys for v in keys], dtype=bool)
        edges = edges[missing]
        report("pricing", len(edges), "negative mass", -edges[:, 4].sum() / 1e5)
        return edges

    def add_columns(self, edges):
        top, cuts, _, cost = self.columns(edges)
        A = sp.vstack([top, cuts], format="csc")
        m = len(edges)
        i, j = edges[:, :2].T
        self.i, self.j = np.r_[self.i, i], np.r_[self.j, j]
        self.keys.update((i * (self.n + 1) + j).tolist())
        self.vars = np.r_[self.vars, self.lp.getNumCol() + np.arange(m)]
        self.m += m
        self.idx = np.arange(self.m)
        require(self.lp.addCols(m, cost / 1e5, np.zeros(m), np.ones(m), A.nnz,
                                A.indptr, A.indices, A.data))

    def add_cuts(self, rows):
        if not rows:
            return
        bags = Boundaries(self.n, self.groups, self.i, self.j)
        cuts, b = forest.coefficients(rows, bags, self.m)
        A = sp.csr_matrix((cuts.data, self.vars[cuts.indices], cuts.indptr),
                          shape=(len(b), self.lp.getNumCol()))
        require(self.lp.addRows(len(b), b, np.full(len(b), hp.kHighsInf), A.nnz,
                                A.indptr, A.indices, A.data))
        self.cuts.extend(rows)
        self.seen.update(row for _, row in rows)
        report("extra rows", len(b), A.nnz)

    def certify(self):
        doc = self.witness(tree=True)
        lines = encode(self.p, doc)
        lines.append(str(self.m))
        lines.extend(f"{i} {j}" for i, j in zip(self.i.tolist(), self.j.tolist()))
        out = invoke(self.binary, lines, "mst")
        doc.update(tree_edges=out[1:].tolist(), lower_cm=int(out[0]))
        return doc


def solve(args, brand, rows, old_count, gone, tmp, checker):
    blob = revise.canonical(rows)
    points = bound.read_points(blob, brand)
    if args.seed:
        seed = json.loads((args.seed / f"{brand}.json").read_bytes())
        local.verify(checker, blob, brand, seed)
    else:
        seed = initialize(args.data, brand, points, old_count, gone)
    order = initial_path(rows, args.data, brand, args.routes)
    model = Search(tmp, points, seed, order)
    model.optimize()
    if args.rounds:
        model.reprice(3)
    for turn in range(args.rounds):
        if peak_mb() > 1510:
            report("memory threshold reached, proceeding to final pricing")
            break
        with working_folder(tmp):
            cuts = regions.batch(model, turn)
            cuts.extend(model.local_paths(turn))
        if not cuts:
            continue
        model.add_cuts(cuts)
        model.optimize()
        if turn % 2 and turn + 1 < args.rounds:
            model.reprice(2)
    model.reprice(12)
    proof = model.certify()
    proof.update(method=local.METHOD, brand=brand, input_sha256=revise.digest(blob),
                 n=len(points), lower_km=proof["lower_cm"] / 1e5, radius_km=bound.R / 1e5,
                 comb_count=len(proof["combs"]), path_cut_count=len(proof["path_cuts"]))
    if args.seed and proof["lower_cm"] <= seed["lower_cm"]:
        return seed
    return proof
