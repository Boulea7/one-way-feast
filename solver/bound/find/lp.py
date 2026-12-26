"""Laminar tree slacks, edge variables, degree rows and shifted comb prices."""

import json
import time
from pathlib import Path

import highspy as hp
import numpy as np
import scipy.sparse as sp

from prepare import root

start = time.monotonic()


def report(*msg):
    print("t=%5.2f" % (time.monotonic() - start), *msg, flush=True)


def load(b):
    d = json.loads((root / "data/bounds" / (b + ".json")).read_text())
    p = json.loads(Path(b + ".points").read_text())
    hi = np.load(b + ".npz")
    return d, p, hi["tree"], hi["hier"], hi["edges"]


def support(d, edges, alpha=0.5, min_degree=4):
    n = d["n"]
    keep = edges[:, 4] < alpha * 1e5
    counts = np.zeros(n, int)
    for j, (a, b, *_) in enumerate(edges):
        if counts[a] < min_degree or counts[b] < min_degree:
            keep[j] = True
        counts[a] += 1
        counts[b] += 1
    return edges[keep]


def combrows(n, i, j, combs):
    k = len(i)
    m = len(combs)
    adj = sp.csr_matrix(
        (np.ones(k * 2, dtype=np.int32), (np.r_[i, j], np.tile(np.arange(k), 2))), shape=(n + 1, k)
    )
    rows = []
    cols = []
    rhs = []
    adjidx = adj.indices
    adjptr = adj.indptr
    costs = []
    offset = np.zeros(n + 1, np.int64)
    mark = np.zeros(n + 1, bool)
    for row, (q, *sets) in enumerate(combs):
        rhs.append(3 * len(sets) - 2)
        costs.append(q)
        for s in sets:
            offset[s] += q
            ids = np.concatenate([adjidx[adjptr[v] : adjptr[v + 1]] for v in s])
            mark[s] = True
            ids = ids[mark[i[ids]] != mark[j[ids]]]
            mark[s] = False
            rows.extend([row] * len(ids))
            cols.extend(ids.tolist())
    return (
        sp.csr_matrix((np.ones(len(cols), dtype=np.float64), (rows, cols)), shape=(m, k)),
        np.array(rhs),
        np.asarray(costs),
        offset,
    )


def model(d, h, e, dummy=0.5):
    n = d["n"]
    p = np.asarray(d["prices_cm"])
    cm = d["combs"]
    k = len(cm)
    nodep = np.zeros(n + 1, dtype=np.int64)
    nodep[:n] = p
    for q, *sets in cm:
        for s in sets:
            nodep[s] -= q
    p0 = np.partition(nodep[:n], 1)[1]
    select = np.flatnonzero(nodep[:n] <= p0 + dummy * 1e5)
    i = np.r_[e[:, 0], select]
    j = np.r_[e[:, 1], np.full(len(select), n)]
    m = len(i)
    cb, cb_rhs, q, offs = combrows(n, i, j, cm)
    report("comb matrix", cb.shape, "nnz", cb.nnz, "dummy", len(select))
    assert (nodep[:n] == p - offs[:n]).all()
    # Shift objective by reference dual and the laminar tree. Tree slack constraints are
    # x(LCA=v) + y_v - y_left - y_right = 1, with root slack fixed to zero.
    edgecost = np.r_[e[:, 4], nodep[select] - p0]
    v = np.arange(n - 1)
    pa = np.full(2 * n - 1, -1)
    pa[h[:, 0]] = n + v
    pa[h[:, 1]] = n + v
    gap = h[pa[n:-1] - n, 2] - h[:-1, 2]
    assert gap.min() >= 0
    assert (
        np.max(
            np.abs(
                edgecost[: len(e)]
                - (e[:, 2] + p[e[:, 0]] + p[e[:, 1]] - cb[:, : len(e)].T @ q - h[e[:, 3] - n, 2])
            )
        )
        < 1e-3
    )
    deg = sp.csr_matrix((np.ones(2 * m), (np.r_[i, j], np.tile(np.arange(m), 2))), shape=(n + 1, m))
    tree = sp.csr_matrix((np.ones(len(e)), (e[:, 3] - n, np.arange(len(e)))), shape=(n - 1, m))
    slack = sp.eye(n - 1, n - 2, format="csr") - sp.csr_matrix(
        (np.ones(n - 2), (pa[n:-1] - n, np.arange(n - 2))), shape=(n - 1, n - 2)
    )
    A = sp.bmat([[deg, None, None], [tree, slack, None], [cb, None, -sp.eye(k)]], format="csr")
    cost = np.r_[edgecost, gap, q] * 1e-5
    lo = np.zeros(len(cost))
    hi = np.full(len(cost), hp.kHighsInf)
    hi[:m] = 1
    rhs = np.r_[np.full(n + 1, 2), np.ones(n - 1), cb_rhs]
    return A, cost, lo, hi, rhs, (i, j)


def pack(d, dual):
    n = d["n"]
    p = np.asarray(d["prices_cm"]) - np.rint(dual[:n] * 1e5).astype(np.int64)
    q = np.array([x[0] for x in d["combs"]]) + np.rint(dual[2 * n :] * 1e5).astype(np.int64)
    assert len(q) == len(d["combs"])
    print(
        "p shift",
        np.percentile(abs(dual[:n]), [0, 50, 90, 99, 100]),
        "q",
        len(q),
        sum(q > 0),
        sum(q) / 1e5,
    )
    return dict(
        d, prices_cm=p.tolist(), combs=[[int(t), *s[1:]] for t, s in zip(q, d["combs"]) if t > 0]
    )
