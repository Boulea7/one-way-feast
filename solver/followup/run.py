"""Apply a further delta to the reviewed routes and certify each resulting open path."""

import argparse
from collections import defaultdict
from decimal import Decimal
from itertools import pairwise
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from solver.bound import audit_local, bound, local
from solver.refine_bound import refine
from solver.revised_dual import revise


def changes(folder, old):
    """Check identities before selecting a brand."""
    remove, extra = folder / "remove.csv", folder / "extra.csv"
    if not (remove.is_file() or extra.is_file()):
        raise ValueError("Expected extra.csv or remove.csv")
    original = {p["id"]: p for p in old}
    gone, new = set(), {}
    for p in revise.read(remove, ["id"]) if remove.exists() else ():
        key = p["id"]
        if key not in original or key in gone:
            raise ValueError(f"Unknown or repeated removal: {key}")
        gone.add(key)
    for p in revise.read(extra) if extra.exists() else ():
        key = p["id"]
        if key in new or (key in original and key not in gone):
            raise ValueError(f"Duplicate ID: {key}")
        if p["brand"] not in revise.BRANDS[:2] or (
                key in original and original[key]["brand"] != p["brand"]):
            raise ValueError(f"Unknown or changed brand: {key}")
        bound.project(p["lat"], p["lon"])
        new[key] = p
    return gone, list(new.values())


def inputs(data, folder):
    tables = revise.inputs(data, data / "revised")
    return tables, *changes(folder, refine.edition(tables, "both")[0])


def edition(inputs, brand):
    """Certificate order: surviving slots of the old certificate, then new records."""
    tables, gone, new = inputs
    old = refine.edition(tables, brand)[0]
    removed = {i for i, p in enumerate(old) if p["id"] in gone}
    rows = [p for i, p in enumerate(old) if i not in removed]
    if not rows:
        raise ValueError(f"No surviving {brand} stops")
    rows.extend(p for p in new if brand == "both" or p["brand"] == brand)
    if len(rows) < 3:
        raise ValueError("Expected at least three stops")
    return rows, old, removed


def initial(data, brand, rows, old, gone):
    from solver.revised_path.run import insert

    old_ids = [r["id"] for r in revise.read(data / "revised" / f"{brand}.csv", ["id"])]
    if len(old_ids) != len(old) or set(old_ids) != {p["id"] for p in old}:
        raise ValueError(f"Invalid old {brand} route")
    n = len(old) - len(gone)
    coords = {p["id"]: (float(p["lat"]), float(p["lon"])) for p in rows}
    kept = {p["id"] for p in rows[:n]}
    anchor = [key for key in old_ids if key in kept]
    return insert(anchor, [p["id"] for p in rows[n:]], coords)


def compile_tools(tmp, verify):
    from solver.revised_path.run import compile_engine

    bound.build(tmp, "check")
    if not verify:
        compile_engine(tmp / "search")
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O3",
                        "-I", ROOT / "solver/bound", ROOT / "solver/refine_bound/price.cpp",
                        "-o", tmp / "price"], check=True)


def project(previous, gone, points):
    """Warm start only. Each new site inherits one survivor's memberships."""
    from scipy.spatial import cKDTree

    doc, edges = revise.project(previous, gone)
    n = len(doc["prices_cm"])
    if n == len(points):
        return doc, edges
    copies = defaultdict(list)
    anchors = cKDTree(points[:n]).query(points[n:], workers=1)[1].tolist()
    for j, i in enumerate(anchors, n):
        copies[i].append(j)
        edges.add((i, j))
        doc["prices_cm"].append(doc["prices_cm"][i])

    def extend(group):
        return group + sorted(j for i in group for j in copies.get(i, ()))

    doc["groups"] = [extend(group) for group in doc["groups"]]
    doc["combs"] = [[q, *(extend(group)[:2048] for group in sets)]
                    for q, *sets in doc["combs"]]
    return doc, edges


