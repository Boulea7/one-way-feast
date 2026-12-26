"""Independent lower bounds and witness checks for the published Iceland snapshot."""

import csv
import gzip
import heapq
import json
import math
from collections import Counter, defaultdict
from itertools import groupby, pairwise, permutations
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
ROADS = DATA / "iceland-roads"


def length(p, q):
    x, y = map(math.radians, p)
    u, v = map(math.radians, q)
    h = math.hypot(
        math.sin((y - v) / 2), math.sqrt(math.cos(y) * math.cos(v)) * math.sin((x - u) / 2)
    )
    return round(12_742_017_600 * math.asin(h))


def graph(source, near):
    positions, roads, eligible = {}, {}, set()
    for wid, nodes, points, t in source["roads"]:
        kind = t["highway"]
        if (kind == "service" and not near) or t.get("area") == "yes":
            continue
        if t.get("service") in {"driveway", "bus", "emergency_access", "drive-through"}:
            continue
        permission = t.get(
            "motorcar", t.get("motor_vehicle", t.get("vehicle", t.get("access", "yes")))
        )
        if permission not in {"yes", "permissive", "customers", "destination", "designated"}:
            continue
        for n, xy in zip(nodes, points, strict=True):
            assert positions.setdefault(n, xy) == xy
        if not kind.endswith("_link") and kind not in {"trunk", "motorway"}:
            eligible.update(nodes)
        default = "yes" if kind == "motorway" or t.get("junction") == "roundabout" else "no"
        one = t.get("oneway", default)
        directions = {"yes": [nodes], "-1": [nodes[::-1]], "no": [nodes, nodes[::-1]]}
        for row in directions[one]:
            for edge in pairwise(row):
                if edge[0] != edge[1]:
                    assert edge not in roads
                    roads[edge] = wid
    return positions, roads, eligible


def stops(positions, eligible, published, name):
    with (DATA / "stores.csv").open(encoding="utf-8", newline="") as f:
        stores = {
            r["id"]: [float(r["lon"]), float(r["lat"])]
            for r in csv.DictReader(f)
            if r["country"] == "IS" and r["brand"] == "kfc"
        }
    ids = json.loads((DATA / "iceland.json").read_text(encoding="utf-8"))["nodes"]
    assert set(ids) == stores.keys()
    result = {}
    for letter, key in zip("ABCDEFGH", ids, strict=True):
        store = stores[key]
        d, n = min((length(store, positions[node]), node) for node in eligible)
        r = published[letter]
        observed = (r["store"], r[name], r[name + "_node"], r[name + "_mm"])
        assert observed == (store, positions[n], n, d)
        result[letter] = n
    assert len(set(result.values())) == 8
    return result


def predecessors(roads, turns, reversals):
    incoming, rules = defaultdict(list), defaultdict(list)
    for e in roads:
        incoming[e[1]].append(e)
    for _, kind, first, via, last in turns:
        if first and last and via and via[0][0] == "node":
            rules[via[0][1], first].append((kind, last))

    def permitted(e, f):
        if e[0] == f[1] and e[1] not in reversals:
            return False
        for kind, last in rules[e[1], roads[e]]:
            if kind == "no_u_turn" and roads[e] == last and e[0] != f[1]:
                continue
            if kind.startswith("no_") == (roads[f] == last):
                return False
        return True

    return {f: [e for e in incoming[f[0]] if permitted(e, f)] for f in roads}


def check_walk(r, name, snap, positions, roads, cost, pred, turns):
    lookup = defaultdict(list)
    for node, xy in positions.items():
        lookup[tuple(xy)].append(node)
    nodes = []
    assert sorted(r["order"]) == sorted(snap)
    for (a, b), leg in zip(pairwise(r["order"]), r["legs"], strict=True):
        path = []
        for xy in leg["xy"]:
            (node,) = lookup[tuple(xy)]
            path.append(node)
        assert (path[0], path[-1]) == (snap[a], snap[b])
        assert sum(cost[e] for e in pairwise(path)) == leg["mm"]
        nodes.extend(path[:-1])
    nodes.append(path[-1])
    edges = list(pairwise(nodes))
    assert [n for n in nodes if n in snap.values()] == [snap[c] for c in r["order"]]
    assert all(e in pred[f] for e, f in pairwise(edges))
    assert sum(cost[e] for e in edges) == r["mm"]
    counts = Counter(frozenset(e) for e in edges)
    assert len(edges) == r["edges"] and len(counts) == r["unique_edges"]
    assert len(set(nodes)) == r["unique_nodes"]
    extra = sum((n - 1) * length(*(positions[v] for v in e)) for e, n in counts.items())
    assert extra == r["repeat_mm"]
    if name in {"strict", "detour"}:
        assert max(counts.values()) == 1
    if name == "detour":
        assert len(nodes) == len(set(nodes))

    ways = [w for w, _ in groupby(roads[e] for e in edges)]
    for rid, kind, first, via, last in turns:
        if not (first and via and last):
            assert first not in ways and last not in ways
            assert all(n not in (nodes if t == "node" else ways) for t, n in via)
        elif via[0][0] == "way":
            prefix = [first] + [n for _, n in via]
            for i in range(len(prefix), len(ways)):
                if ways[i - len(prefix):i] == prefix:
                    assert (ways[i] == last) == kind.startswith("only_"), rid


