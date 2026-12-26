"""Use the original proof to certify an extra nonnegative cost for new stops."""

import argparse
import csv
import hashlib
import io
import itertools
import json
import subprocess
import tempfile
from pathlib import Path

try:
    from . import bound, local
except ImportError:
    import bound
    import local


def matrices(binary, points, proof, added):
    m = len(added)
    if not 1 <= m <= 2048:
        raise ValueError("Expected 1 to 2,048 matching extra records")
    lines = local.lines_for(points, proof)
    lines.append(str(m))
    lines.extend(f"{x} {y} {z}" for x, y, z in added)
    proc = subprocess.run(
        [binary, "--margins"],
        input="\n".join(lines) + "\n",
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode:
        raise ValueError("Invalid proof or added coordinates")
    rows = io.StringIO(proc.stdout)
    if int(next(rows)) != m:
        raise ValueError("Wrong matrix size")
    values = [list(map(int, next(rows).split())) for _ in range(2 * m)]
    lower = int(next(rows))
    if any(len(row) != m for row in values) or rows.read():
        raise ValueError("Wrong matrix dimensions")
    return lower, values[:m], values[m:]


def violation(gap, dist, credits):
    # Zero credits can be omitted by the triangle inequality on real arcs.
    # Keep the transformed new-to-new distances in twice-centimetres.
    ids = [j for j, z in enumerate(credits) if z > 0]
    d = [[0] * len(credits) for _ in credits]
    for a in ids:
        for b in ids:
            if a != b:
                w = 2 * dist[a][b] - credits[a] - credits[b]
                if w < 0:
                    return a, b, -w
                d[a][b] = w
    for k in ids:
        row_k = d[k]
        for a in ids:
            if a == k:
                continue
            row = d[a]
            offset = row[k]
            for b in ids:
                proposal = offset + row_k[b]
                if proposal >= row[b]:
                    continue
                row[b] = proposal
    # Endpoint correction accounts for half a credit not charged by the
    # transformed chain at each end. A singleton has a=b and d[a][b]=0.
    for a in ids:
        for b in ids:
            margin = 2 * gap[a][b] + d[a][b] - credits[a] - credits[b]
            if margin < 0:
                return a, b, -margin
    return None


def price(gap, dist):
    credits = [max(0, v[i]) for i, v in enumerate(gap)]
    # Coupons only need to be feasible. Shrinking them until all chain
    # inequalities hold is deterministic and does not assert optimality.
    while True:
        bad = violation(gap, dist, credits)
        if bad is None:
            return credits
        a, b, amount = bad
        j = a if credits[a] > credits[b] else b
        if a == b or credits[a] + credits[b] <= 2 * dist[a][b]:
            amount = (amount + 1) // 2
        credits[j] = max(0, credits[j] - amount)


def direct_conflicts(gap, dist):
    cap = [max(0, row[i]) for i, row in enumerate(gap)]
    conflicts = []
    incident = [0] * len(cap)
    for b, x in enumerate(cap):
        if x == 0:
            continue
        for a in range(b):
            if cap[a] <= 0:
                continue
            # Nonnegative transformed edges, and a chain of exactly two points.
            upper = min(2 * dist[a][b], gap[a][b] + dist[a][b])
            excess = cap[a] + x - upper
            if excess > 0:
                conflicts.append((excess, a, b, upper))
                incident[a] += 1
                incident[b] += 1

    return cap, conflicts, incident


def allocate(cap, conflicts, incident, reverse):
    credits = cap.copy()
    for _, a, b, limit in sorted(conflicts, reverse=reverse):
        x, y = credits[a], credits[b]
        if min(x, y) == 0 or x + y <= limit:
            continue
        if limit < max(x, y):
            # Leaving either point out of the certificate is always valid.
            credits[a if x < y else b] = 0
        else:
            target = a if incident[a] > incident[b] else b
            credits[target] -= x + y - limit
    return credits


def tightened(gap, dist):
    """Keep the best of three feasible allocations, including the original one."""
    cap, conflicts, incident = direct_conflicts(gap, dist)
    best = price(gap, dist)
    for reverse in (False, True):
        credits = allocate(cap, conflicts, incident, reverse)
        while sum(credits) > sum(best):
            bad = violation(gap, dist, credits)
            if bad is None:
                best = credits
                break
            a, b, amount = bad
            # A decrease at an endpoint is also included in the transformed
            # first or final edge, hence a gain of twice the decrease.
            loss = (amount + 1) // 2
            if min(credits[a], credits[b]) < loss:
                credits[a if credits[a] < credits[b] else b] = 0
            else:
                target = a if incident[a] > incident[b] else b
                credits[target] -= loss
    return best


def deficits(binary, gap, dist, credits):
    """All violated endpoint pairs after one exact shortest-path pass."""
    ids = [i for i, value in enumerate(credits) if value > 0]
    if any(credits[i] > gap[i][i] for i in ids):
        raise ValueError("Singleton credit exceeds its margin")
    if len(ids) < 2:
        return []
    # Only transmit the strict lower triangle. The two matrices were
    # constructed symmetrically. Omit zero-credit vertices altogether.
    lines = [str(len(ids))]
    for k, a in enumerate(ids):
        row = [2 * dist[a][b] - credits[a] - credits[b] for b in ids[:k]]
        if row and min(row) < 0:
            raise ValueError("Negative transformed edge")
        lines.append(" ".join(map(str, row)))
    result = subprocess.run(
        [binary, "--closure"],
        input="\n".join(lines) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    fields = io.StringIO(result.stdout)
    bad = []
    for k, a in enumerate(ids[1:], start=1):
        row = list(map(int, next(fields).split()))
        if len(row) != k:
            raise ValueError("Wrong closure width")
        for b, value in zip(ids, row):
            delta = credits[a] + credits[b] - 2 * gap[a][b] - value
            if delta > 0:
                # If both endpoints remain active, reducing either by z
                # also raises every surviving path's length by at least z.
                limit = credits[a] + credits[b] - (delta + 1) // 2
                bad.append((delta, b, a, limit))
    if fields.read():
        raise ValueError("Unexpected closure data")
    return bad


def batch_price(binary, gap, dist, tighten=False):
    """Repair conflicts together. The caller rechecks the selected credits."""
    cap, conflicts, incident = direct_conflicts(gap, dist)
    best = None
    previous = None
    for reverse in (False, True) if tighten else (False,):
        credits = allocate(cap, conflicts, incident, reverse)
        if previous == credits or (best is not None and sum(credits) <= sum(best)):
            continue
        previous = credits
        bad = deficits(binary, gap, dist, credits)
        if bad:
            credits = allocate(credits, bad, incident, reverse)
        if best is None or sum(credits) > sum(best):
            best = credits
    return best


def allowance_cap(gap, dist):
    """Upper bound on the sum of credits, not on the length of an actual route."""
    cap = [max(0, row[i]) for i, row in enumerate(gap)]
    adj = [set() for _ in gap]

    def pair(a, b):
        return min(2 * dist[a][b], gap[a][b] + dist[a][b])

    for a, b in itertools.combinations(range(len(cap)), 2):
        if cap[a] and cap[b] and cap[a] + cap[b] > pair(a, b):
            adj[a].add(b)
            adj[b].add(a)

    unseen = set(range(len(cap)))
    total = 0
    while unseen:
        comp = [unseen.pop()]
        for i in comp:
            for v in adj[i]:
                if v in unseen:
                    unseen.remove(v)
                    comp.append(v)
        # Ignoring all links outside a component can only relax the constraints.
        # A larger component may use the loose sum of singleton bounds.
        if len(comp) > 3:
            total += sum(cap[a] for a in comp)
            continue
        best = max(cap[a] for a in comp)
        for a, b in itertools.combinations(comp, 2):
            best = max(best, min(cap[a] + cap[b], pair(a, b)))
        if len(comp) == 3:
            triple = sum(cap[a] for a in comp)
            for a, b, c in itertools.permutations(comp):
                triple = min(triple, pair(a, b) + cap[c], gap[a][c] + dist[a][b] + dist[b][c])
            best = max(best, triple)
        total += best
    return total


def combine(original, later):
    """Retain every original byte except the duplicate header of the second table."""
    original_header = original.partition(b"\n")[0]
    later_header, separator, body = later.partition(b"\n")
    if original_header != later_header or not original.endswith(b"\n") or not separator:
        raise ValueError("Expected two newline-delimited CSVs with the same header")
    return original + body


def certify(binary, blob, extra, brand, proof, later=None, tighten=False):
    if later is not None:
        extra = combine(extra, later)
    points = bound.read_points(blob, brand)
    added = bound.read_points(extra, brand)

    def ids(data):
        return [
            r["id"]
            for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
            if brand == "both" or r["brand"] == brand
        ]

    original = set(ids(blob))
    new_ids = ids(extra)
    if original.intersection(new_ids):
        raise ValueError("Repeated stop ID")
    lower, gap, dist = matrices(binary, points, proof, added)
    info = local.validate(blob, brand, proof, points, lower)
    tighten = tighten or later is not None
    if len(added) > 256:
        credits = batch_price(binary, gap, dist, tighten)
        failed = bool(deficits(binary, gap, dist, credits))
    else:
        # Preserve byte-for-byte decisions for every previously supported batch.
        credits = tightened(gap, dist) if tighten else price(gap, dist)
        failed = violation(gap, dist, credits) is not None
    if failed or min(credits) < 0:
        raise ValueError("Uncertified insertion allowance")
    result = {
        "brand": brand,
        "input_sha256": info["input_sha256"],
        "extra_sha256": hashlib.sha256(extra).hexdigest(),
        "n": len(points) + len(added),
        "base_cm": lower,
        "extra_cm": sum(credits),
        "lower_cm": lower + sum(credits),
        "credits_cm": dict(zip(new_ids, credits)),
    }

    if tighten:
        ceiling = allowance_cap(gap, dist)
        if ceiling < sum(credits):
            raise ValueError("Inconsistent credit limits")
        result["allowance_cap_cm"] = ceiling
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, default=Path("data/stores.csv"))
    cli.add_argument("--extra", type=Path, default=Path("data/updates/extra.csv"))
    cli.add_argument(
        "--more",
        type=Path,
        action="append",
        help="Append an update CSV and tighten the combined witness. Repeat in order.",
    )
    cli.add_argument(
        "--tighten",
        action="store_true",
        help="Try additional credit allocations and bound their sum",
    )
    cli.add_argument("--verify", type=Path, help="Check a previously computed record by replay")
    cli.add_argument("--brand", required=True, choices=["kfc", "mcd", "both"])
    cli.add_argument("proof", type=Path)
    args = cli.parse_args()
    later = None
    for path in args.more or ():
        raw = path.read_bytes()
        later = raw if later is None else combine(later, raw)
    with tempfile.TemporaryDirectory() as tmp:
        binary = bound.build(tmp, "check")
        result = certify(
            binary,
            args.input.read_bytes(),
            args.extra.read_bytes(),
            args.brand,
            json.loads(args.proof.read_text(encoding="utf-8")),
            later,
            args.tighten,
        )
    if args.verify and result != json.loads(args.verify.read_text(encoding="utf-8")):
        raise ValueError("Recorded certificate differs from replay")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