def seed_prices(points, doc, kept, pool):
    """Start each added site as a leaf on a reweighted tree of the earlier sites.

    Attach i to u minimizing beta[u], so the new edge costs x + beta[u]
    at effective vertex price x. The tree remains minimal if for every
    other j the edge x + beta[j] is no cheaper than the bottleneck on the
    u-to-j path. Stop decreasing x when one of those constraints binds
    or x reaches the second cheapest possible endpoint price. This is a
    floating-point warm start only. Integer pricing and replay follow.
    """
    if kept < 2 or kept == len(points):
        return
    import numpy as np
    from solver.revised_dual.search import arc, costs, kruskal

    xyz = np.asarray(points) / 1e5
    prices, incidence = costs(doc)
    old_edges = {(a, b) for a, b in pool if b < kept}
    height, _, merges = kruskal(xyz[:kept], prices[:kept], incidence[:kept], old_edges)
    floor = np.partition(prices[:kept], 1)[1]
    parents = []
    for i in range(kept, len(points)):
        beta = arc(xyz[:i] - xyz[i]) + prices[:i]
        for group, correction in incidence[i]:
            beta[[j for j in group if j < i]] += correction
        u = int(beta.argmin())
        # Walk back through other new leaves, then use the old merge tree
        # to find all remaining path maxima in one pass.
        chain = {u: -np.inf}
        a = u
        while a >= kept:
            b, weight = parents[a - kept]
            chain[b] = max(chain[a], weight)
            a = b
        bottleneck = np.empty(i)
        bottleneck[:kept] = np.maximum(height[merges(a)], chain[a])
        for j, (b, weight) in enumerate(parents, kept):
            bottleneck[j] = chain.get(j, max(bottleneck[b], weight))
        x = max((bottleneck - beta).max(), floor)
        delta = round((x - prices[i]) * 1e5)
        doc["prices_cm"][i] += delta
        prices[i] += delta / 1e5
        parents.append((u, prices[i] + beta[u]))
        pool.add((u, i))


def reprice(binary, points, doc, edges):
    """Drive the full-graph MST search directly, without loading the LP solver."""
    lines = [f"{len(points)} {len(doc['combs'])} 0"]
    lines.extend(f"{x} {y} {z}" for x, y, z in points)
    lines.append(bound.integers(doc["prices_cm"]))
    lines.extend(["0 0 0"] * (len(points) - 1))
    bound.append_combs(lines, doc["combs"])
    lines.append(f"{len(doc['groups'])} {len(doc['path_cuts'])}")
    for group in doc["groups"]:
        lines.append(f"{len(group)} {bound.integers(group)}")
    for q, mx, terms in doc["path_cuts"]:
        lines.append(f"{q} {mx} {len(terms)}")
        lines.extend(bound.integers(term) for term in terms)
    lines.append(str(len(edges)))
    lines.extend(f"{i} {j}" for i, j in sorted(edges))
    out = subprocess.run([binary, "mst"], input="\n".join(lines) + "\n", text=True,
                         stdout=subprocess.PIPE, check=True).stdout
    lower, *tree = map(int, out.split())
    return dict(doc, lower_cm=lower, tree_edges=tree)


def generate(folder, tools, brand, rows, old, gone, seed, blob, points, check_prior=False):
    previous = json.loads((folder / "bounds" / f"{brand}.json").read_bytes())
    if (previous["input_sha256"] != revise.digest(revise.canonical(old))
            or previous["brand"] != brand or previous["n"] != len(old)
            or previous["method"] != local.METHOD):
        raise ValueError("Mismatched reviewed certificate")
    if check_prior:
        local.verify(tools / "check", revise.canonical(old), brand, previous)
    doc, edges = project(previous, gone, points)
    indices = {p["id"]: i for i, p in enumerate(rows)}
    edges.update(tuple(sorted(pair)) for pair in pairwise(indices[k] for k in seed))
    kept = len(old) - len(gone)
    # Reconnect the old tree after removals before pricing new leaves.
    if gone:
        survivors = (indices[k] for k in seed if indices[k] < kept)
        edges.update(tuple(sorted(pair)) for pair in pairwise(survivors))
    seed_prices(points, doc, kept, edges)
    doc = reprice(tools / "price", points, doc, edges)
    doc.update(method=local.METHOD, brand=brand, n=len(rows), input_sha256=revise.digest(blob),
               lower_km=doc["lower_cm"] / 1e5, radius_km=bound.R / 1e5,
               comb_count=len(doc["combs"]), path_cut_count=len(doc["path_cuts"]))
    return doc


