"""Certified sparse insertion via priced gap blocks and disjoint set packing."""
from collections import defaultdict
import math

from .plan import audit, distance, finish, point


def screen(old, new, removed):
    """Lower bounds on the true cost of visiting j in gap i, even inside a block."""
    rows = [[] for _ in removed]
    prices = []
    for b in new:
        chord = [0] + [max(0, math.isqrt(audit.squared(a[1], b[1])) - 4) for a in old] + [0]
        cheap = [chord[i] + chord[i + 1] - w for i, w in enumerate(removed)]

        def exact(i):
            incoming = distance(old[i - 1], b, False) if i else 0
            outgoing = distance(b, old[i], False) if i < len(old) else 0
            return max(0, incoming + outgoing - removed[i])

        # Refine the smallest chord first. Large values only need to remain
        # lower bounds, so exact arc evaluations are local to nearby gaps.
        best = exact(cheap.index(min(cheap)))
        for i, x in enumerate(cheap):
            if x <= best + audit.UNIT:
                x = exact(i)
                best = min(best, x)
            rows[i].append(x)
        prices.append(best)
    return rows, prices


def options(old, new, gap, active, removed, prices, pad):
    """Return up to two cheapest orderings for each competitive subset."""
    m = len(active)
    if m > 12:
        raise ValueError('too many interacting stops for the sparse insertion solver')
    enter = [distance(old[gap - 1], new[j], False) if gap else 0 for j in active]
    leave = [distance(new[j], old[gap], False) if gap < len(old) else 0 for j in active]
    links = [[distance(new[j], new[l], False) for l in active] for j in active]
    states = {}
    out = []
    for mask in range(1, 1 << m):
        members = [j for j in range(m) if mask & (1 << j)]
        full = sum(1 << active[j] for j in members)
        price = sum(prices[active[j]] for j in members)
        closed = []
        for j in members:
            rest = mask ^ (1 << j)
            if not rest:
                best = [(enter[j] - removed, (active[j],))]
            else:
                best = sorted((x + links[l][j], order + (active[j],))
                              for l in members if l != j
                              for x, order in states[rest, l])[:2]
            states[mask, j] = best
            closed.extend((x + leave[j] - price, order) for x, order in best)
        for cost, order in sorted(closed)[:2]:
            if cost <= pad:
                out.append((full, cost, order))
    return out


def blocks(old, new, removed, prices, rows, pad):
    limit = sum(prices) + pad
    candidates = {}
    for i, row in enumerate(rows):
        if min(row) > limit:
            continue
        active = list(range(len(new)))
        while active:
            budget = pad + sum(prices[j] for j in active)
            keep = [j for j in active if row[j] <= budget]
            if len(active) == len(keep):
                break
            active = keep
        if active:
            choices = options(old, new, i, active, removed[i], prices, pad)
            if choices:
                candidates[i] = choices
    return candidates


def components(candidates):
    """Group gaps linked by at least one possible shared stop."""
    groups = []
    for gap, choices in candidates.items():
        union = 0
        for mask, _, _ in choices:
            union |= mask
        group = [gap]
        keep = []
        for other, gaps in groups:
            if other & union:
                union |= other
                group.extend(gaps)
            else:
                keep.append((other, gaps))
        groups = keep + [(union, group)]
    return groups


def pack(mask, gaps, candidates):
    # A state records a set of used new vertices. Skip or fill each gap
    # exactly once; two histories suffice for both optimality and separation.
    dp = {0: [(0, ())]}
    for i in sorted(gaps):
        nxt = {s: v.copy() for s, v in dp.items()}
        for group, delta, order in candidates[i]:
            for used, histories in dp.items():
                if group & used:
                    continue
                best = nxt.setdefault(group | used, [])
                for cost, trace in histories:
                    best.append((cost + delta, trace + ((i, order),)))
                best.sort()
                del best[2:]
            if len(nxt) > 150000:
                raise ValueError('sparse insertion state limit exceeded')
        dp = nxt
    return min(v[0][0] for v in dp.values()), dp.get(mask)


def solve_sparse(existing, extra):
    old, new = list(map(point, existing)), list(map(point, extra))
    if not old or len(old) * len(new) > 10000000:
        raise ValueError('sparse insertion requires an existing path and a bounded input table')
    removed = [0] + [distance(a, b, True) for a, b in zip(old, old[1:])] + [0]
    rows, prices = screen(old, new, removed)
    pad = audit.UNIT // 10
    for _ in range(8):
        candidates = blocks(old, new, removed, prices, rows, pad)
        groups = components(candidates)
        penalty = sum(prices)
        other = penalty + pad
        trace, margins = {}, []
        for mask, gaps in groups:
            partial, complete = pack(mask, gaps, candidates)
            if not complete:
                break
            other += partial
            penalty += complete[0][0]
            trace.update(complete[0][1])
            if len(complete) == 2:
                margins.append(complete[1][0] - complete[0][0])
        else:
            if sum(map(len, trace.values())) == len(new):
                # Any omitted block contributes > pad after subtracting
                # prices. The others can do no better than partial packing.
                if other >= penalty:
                    second = min([other] + [penalty + d for d in margins])
                    result = finish(old, new, trace, penalty, second, len(candidates))
                    if other == penalty and not result['unique_optimum_certified']:
                        pad *= 10
                        continue
                    return result
                pad = max(pad * 2, penalty - other + pad + audit.UNIT // 10)
                continue
        pad *= 10
    raise ValueError('unable to certify sparse insertion with the current bounds')
