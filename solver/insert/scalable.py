"""Low-memory exact insertion for geographically dispersed additional stops."""
from math import isqrt

from solver.insert import plan, sparse

UNIT = plan.audit.UNIT


class Range:
    """Cover all left and right endpoints for interior gaps [lo, hi)."""
    __slots__ = ('lo', 'hi', 'bounds', 'removed', 'children')

    def __init__(self, old, removed, lo, hi):
        self.lo, self.hi = lo, hi
        if hi - lo <= 8:
            axes = zip(*(old[i][1] for i in range(lo - 1, hi)))
            self.bounds = tuple((min(axis), max(axis)) for axis in axes)
            self.removed = max(removed[lo:hi])
            self.children = ()
        else:
            mid = (lo + hi) // 2
            a = Range(old, removed, lo, mid)
            b = Range(old, removed, mid, hi)
            self.bounds = tuple((min(x, u), max(y, v))
                                for (x, y), (u, v) in zip(a.bounds, b.bounds))
            self.removed = max(a.removed, b.removed)
            self.children = (a, b)

    def lower(self, point):
        d2 = 0
        for x, (lo, hi) in zip(point, self.bounds):
            if x < lo:
                d2 += (lo - x) ** 2
            elif x > hi:
                d2 += (x - hi) ** 2
        # Both incident chords are at least their distance to the box.
        return max(0, 2 * (isqrt(d2) - 4) - self.removed)


def filter_prices(bounds, prices, pad):
    """Drop vertices that cannot participate in a block priced <= pad."""
    budget = pad + sum(prices[j] for _, j in bounds)
    while bounds:
        keep = [(d, j) for d, j in bounds if d <= budget]
        if len(keep) == len(bounds):
            break
        bounds = keep
        budget = pad + sum(prices[j] for _, j in bounds)
    return [j for _, j in bounds]


class Index:
    def __init__(self, existing, extra):
        self.old = old = list(map(plan.point, existing))
        self.new = list(map(plan.point, extra))
        self.removed = [0] + [plan.distance(a, b, True) for a, b in zip(old, old[1:])] + [0]
        self.root = Range(old, self.removed, 1, len(old)) if len(old) > 1 else None
        self.prices = [self.price(j) for j in range(len(extra))]

    def single(self, i, j):
        q = self.new[j]
        left = plan.distance(self.old[i - 1], q, False) if i else 0
        right = plan.distance(q, self.old[i], False) if i < len(self.old) else 0
        return max(0, left + right - self.removed[i])

    def price(self, j):
        best = min(self.single(0, j), self.single(len(self.old), j))
        xyz = self.new[j][1]

        def visit(node):
            nonlocal best
            if node.children:
                a, b = node.children
                x, y = a.lower(xyz), b.lower(xyz)
                if x > y:
                    x, y, a, b = y, x, b, a
                if x < best:
                    visit(a)
                if y < best:
                    visit(b)
            else:
                for i in range(node.lo, node.hi):
                    best = min(best, self.single(i, j))

        if self.root:
            visit(self.root)
        return best

    def active(self, pad):
        def visit(node, possible):
            sub = filter_prices([(node.lower(self.new[j][1]), j) for j in possible], self.prices, pad)
            if not sub:
                return
            if node.children:
                for child in node.children:
                    yield from visit(child, sub)
            else:
                for i in range(node.lo, node.hi):
                    yield from refine(i, sub)

        def refine(i, possible):
            rough = []
            for j in possible:
                xyz = self.new[j][1]
                d = -self.removed[i]
                if i:
                    d += isqrt(plan.audit.squared(self.old[i - 1][1], xyz)) - 4
                if i < len(self.old):
                    d += isqrt(plan.audit.squared(self.old[i][1], xyz)) - 4
                rough.append((d, j))
            sub = filter_prices(rough, self.prices, pad)
            keep = filter_prices([(self.single(i, j), j) for j in sub], self.prices, pad)
            if keep:
                yield i, keep

        all_ids = range(len(self.new))
        yield from refine(0, all_ids)
        if self.root:
            yield from visit(self.root, all_ids)
        yield from refine(len(self.old), all_ids)