def check_cuts(roads, snap, bridges):
    # Remove all three edges together, then inspect each component's full
    # boundary in the original undirected graph.
    assert set(bridges) == set("BDG")
    cuts = {k: frozenset(b["nodes"]) for k, b in bridges.items()}
    adj = defaultdict(set)
    for u, v in roads:
        if frozenset((u, v)) not in cuts.values():
            adj[u].add(v)
            adj[v].add(u)
    seen = set()
    for k, edge in cuts.items():
        inside = {snap[k]}
        todo = list(inside)
        while todo:
            new = adj[todo.pop()] - inside
            inside.update(new)
            todo.extend(new)
        boundary = {frozenset((u, v)) for u, v in roads if (u in inside) != (v in inside)}
        assert boundary == {edge} and len(inside) == bridges[k]["size"]
        assert inside.intersection(snap.values()) == {snap[k]} and inside.isdisjoint(seen)
        seen.update(inside)


def certify(source, published, near):
    positions, roads, eligible = graph(source, near)
    snap = stops(positions, eligible, published["stops"], "near" if near else "street")
    pred = predecessors(roads, source["turns"], set(snap.values()) if near else set())
    cost = {e: length(positions[e[0]], positions[e[1]]) for e in roads}
    routes = published["routes"]
    for name in (["near"] if near else ["baseline", "strict", "detour"]):
        check_walk(routes[name], name, snap, positions, roads, cost, pred, source["turns"])

    # dist[e] excludes the cost of arriving on e. Each seed encodes the
    # remaining cost after reaching the destination of this leg on e.
    incoming = {k: [e for e in roads if e[1] == n] for k, n in snap.items()}
    outgoing = {k: [e for e in roads if e[0] == n] for k, n in snap.items()}

    def reverse(target, tail=None, blocked=()):
        dist = {e: 0 if tail is None else tail.get(e, math.inf) for e in incoming[target]}
        heap = [(d, e) for e, d in dist.items() if d < math.inf]
        heapq.heapify(heap)
        while heap:
            d, f = heapq.heappop(heap)
            if d != dist[f] or f in blocked:
                continue
            value = d + cost[f]
            for e in pred[f]:
                if value < dist.get(e, math.inf):
                    dist[e] = value
                    heapq.heappush(heap, (value, e))
        return dist

    def depart(start, dist, blocked=()):
        return min(cost[e] + dist.get(e, math.inf) for e in outgoing[start] if e not in blocked)

    def joint(order, leg=None, blocked=()):
        tail = None
        for a, b in reversed(list(pairwise(order))):
            ban = blocked if a + b == leg else ()
            tail = reverse(b, tail, ban)
        return depart(order[0], tail, ban)

    matrix = {}
    for b in snap:
        dist = reverse(b)
        for a in snap:
            if a != b:
                matrix[a, b] = depart(a, dist)
    ranked = sorted((sum(matrix[e] for e in pairwise(o)), "".join(o)) for o in permutations(snap))
    assert len(ranked) == 40320
    if near:
        assert ranked[0] == (routes["near"]["mm"], routes["near"]["order"])
        check_cuts(roads, snap, published["bridges"])
        print("near", ranked[0], "cuts B D G verified")
        return

    bounds = [(lb, order, joint(order)) for lb, order in ranked[:3]]
    print("street", bounds, "remaining >=", ranked[3][0])
    assert bounds == [
        (121934129, "FCEHGBDA", 122012434),
        (121969625, "ABDGHECF", 122051592),
        (122073151, "ABDHGECF", 122151456),
    ]
    assert ranked[3][0] == 122678296
    ring = {(14772868, 14587093), (14587093, 14772868)}
    crossing = {e for e in roads if e[1] == 2320785293}
    avoid_edge = [joint("FCEHGBDA", leg, ring) for leg in ("BD", "DA")]
    avoid_node = [joint("ABDGHECF", leg, crossing) for leg in ("HE", "EC")]
    print("avoid edge", avoid_edge, "avoid node", avoid_node)
    assert avoid_edge == [122610029, 122118469]
    assert avoid_node == [122281779, 122560641]
    assert routes["detour"]["order"] == "FCEHGBDA"
    assert routes["baseline"]["mm"] == min(x[2] for x in bounds)
    assert routes["strict"]["mm"] == min(*avoid_edge, bounds[1][2], bounds[2][2])
    assert routes["detour"]["mm"] == min(*avoid_edge, *avoid_node, bounds[2][2])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions to verify the certificates.")
    with gzip.open(ROADS / "osm.json.gz") as f:
        source = json.load(f)
    published = json.loads((ROADS / "routes.json").read_text(encoding="utf-8"))
    certify(source, published, False)
    certify(source, published, True)
