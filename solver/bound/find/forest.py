"""A sparse working LP. Only complete-graph replay can certify a result."""

import json
import subprocess
from pathlib import Path

import highspy as hp
import numpy as np
import scipy.sparse as sp

from lp import combrows, load, model, pack, report, support
from prepare import bound


def req(n, h, i, j, x, y):
    q = x > 1e-7
    inp = [f"{n} {sum(q)}"]
    inp.extend(f"{v} {w} {z:.10g}" for (v, w, _), z in zip(h, np.r_[y, 1]))
    inp.extend(f"{a} {b} {z:.10g}" for a, b, z in zip(i[q], j[q], x[q]))
    return ("\n".join(inp) + "\n").encode()


def incidence(n, h, i, j, regions=()):
    """Edge indices crossing each cluster, via symmetric difference."""
    bags = [set() for _ in range(n)]
    for r, (a, b) in enumerate(zip(i.tolist(), j.tolist())):
        if a < n:
            bags[a].add(r)
        if b < n:
            bags[b].add(r)
    for a, b, _ in h:
        bags.append(bags[a] ^ bags[b])
    for group in regions:
        bags.append(set())
        for v in group:
            bags[-1] ^= bags[v]
    return bags


def coefficients(cuts, bags, m):
    """Charge the maxima of both groups, then refund the pair score."""
    rows = []
    cols = []
    vals = []
    rhs = []
    for r, (z, E) in enumerate(cuts):
        M = {}
        P = {}
        for a, b, v in E:
            M[a] = max(M.get(a, 0), v)
            M[b] = max(M.get(b, 0), v)
            P[a, b] = P[b, a] = v
        rhs.append(2 * sum(M.values()) - z)
        row = {}
        for a, w in M.items():
            for edge in bags[a]:
                if edge in row:
                    j, b = row[edge]
                    row[edge] = (j + w - P.get((a, b), 0), b)
                else:
                    row[edge] = (w, a)
        for e, (c, _) in row.items():
            rows.append(r)
            cols.append(e)
            vals.append(c)
    return sp.csr_matrix((np.array(vals, float), (rows, cols)), shape=(len(cuts), m)), np.array(
        rhs, float
    )