def pack(gaps, choices, complete):
    """Forget retired vertices after checking mandatory coverage when required."""
    future = 0
    suffix = []
    for i in reversed(gaps):
        here = 0
        for mask, cost, _ in choices[i]:
            if complete or cost < 0:
                here |= mask
        suffix.append((i, here & ~future, future))
        future |= here
    states = {0: [(0, ())]}
    for i, retired, future in reversed(suffix):
        nxt = {}
        for mask, cost, order in [(0, 0, ()), *choices[i]]:
            if not complete and cost >= 0 and mask:
                continue
            for used, histories in states.items():
                cover = used | mask
                if mask & used or (complete and cover & retired != retired):
                    continue
                target = nxt.setdefault(cover & future, [])
                for old_cost, path in histories:
                    trace = path + ((i, order),) if mask and complete else path
                    target.append((old_cost + cost, trace))
                target.sort()
                del target[2 if complete else 1:]
                if len(nxt) > 100000:
                    raise ValueError('packing frontier too wide')
        states = nxt
    return states.get(0, [])


def generate(index, pad):
    candidates = {}
    width = 0
    pairs = {}
    for i, active in index.active(pad):
        if len(active) > 4:
            active = screen_paths(index, i, active, pad, pairs)
        if not active:
            continue
        width = max(width, len(active))
        block = sparse.options(index.old, index.new, i, active, index.removed[i], index.prices, pad)
        if block:
            candidates[i] = block
    return candidates, width


def solve(existing, extra, *, report=None, certificate=None):
    if len(extra) <= 12 and certificate is None:
        return plan.solve(existing, extra)
    if not existing or not extra:
        raise ValueError('certificate mode requires nonempty seed and extra sets')
    index = Index(existing, extra)
    pad = UNIT // 10
    step = [pad] * len(extra)
    for iteration in range(18):
        candidates, width = generate(index, pad)
        components = sparse.components(candidates)
        full = partial = sum(index.prices)
        trace, margins, missing = {}, [], []
        changes = {}
        for mask, gaps in components:
            gaps.sort()
            mandatory = pack(gaps, candidates, True)
            optional = pack(gaps, candidates, False)
            partial += optional[0][0]
            if not mandatory:
                missing.append(mask)
                for j in range(len(extra)):
                    if mask & (1 << j):
                        changes[j] = step[j]
                        step[j] *= 3
                continue
            delta = mandatory[0][0] - optional[0][0]
            if delta > 0:
                for j in range(len(extra)):
                    if mask & (1 << j):
                        changes[j] = delta
            full += mandatory[0][0]
            trace.update(mandatory[0][1])
            if len(mandatory) == 2:
                margins.append(mandatory[1][0] - mandatory[0][0])
        if report is not None:
            report.append(dict(pad=pad, active=width, retained=len(candidates),
                               components=len(components), missing=len(missing),
                               full=full, partial=partial))
        if not missing and sum(map(len, trace.values())) == len(extra) and full < partial + pad:
            other = min([partial + pad] + [full + d for d in margins])
            answer = plan.finish(index.old, index.new, trace, full, other, len(candidates))
            if certificate is not None:
                certificate.update(prices=index.prices.copy(), pad=pad,
                                   moves=[[i, *v] for i, v in sorted(trace.items())])
            return answer
        for j, increment in changes.items():
            index.prices[j] += increment
    raise ValueError('unresolved sparse insertion bound')


def screen_paths(index, gap, active, pad, pairs):
    """Rule out vertices by shortest paths with nonnegative internal costs."""
    prices = index.prices
    row = {}
    left, right = {}, {}
    for j in active:
        q = index.new[j]
        left[j] = 2 * (plan.distance(index.old[gap - 1], q, False) if gap else 0) - prices[j]
        right[j] = 2 * (plan.distance(q, index.old[gap], False) if gap < len(index.old) else 0) - prices[j]
        row[j] = {}
        for l in active:
            if j == l:
                continue
            key = (min(j, l), max(j, l))
            if key not in pairs:
                pairs[key] = 2 * plan.distance(q, index.new[l], False)
            row[j][l] = pairs[key] - prices[j] - prices[l]

    def shortest(seed):
        cost = {j: seed[j] for j in active}
        todo = set(active)
        while todo:
            u = min(todo, key=cost.get)
            todo.remove(u)
            for v in todo:
                alt = cost[u] + max(0, row[u][v])
                if alt < cost[v]:
                    cost[v] = alt
        return cost

    while active:
        x, y = shortest(left), shortest(right)
        # Each negative simple-path edge can occur at most once, and at
        # most two are incident to any vertex. Charge half to each end.
        rebate = 0
        for j in active:
            rebate += sum(sorted(-row[j][l] for l in active if j != l and row[j][l] < 0)[-2:])
        limit = 2 * (index.removed[gap] + pad) + rebate // 2
        keep = [j for j in active if x[j] + y[j] <= limit]
        if len(keep) == len(active):
            break
        active = keep
    return active