def rebase(args, tools, brand, rows, seed, blob, points):
    """Reuse a previous follow-up witness even after withdrawals or reordered additions."""
    prior = edition(inputs(args.data, args.basis), brand)[0]
    current = {p["id"]: i for i, p in enumerate(rows)}
    removed = {i for i, p in enumerate(prior)
               if p["id"] not in current or rows[current[p["id"]]] != p}
    retained = [current[p["id"]] for i, p in enumerate(prior) if i not in removed]
    if not retained:
        raise ValueError("Expected at least one unchanged site in the previous delta")
    # Price survivors in the older witness order, followed by additions.
    # Then move all vertex references back to the canonical order before replay.
    permutation = retained + sorted(set(range(len(rows))).difference(retained))
    reordered = [rows[i] for i in permutation]
    proof = generate(args.basis, tools, brand, reordered, prior, removed, seed,
                     revise.canonical(reordered), [points[i] for i in permutation], check_prior=True)

    def mapped(group):
        return sorted(permutation[i] for i in group)

    prices = [0] * len(rows)
    for k, value in zip(permutation, proof["prices_cm"], strict=True):
        prices[k] = value
    proof.update(prices_cm=prices, input_sha256=revise.digest(blob),
                 tree_edges=[permutation[i] for i in proof["tree_edges"]],
                 groups=[mapped(g) for g in proof["groups"]],
                 combs=[[q, *(mapped(g) for g in sets)] for q, *sets in proof["combs"]])
    return proof


def tune(tools, points, doc, n_kept, count):
    """Try a small LP around the additions. Only its integral repricing can win."""
    from solver.revised_dual.search import tune as adjust

    if not count or n_kept == len(points):
        return doc
    pool = revise.links(doc["tree_edges"])
    shifts = adjust(points, [], doc, pool, set(range(n_kept, len(points))), count)
    if not shifts:
        return doc
    prices = doc["prices_cm"].copy()
    for i, delta in shifts:
        prices[i] += delta
    candidate = reprice(tools / "price", points, dict(doc, prices_cm=prices), pool)
    if candidate["lower_cm"] <= doc["lower_cm"]:
        return doc
    candidate["lower_km"] = candidate["lower_cm"] / 1e5
    return candidate


def process(args, tmp, tools, tables, brand):
    from solver.revised_path.run import SCHEDULE, search, verify

    start = monotonic()
    rows, old, gone = edition(tables, brand)
    blob = revise.canonical(rows)
    points = bound.read_points(blob, brand)
    seed = initial(args.data, brand, rows, old, gone)
    by_id = {r["id"]: r for r in rows}
    reading = args.verify or args.summarize
    if reading or args.resume:
        source = args.resume or args.output
        route = source / f"{brand}.csv"
        proof = json.loads((source / f"bounds/{brand}.json").read_bytes())
    else:
        route = search(tmp, tools / "search", brand, by_id, seed, SCHEDULE[:args.steps])
        if args.basis:
            proof = rebase(args, tools, brand, rows, seed, blob, points)
        else:
            proof = generate(args.data / "revised", tools, brand, rows, old, gone, seed, blob, points)
    audit = verify(route, by_id, seed)
    high = int(Decimal(audit["route_interval_km"][1]) * refine.geo.UNIT)
    unit = refine.geo.UNIT // 100000
    if not reading and not args.resume and 100 * high > 101 * proof["lower_cm"] * unit:
        proof = tune(tools, points, proof, len(old) - len(gone), args.tune)
    if not reading and args.polish and (args.brand or 10000 * high > 10099 * proof["lower_cm"] * unit):
        from solver.followup.polish import improve

        if args.resume:
            local.validate(blob, brand, proof, points, local.replay(tools / "check", points, proof))
        index = {p["id"]: i for i, p in enumerate(rows)}
        order = [index[p["id"]] for p in revise.read(route, ["id"])]
        proof = improve(tmp, tools, points, proof, order, args.polish)
    lower = local.replay(tools / "check", points, proof)
    local.validate(blob, brand, proof, points, lower)
    low = lower * unit
    if not 0 < low <= high:
        raise ValueError("Inconsistent length bounds")
    report = dict(n=len(rows), lower_km=refine.geo.km(low), route_sha256=audit["route_sha256"],
                  route_ceiling_km=refine.geo.km(high),
                  gap_ceiling_pct=audit_local.percent(high - low, low))
    if not reading:
        (tmp / f"{brand}.csv").write_bytes(route.read_bytes())
        (tmp / f"bounds/{brand}.json").write_text(json.dumps(proof, separators=(",", ":")) + "\n")
    print(f"{brand} checked in {monotonic()-start:.1f}s, gap <= {report['gap_ceiling_pct']}%",
          file=sys.stderr)
    return report, audit, (low, high)