class Master:
    def __init__(self, b, alpha=0.25, degree=4, dummy=2.0, base=None, cache="base", max_iter=10000):
        self.b = b
        self.root = Path(cache)
        self.root.mkdir(exist_ok=True)
        d, p, _, h, e = load(b)
        self.d = d
        self.p = p
        self.n = n = d["n"]
        self.nrows = 2 * n + len(d["combs"])
        self.h = h
        e = support(d, e, alpha, degree)
        A, c, lo, hi, rhs, ij = model(d, h, e, dummy=dummy)
        self.i, self.j = ij
        self.m = len(self.i)
        self.idx = np.arange(self.m)
        self.cost = c

        self.origp = np.asarray(d["prices_cm"])
        adj = self.origp.copy()
        for q, *sets in d["combs"]:
            for s in sets:
                adj[s] -= q
        self.p0 = np.partition(adj, 1)[1]
        self.offset = (self.p0 - adj.min()) * 1e-5
        self.hi = H = hp.Highs()
        for key, val in {
            "threads": 1,
            "parallel": "off",
            "solver": "simplex",
            "output_flag": False,
            "simplex_iteration_limit": max_iter,
            "time_limit": 300.0,
        }.items():
            if H.setOptionValue(key, val) != hp.HighsStatus.kOk:
                raise ValueError(key)
        self.hi.addCols(len(c), c, lo, hi, 0, [], [], [])
        self.hi.addRows(len(rhs), rhs, rhs, A.nnz, A.indptr, A.indices, A.data)
        self.bags = incidence(n, h, *ij)
        self.seen = set()
        self.cuts = []
        self.regions = []
        self.region_ids = {}
        self.keys = set((self.i * (n + 1) + self.j).tolist())
        self.added = []
        self.iter = 0
        if base and (self.root / (base + ".basis")).is_file():
            self.restore(base)
        report("model", H.getNumRow(), H.getNumCol(), H.getNumNz(), len(self.keys), len(self.cuts))

    def backup(self, name):
        H = self.hi
        dest = str(self.root / name)
        H.writeBasis(dest + ".basis")
        state = [self.cuts, self.added]
        if self.regions:
            state.append(self.regions)
        Path(dest + ".state").write_text(json.dumps(state))

    def restore(self, name):
        dest = str(self.root / name)
        cuts, added, *extra = json.loads(Path(dest + ".state").read_text())
        if extra:
            for group in extra[0]:
                self.group(tuple(group))
        if added:
            self.addcolumns(np.asarray(added, dtype=np.int64))
        self.addcuts([(z, tuple(tuple(e) for e in E)) for z, E in cuts])
        if self.hi.readBasis(dest + ".basis") != hp.HighsStatus.kOk:
            raise ValueError("incompatible basis")
        report("restored", name)

    def solve(self):
        H = self.hi
        H.run()
        info = H.getInfo()
        report(
            "solve",
            H.getModelStatus(),
            info.simplex_iteration_count,
            "predicted gain",
            round(self.offset + H.getObjectiveValue(), 4),
        )
        if H.getModelStatus() != hp.HighsModelStatus.kOptimal:
            raise ValueError(str(H.getModelStatus()))
        sol = H.getSolution()
        self.dual = np.array(sol.row_dual)
        self.x = np.array(sol.col_value)
        self.iter += 1

    def candidates(self, size, reps, cap, geo=0):
        n = self.n
        h = self.h
        data = req(n, h, self.i, self.j, self.x[self.idx], self.x[self.m : self.m + n - 2])
        if geo:
            data += ("\n".join(" ".join(map(str, z)) for z in self.p) + "\n").encode()
        run = subprocess.run(
            ["./separate", str(size), str(reps), str(cap), str(geo)],
            input=data,
            check=True,
            capture_output=True,
        )
        out = []
        for row in run.stdout.splitlines():
            z, m, *raw = map(int, row.split())
            assert len(raw) == m * 3
            e = tuple(zip(raw[::3], raw[1::3], raw[2::3]))
            if e not in self.seen:
                out.append((z, e))
        report("oracle", size, reps, run.stderr.splitlines()[-1].decode(), "new", len(out))
        return out

    def group(self, g):
        """Register a comb set or a subtour, outside the original hierarchy."""
        if g in self.region_ids:
            return self.region_ids[g]
        idx = len(self.bags)
        self.region_ids[g] = idx
        self.regions.append(g)
        self.bags.append(set())
        for v in g:
            self.bags[-1] ^= self.bags[v]
        return idx

    def addcuts(self, cs):
        if not cs:
            return
        H = self.hi
        coeff, rhs = coefficients(cs, self.bags, len(self.i))
        A = sp.csr_matrix(
            (coeff.data, self.idx[coeff.indices], coeff.indptr), shape=(len(cs), H.getNumCol())
        )
        ok = H.addRows(
            len(rhs), rhs, np.full(len(rhs), hp.kHighsInf), A.nnz, A.indptr, A.indices, A.data
        )
        assert ok == hp.HighsStatus.kOk
        self.cuts.extend(cs)
        self.seen.update(e for _, e in cs)
        report("new cuts", len(rhs), A.nnz)

    def addcolumns(self, e):
        if not len(e):
            return
        n, h, d, H = self.n, self.h, self.d, self.hi
        i, j, dist, lca, gap = e.T
        m = len(i)
        keys = i * (n + 1) + j
        assert all(v not in self.keys for v in keys.tolist())
        self.keys.update(keys.tolist())
        self.added.extend(e.tolist())
        self.idx = np.r_[self.idx, H.getNumCol() + np.arange(m)]
        self.i = np.r_[self.i, i]
        self.j = np.r_[self.j, j]
        self.bags = incidence(n, h, self.i, self.j, self.regions)
        cb, _, q, _ = combrows(n, i, j, d["combs"])
        sub = np.flatnonzero(j < n)
        tree = sp.csr_matrix((np.ones(len(sub)), (lca[sub] - n, sub)), shape=(n - 1, m))
        deg = sp.csr_matrix(
            (np.ones(2 * m), (np.r_[i, j], np.tile(np.arange(m), 2))), shape=(n + 1, m)
        )
        w = d["prices_cm"] + [0]
        heights = np.full(m, self.p0, dtype=np.int64)
        heights[sub] = h[lca[sub] - n, 2]
        c = (dist + np.asarray(w)[i] + np.asarray(w)[j] - cb.T @ q - heights) * 1e-5
        cuts, _ = coefficients(self.cuts, incidence(n, h, i, j, self.regions), m)
        A = sp.vstack([deg, tree, cb, cuts], format="csc")
        if (
            H.addCols(m, c, np.zeros(m), np.ones(m), A.nnz, A.indptr, A.indices, A.data)
            != hp.HighsStatus.kOk
        ):
            raise ValueError("Could not add columns")
        report(
            "new columns",
            m,
            A.nnz,
            "loss",
            round(-sum(gap) * 1e-5, 3),
            "most negative",
            gap.min() * 1e-5,
        )

    def witness(self):
        n = self.n
        d = self.d
        dual = self.dual
        h = self.h.copy()
        h[:, 2] += np.rint(dual[n + 1 : 2 * n] * 1e5).astype(np.int64)
        pd = int(self.p0 + round(dual[n] * 1e5))
        cand = pack(d, dual[: self.nrows])
        q = np.rint(dual[self.nrows :] * 1e5).astype(np.int64)
        terms = [(int(v), z, E) for v, (z, E) in zip(q, self.cuts) if v > 0]
        cand.update(path_cuts=terms, hierarchy=h[:, :2].tolist())
        return cand, h, pd

    def encode(self, tree=False):
        n = self.n
        d, h, pd = self.witness()
        # In the LP only, a row of self-pairs denotes the sum of
        # boundary counts. Re-expand it for the pricing or tree oracle.
        if self.regions:
            ordinary = []
            for q, z, edges in d["path_cuts"]:
                if edges[0][0] != edges[0][1]:
                    ordinary.append((q, z, edges))
                    continue
                sets = [list(self.regions[a - (2 * n - 1)]) for a, _, _ in edges]
                if len(sets) == 1 and tree:
                    # A tree has <= |S|-1 internal edges. Absorb a
                    # subtour price into vertex prices before MST replay.
                    for u in sets[0]:
                        d["prices_cm"][u] -= q
                else:
                    # A single set is used only for reduced costs.
                    d["combs"].append([q, *sets])
            d["path_cuts"] = ordinary
        lines = [f"{n} {len(d['combs'])} {len(d['path_cuts'])}"]
        lines.extend(" ".join(map(str, p)) for p in self.p)
        lines.append(bound.integers(d["prices_cm"]))
        lines.extend(f"{x} {y} {z}" for x, y, z in h)
        bound.append_combs(lines, d["combs"])
        for q, z, E in d["path_cuts"]:
            lines.append(f"{q} {z} {len(E)} " + " ".join(f"{a} {b} {v}" for a, b, v in E))
        if tree:
            lines.append(str(len(self.i)))
            lines.extend(f"{i} {j}" for i, j in zip(self.i.tolist(), self.j.tolist()))
        else:
            lines.append(str(pd))
        return d, ("\n".join(lines) + "\n").encode()

    def price(self):
        _, data = self.encode()
        run = subprocess.run(["./price"], input=data, capture_output=True, check=True)
        if not run.stdout.strip():
            return np.empty((0, 5), int)
        e = np.fromstring(run.stdout, sep=" ", dtype=np.int64).reshape(-1, 5)
        keep = np.asarray(
            [k not in self.keys for k in (e[:, 0] * (self.n + 1) + e[:, 1]).tolist()], bool
        )
        e = e[keep]
        report("pricing", len(e), "nominal", round(-e[:, 4].sum() * 1e-5, 3))
        return e

    def certify(self, name):
        d, data = self.encode(tree=True)
        run = subprocess.run(["./price", "mst"], input=data, capture_output=True, check=False)
        report("tree", run.stderr.decode().strip())
        run.check_returncode()
        w, *tree = map(int, run.stdout.split())
        assert len(tree) == 2 * (self.n - 1)
        d.update(lower_cm=w, lower_km=w / 1e5, tree_edges=tree, method="path-forest-v3")
        path = self.root / (name + ".json")
        path.write_text(json.dumps(d, separators=(",", ":")) + "\n")
        report(
            "candidate",
            name,
            d["lower_km"],
            "gain",
            round(d["lower_km"] - self.d["lower_km"], 4),
            "cuts",
            len(d["path_cuts"]),
            "bytes",
            path.stat().st_size,
        )
        return d


