"""Certify free-end paths after withdrawals and additions to the v1.2.0 snapshot."""

import argparse
import csv
import hashlib
import io
import json
import sys
import tempfile
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from solver.bound import audit_local, bound, expanded, local
from tools import audit as geo

BRANDS = ("kfc", "mcd", "both")
FIELDS = ("id", "brand", "lat", "lon")
METHOD = "sphere-cm-24-revised-regions-v1"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read(path, fields=FIELDS):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        header = rows.fieldnames or []
        if not set(fields) <= set(header) or len(set(header)) != len(header):
            raise ValueError(f"Invalid columns in {path}")
        for row in rows:
            if None in row or not all(row[k] and row[k] == row[k].strip() for k in fields):
                raise ValueError(f"Malformed row in {path} at line {rows.line_num}")
            yield {k: row[k] for k in fields}


def inputs(data, changes):
    remove, extra = changes / "remove.csv", changes / "extra.csv"
    if not (remove.is_file() or extra.is_file()):
        raise ValueError("Missing remove.csv and extra.csv")
    seen = set()

    def extend(path):
        for r in read(path):
            if r["id"] in seen or r["brand"] not in BRANDS[:2]:
                raise ValueError(f"Duplicate ID or unknown brand in {path}: {r['id']}")
            seen.add(r["id"])
            yield r

    original = list(extend(data / "stores.csv"))
    additions = list(extend(data / "updates/extra.csv")) + list(extend(data / "records/extra.csv"))
    gone = set()
    if remove.exists():
        for r in read(remove, ["id"]):
            if r["id"] not in seen:
                raise ValueError(f"Missing or repeated withdrawal: {r['id']}")
            seen.remove(r["id"])
            gone.add(r["id"])
    additions = [r for r in additions if r["id"] not in gone]
    if extra.exists():
        additions.extend(extend(extra))
    return original, gone, additions