def run(args):
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[name] = "1"
    tables = inputs(args.data, args.changes)
    brands = (args.brand,) if args.brand else revise.BRANDS
    outputs = []
    if not args.verify:
        if not args.summarize:
            outputs.extend(path for b in brands for path in (f"{b}.csv", f"bounds/{b}.json"))
        if not args.brand:
            outputs.extend(("bounds.json", "audit.jsonl"))
    for name in outputs:
        if (args.output / name).exists():
            raise FileExistsError(args.output / name)

    reports, audits, limits = {}, [], {}
    with tempfile.TemporaryDirectory(prefix="followup-") as folder:
        tmp = Path(folder)
        (tmp / "bounds").mkdir()
        if not args.tools:
            compile_tools(tmp, args.verify or args.summarize)
        for brand in brands:
            reports[brand], audit, limits[brand] = process(args, tmp, args.tools or tmp, tables, brand)
            audits.append({brand: audit})
        if not args.brand:
            lo_sum, hi_sum = map(sum, zip(limits["kfc"], limits["mcd"]))
            lo, hi = limits["both"]
            reports["optimal_saving_pct"] = [
                audit_local.percent(lo_sum - hi, lo_sum, upward=False),
                audit_local.percent(hi_sum - lo, hi_sum),
            ]
            if args.verify:
                found = [json.loads(line) for line in (args.output / "audit.jsonl").read_text().splitlines()]
                if audits != found or reports != json.loads((args.output / "bounds.json").read_bytes()):
                    raise ValueError("Stale audit or bounds summary")
            else:
                (tmp / "audit.jsonl").write_text("".join(json.dumps(entry) + "\n" for entry in audits))
                (tmp / "bounds.json").write_text(json.dumps(reports, indent=2) + "\n")
        for name in outputs:
            destination = args.output / name
            destination.parent.mkdir(exist_ok=True, parents=True)
            with destination.open("xb") as out:
                out.write((tmp / name).read_bytes())
    return reports


def parse(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=ROOT / "data")
    cli.add_argument("--changes", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--brand", choices=revise.BRANDS, help="Only a route and its witness, no summaries")
    cli.add_argument("--tools", type=Path, help="Use trusted, precompiled check, search and price tools")
    cli.add_argument("--steps", type=int, choices=(1, 2), default=1)
    cli.add_argument("--tune", type=int, default=4, help="Nearest neighbours per addition for gaps over 1%%, 0 disables")
    cli.add_argument("--polish", type=int, choices=range(0, 13), default=0,
                     help="Extra full LP cut rounds for gaps over 0.99%% or the selected brand")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--basis", type=Path, help="Earlier delta directory with its own bounds/ for a warm start")
    mode.add_argument("--resume", type=Path, help="Use routes and proofs for this exact delta to start --polish")
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--summarize", action="store_true", help="Check all individual results and write both summaries")
    args = cli.parse_args(argv)
    if args.resume and not args.polish:
        cli.error("--resume requires --polish")
    if args.polish and (args.verify or args.summarize):
        cli.error("--polish is a search option")
    if args.summarize and args.brand:
        cli.error("--summarize requires all three routes")
    if not 0 <= args.tune <= 256:
        cli.error("--tune must be between 0 and 256")
    return args


if __name__ == "__main__":
    print(json.dumps(run(parse()), indent=2))