def main():
    import argparse as ap

    P = ap.ArgumentParser()
    P.add_argument("b", nargs="?", default="kfc")
    P.add_argument("--alpha", type=float, default=0.3)
    P.add_argument("--degree", type=int, default=4)
    P.add_argument("--base", default=None)
    P.add_argument("--cache", default="base")
    P.add_argument("--start", type=int, default=0)
    P.add_argument("--rounds", type=int, default=4)
    P.add_argument("--reps", type=int, default=1)
    P.add_argument("--size", type=int, default=8)
    P.add_argument("--geo", type=int, default=0)
    P.add_argument("--cap", type=int, default=2000)
    P.add_argument("--price", type=int, default=1)
    P.add_argument("--report", type=int, default=1)
    args = P.parse_args()
    if args.size and not 5 <= args.size <= 13:
        P.error("window sizes must be between 5 and 13")
    z = Master(args.b, args.alpha, args.degree, base=args.base, cache=args.cache, max_iter=1000000)
    for j in range(args.start, args.rounds + 1):
        z.solve()
        name = f"r{j}"
        z.backup(name)
        if j % args.report == 0 or j == args.rounds:
            z.certify(name)
        if j == args.rounds:
            break
        cs = z.candidates(args.size, args.reps, args.cap, args.geo) if args.size else []
        if j % args.price == 0:
            e = z.price()
            z.addcolumns(e)
        z.addcuts(cs)


if __name__ == "__main__":
    main()