def canonical(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def maximum(edges):
    """Exact path maximum when an entire atom disappears. At most 13 atoms."""
    ids = sorted({g for u, v, _ in edges for g in (u, v)})
    n = len(ids)
    if not 2 <= n <= 13:
        raise ValueError("Invalid local path size")
    weight = [[0] * n for _ in ids]
    for a, b, w in edges:
        i, j = ids.index(a), ids.index(b)
        weight[i][j] = weight[j][i] = w

    @lru_cache(maxsize=None)
    def best(mask, i):
        if not mask:
            return 0
        return max(
            weight[i][j] + best(mask ^ (1 << j), j)
            for j in range(n) if mask >> j & 1
        )

    result = max(best((1 << n) - 1 - (1 << i), i) for i in range(n))
    best.cache_clear()
    return result


def links(flat):
    return {tuple(sorted(pair)) for pair in zip(*[iter(flat)] * 2, strict=True)}


def project(old, gone):
    """Project valid inequalities and the surviving edges of the old spanning tree."""
    idx = {i: k for k, i in enumerate(v for v in range(old["n"]) if v not in gone)}
    price = [old["prices_cm"][i] for i in idx]

    def keep(group):
        return [idx[i] for i in group if i in idx]

    def subtour(group, q):
        # An omitted boundary term can be replaced by the basic subtour inequality.
        for i in group:
            price[i] -= q

    combs = []
    for q, handle, *teeth in old["combs"]:
        handle = keep(handle)
        h = set(handle)
        good = []
        for tooth in map(keep, teeth):
            if 0 < len(h.intersection(tooth)) < len(tooth):
                good.append(tooth)
            else:
                subtour(tooth, q)
        if good and len(good) % 2 == 0:
            subtour(good.pop(min(range(len(good)), key=lambda j: len(good[j]))), q)
        if len(good) >= 3:
            combs.append([q, handle, *good])
        else:
            for group in [handle, *good]:
                subtour(group, q)

    def peaks(edges):
        result = {}
        for u, v, w in edges:
            for a in (u, v):
                result[a] = max(result.get(a, 0), w)
        return result

    atoms = list(map(keep, old["groups"]))
    labels = {g: j for j, g in enumerate(i for i, s in enumerate(atoms) if s)}
    cuts = []
    for q, mx, edges in old["path_cuts"]:
        left = [[u, v, w] for u, v, w in edges if atoms[u] and atoms[v]]
        if len(left) != len(edges):
            now = peaks(left)
            for g, w in peaks(edges).items():
                subtour(atoms[g], q * (w - now.get(g, 0)))
            if not left:
                continue
            mx = maximum(left)
        cuts.append([q, mx, [[labels[u], labels[v], w] for u, v, w in left]])
    tree = {(idx[u], idx[v]) for u, v in links(old["tree_edges"]) if u in idx and v in idx}
    return dict(prices_cm=price, combs=combs, groups=[atoms[i] for i in labels], path_cuts=cuts), tree


def edge_set(rows, n):
    if not isinstance(rows, list):
        raise ValueError("Expected a list of tree changes")
    result = set()
    for row in rows:
        if not isinstance(row, list) or len(row) != 2 or any(type(i) is not int for i in row):
            raise ValueError("Invalid edge")
        u, v = row
        if not 0 <= u < v < n or (u, v) in result:
            raise ValueError("Out-of-range or repeated edge")
        result.add((u, v))
    return result


def apply_delta(proof, seed, delta):
    price = proof["prices_cm"].copy()
    seen = set()
    for row in delta["price_changes_cm"]:
        if not isinstance(row, list) or len(row) != 2 or any(type(i) is not int for i in row):
            raise ValueError("Invalid price change")
        i, amount = row
        if not 0 <= i < len(price) or i in seen or amount == 0:
            raise ValueError("Invalid price index or value")
        seen.add(i)
        price[i] += amount
    remove = edge_set(delta["remove_edges"], len(price))
    add = edge_set(delta["add_edges"], len(price))
    if not remove <= seed or add & seed:
        raise ValueError("Inconsistent changes to the surviving forest")
    tree = sorted((seed - remove) | add)
    return dict(proof, prices_cm=price, tree_edges=[v for pair in tree for v in pair])


def replay(binary, points, proof, ids, added, supplied=None):
    if not added:
        return local.replay(binary, points, proof), {}
    base, gap, distances = expanded.matrices(binary, points, proof, added)
    if supplied is None:
        credits = expanded.batch_price(binary, gap, distances, tighten=True)
    else:
        if not isinstance(supplied, dict) or supplied.keys() != set(ids):
            raise ValueError("Unexpected allowance IDs")
        credits = [supplied[k] for k in ids]
    if any(type(z) is not int or z < 0 for z in credits):
        raise ValueError("Invalid allowance")
    if expanded.deficits(binary, gap, distances, credits):
        raise ValueError("Uncertified chain of extra stops")
    return base, dict(zip(ids, credits, strict=True))


def certify(data, tables, brand, checker, search=None, saved=None):
    original, drop, extra = tables

    def selected(rows):
        return [r for r in rows if brand == "both" or r["brand"] == brand]

    raw = (data / "bounds/regions" / f"{brand}.json").read_bytes()
    old = json.loads(raw)
    rows = selected(original)
    if (old["input_sha256"] != digest((data / "stores.csv").read_bytes())
            or old["brand"] != brand or old["n"] != len(rows) or old["method"] != local.METHOD):
        raise ValueError("The regional witness and original data differ")
    gone = {i for i, row in enumerate(rows) if row["id"] in drop}
    retained = [r for i, r in enumerate(rows) if i not in gone]
    extra = selected(extra)
    kept_blob, extra_blob = canonical(retained), canonical(extra)
    points = bound.read_points(kept_blob, brand)
    added = bound.read_points(extra_blob, brand) if extra else []
    ids = [r["id"] for r in extra]
    proof, seed = project(old, gone)
    if saved is None:
        delta = search(brand, points, added, retained, old, gone, proof, seed)
    else:
        delta = {k: saved[k] for k in ("price_changes_cm", "remove_edges", "add_edges")}
    witness = apply_delta(proof, seed, delta)
    base, credits = replay(checker, points, witness, ids, added,
                           None if saved is None else saved["credits_cm"])
    amount = sum(credits.values())
    doc = dict(method=METHOD, brand=brand, regions_sha256=digest(raw),
               input_sha256=digest(kept_blob), extra_sha256=digest(extra_blob),
               n=len(points) + len(added), base_cm=base, extra_cm=amount,
               lower_cm=base + amount, credits_cm=credits, **delta)
    if saved is not None and (any(type(saved[k]) is not int for k in
                                 ("n", "base_cm", "extra_cm", "lower_cm")) or saved != doc):
        raise ValueError(f"{brand}: certificate differs from full integer replay")
    return doc, retained + extra


def run(args):
    tables = inputs(args.data, args.changes)
    brands = (args.brand,) if args.brand else BRANDS
    result = {}
    limits = {}
    folder = args.write or args.verify
    if args.write:
        folder.mkdir(parents=True, exist_ok=True)
        if any((folder / f"{b}.json").exists() for b in brands):
            raise FileExistsError("Expected fresh output files")
    with tempfile.TemporaryDirectory() as tmp:
        checker = bound.build(tmp, "check")
        search = None
        if args.write:
            from solver.revised_dual.search import build
            search = build(Path(tmp), args.data, args.neighbors)
        for b in brands:
            path = folder / f"{b}.json"
            saved = json.loads(path.read_bytes()) if args.verify else None
            doc, rows = certify(args.data, tables, b, checker, search, saved)
            low = doc["lower_cm"] * (geo.UNIT // 100000)
            if low <= 0:
                raise ValueError("No positive lower bound")
            result[b] = dict(n=doc["n"], lower_km=geo.km(low))
            if args.routes:
                route = args.routes / f"{b}.csv"
                points = {r["id"]: geo.project((Decimal(r["lat"]), Decimal(r["lon"]))) for r in rows}
                high = audit_local.upper(route, doc["n"], points)
                if high < low:
                    raise ValueError("Inconsistent length bounds")
                result[b].update(route_sha256=digest(route.read_bytes()),
                                 route_ceiling_km=geo.km(high),
                                 gap_ceiling_pct=audit_local.percent(high - low, low))
                limits[b] = low, high
            if args.write:
                with path.open("x", encoding="utf-8") as f:
                    json.dump(doc, f, indent=2, ensure_ascii=False)
                    f.write("\n")
            print(f"{b} verified, lower bound {geo.km(low)} km", file=sys.stderr)
    if len(limits) == 3:
        lo_sum, hi_sum = map(sum, zip(limits["kfc"], limits["mcd"]))
        lo, hi = limits["both"]
        result["optimal_saving_pct"] = [
            audit_local.percent(lo_sum - hi, lo_sum, upward=False),
            audit_local.percent(hi_sum - lo, hi_sum),
        ]
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=ROOT / "data")
    cli.add_argument("--changes", type=Path, required=True)
    cli.add_argument("--routes", type=Path)
    cli.add_argument("--brand", choices=BRANDS)
    cli.add_argument("--neighbors", type=int, default=24, help="0 disables price tuning")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", type=Path)
    group.add_argument("--verify", type=Path)
    print(json.dumps(run(cli.parse_args()), indent=2))
