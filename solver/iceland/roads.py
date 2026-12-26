"""Iceland road witnesses. All lengths are integer millimetres."""

import csv
import gzip
import heapq
import itertools
import json
import math
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "iceland-roads"
LETTERS = "ABCDEFGH"


def mm(a, b):
    x, y = map(math.radians, (a[1], b[1]))
    z = math.radians(a[0] - b[0])
    d = math.sin((x - y) / 2) ** 2 + math.cos(x) * math.cos(y) * math.sin(z / 2) ** 2
    return round(12742017600 * math.asin(math.sqrt(min(1, d))))


def stores():
    with (ROOT / "data/stores.csv").open(encoding="utf-8", newline="") as f:
        rows = {
            r["id"]: (float(r["lon"]), float(r["lat"]))
            for r in csv.DictReader(f)
            if r["brand"] == "kfc" and r["country"] == "IS"
        }
    ids = json.loads((ROOT / "data/iceland.json").read_text())["nodes"]
    assert set(rows) == set(ids) and len(rows) == len(LETTERS)
    return dict(zip(LETTERS, (rows[k] for k in ids)))


def key(u, v):
    return (u, v) if u < v else (v, u)


class Network:
    def __init__(self, source, places, service=False):
        self.service = service
        self.coords, self.way, self.cost = {}, {}, {}
        eligible = set()
        for wid, nodes, points, tags in source["roads"]:
            if tags["highway"] == "service" and not service:
                continue
            access = next(
                (tags[k] for k in ("motorcar", "motor_vehicle", "vehicle", "access") if k in tags),
                "yes",
            )
            if access not in ("yes", "permissive", "customers", "destination", "designated"):
                continue
            if tags.get("area") == "yes" or tags.get("service") in (
                "driveway",
                "bus",
                "emergency_access",
                "drive-through",
            ):
                continue
            one = tags.get(
                "oneway",
                "yes"
                if tags.get("junction") == "roundabout" or tags["highway"] == "motorway"
                else "no",
            )
            assert one in ("yes", "no", "-1")
            for k, p in zip(nodes, points, strict=True):
                assert self.coords.setdefault(k, p) == p
            if tags["highway"] in (
                "residential",
                "unclassified",
                "living_street",
                "secondary",
                "tertiary",
                "primary",
                "service",
            ):
                eligible.update(nodes)
            for a, b in pairwise(nodes):
                if a == b:
                    continue
                d = mm(self.coords[a], self.coords[b])
                for edge in (
                    ((a, b), (b, a)) if one == "no" else ([(b, a)] if one == "-1" else [(a, b)])
                ):
                    assert edge not in self.way, (edge, self.way.get(edge), wid)
                    self.way[edge] = wid
                    self.cost[edge] = d
        self.adj = defaultdict(list)
        for a, b in sorted(self.way):
            self.adj[a].append(b)
        self.snap = {
            l: min((mm(p, self.coords[k]), k) for k in eligible)[1] for l, p in places.items()
        }
        self.turns = defaultdict(list)
        self.via_ways = []
        self.incomplete = []
        self.incomplete_nodes = set()
        self.incomplete_ways = set()
        for rid, kind, start, via, end in source["turns"]:
            if not (start and via and end):
                self.incomplete.append(rid)
                self.incomplete_nodes.update(k for t, k in via if t == "node")
                self.incomplete_ways.update(k for k in (start, end) if k is not None)
            elif via[0][0] == "node":
                self.turns[via[0][1], start].append((kind, end))
            else:
                self.via_ways.append((rid, kind, [start] + [k for t, k in via], end))
        self.next = {
            (a, b): [(b, c) for c in self.adj[b] if self.legal(a, b, c)] for a, b in self.way
        }

    def legal(self, a, b, c):
        if a == c and not (self.service and b in self.snap.values()):
            return False
        start, end = self.way[a, b], self.way[b, c]
        for kind, to in self.turns.get((b, start), ()):
            match = end == to
            if kind == "no_u_turn" and start == to:
                match = match and a == c
            if match != kind.startswith("only_"):
                return False
        return True

    def search(self, i, target=None, bans=frozenset()):
        """Dijkstra on directed edges, so each transition knows the incoming road."""
        start = self.snap[i]
        goals = {self.snap[target]} if target else set(self.snap.values()) - {start}
        dist, prev, paths = {}, {}, {}
        queue = []
        for b in self.adj[start]:
            e = start, b
            if ("start", b) in bans or key(*e) in bans or ("arc", e) in bans:
                continue
            dist[e] = self.cost[e]
            prev[e] = None
            heapq.heappush(queue, (dist[e], e))
        while queue and goals:
            d, e = heapq.heappop(queue)
            if d != dist[e]:
                continue
            a, b = e
            if b in goals and ("end", a) not in bans:
                goals.remove(b)
                rev = [b]
                ptr = e
                while ptr:
                    rev.append(ptr[0])
                    ptr = prev[ptr]
                paths[b] = d, rev[::-1]
            for h in self.next[e]:
                if bans and (key(*h) in bans or ("arc", h) in bans):
                    continue
                nd = d + self.cost[h]
                if nd < dist.get(h, math.inf):
                    dist[h], prev[h] = nd, e
                    heapq.heappush(queue, (nd, h))
        return paths


def conflict(g, paths, strict):
    for k, (p, q) in enumerate(pairwise(paths)):
        if not g.legal(p[-2], p[-1], q[1]):
            return [(k, ("end", p[-2])), (k + 1, ("start", q[1]))]
    if strict:
        used = {}
        for k, p in enumerate(paths):
            for a, b in pairwise(p):
                h = key(a, b)
                if h in used:
                    previous, edge = used[h]
                    if previous == k:
                        if edge == (a, b):
                            raise ValueError("Dijkstra repeated a directed edge")
                        return [(k, ("arc", edge)), (k, ("arc", (a, b)))]
                    return [(previous, h), (k, h)]
                used[h] = k, (a, b)
    if strict == "nodes":
        arrivals = {paths[0][0]: None}
        for k, p in enumerate(paths):
            for a, b in pairwise(p):
                ban = k, ("arc", (a, b))
                if b in arrivals:
                    return [v for v in (arrivals[b], ban) if v is not None]
                arrivals[b] = ban


def solver(g):
    initial = {i: g.search(i) for i in LETTERS}

    @lru_cache(None)
    def leg(i, j, bans=frozenset()):
        paths = g.search(i, j, bans) if bans else initial[i]
        return paths.get(g.snap[j], (math.inf, None))

    orders = sorted(
        (sum(leg(i, j)[0] for i, j in pairwise(o)), "".join(o))
        for o in itertools.permutations(LETTERS)
    )

    def solve(strict, order=None):
        return branch(g, leg, orders, strict, order)

    return solve


def branch(g, leg, orders, strict, order):
    """Best-first conflict splitting across orders. Each entry is a lower bound."""
    queue = [
        (d, n, o, (frozenset(),) * 7)
        for n, (d, o) in enumerate(orders)
        if d < math.inf and (order is None or order == o)
    ]
    serial = itertools.count(len(orders))
    while queue:
        cost, _, o, blocks = heapq.heappop(queue)
        legs = [leg(i, j, b) for (i, j), b in zip(pairwise(o), blocks)]
        paths = [p for d, p in legs]
        problem = conflict(g, paths, strict)

        if not problem:
            return cost, o, paths
        for k, ban in problem:
            b = blocks[k] | {ban}
            new, _ = leg(o[k], o[k + 1], b)
            if new < math.inf:
                heapq.heappush(
                    queue,
                    (cost + new - legs[k][0], next(serial), o, blocks[:k] + (b,) + blocks[k + 1 :]),
                )
    raise ValueError("No route")


def validate(g, result, strict):
    """Check the complete walk including turns across the seven leg boundaries."""
    cost, order, paths = result
    assert sorted(order) == list(LETTERS)
    for (a, b), p in zip(pairwise(order), paths, strict=True):
        assert (p[0], p[-1]) == (g.snap[a], g.snap[b])
    nodes = [paths[0][0]] + [v for p in paths for v in p[1:]]
    assert [v for v in nodes if v in g.snap.values()] == [g.snap[l] for l in order]
    assert sum(g.cost[e] for e in pairwise(nodes)) == cost
    assert all(g.legal(a, b, c) for a, b, c in zip(nodes, nodes[1:], nodes[2:]))
    # Via-way restrictions were relaxed in the lower bound. Reject any witness
    # that violates one, rather than reporting an unverified optimum.
    ways = [w for w, _ in itertools.groupby(g.way[e] for e in pairwise(nodes))]
    assert g.incomplete_nodes.isdisjoint(nodes) and g.incomplete_ways.isdisjoint(ways)
    for rid, kind, prefix, target in g.via_ways:
        n = len(prefix)
        for i in range(len(ways) - n):
            if ways[i : i + n] == prefix:
                assert (ways[i + n] == target) == kind.startswith("only_"), rid
    used = Counter(key(*e) for e in pairwise(nodes))
    if strict:
        assert len(used) == len(nodes) - 1
    if strict == "nodes":
        assert len(nodes) == len(set(nodes))
    return nodes, used


def line(g, p):
    return {"mm": sum(g.cost[e] for e in pairwise(p)), "xy": [g.coords[k] for k in p]}


def route(g, result, strict=False):
    nodes, used = validate(g, result, strict)
    cost, order, paths = result
    repeated = [g.coords[k] for k, n in Counter(nodes).items() if n > 1]
    extra = sum((n - 1) * mm(g.coords[a], g.coords[b]) for (a, b), n in used.items())
    return {
        "order": order,
        "mm": cost,
        "edges": len(nodes) - 1,
        "unique_edges": len(used),
        "unique_nodes": len(set(nodes)),
        "repeat_nodes": repeated,
        "repeat_mm": extra,
        "legs": [{"from": a, "to": b, **line(g, p)} for (a, b), p in zip(pairwise(order), paths)],
    }


def bridges(g):
    # Small certificates: removing each listed edge isolates just one stop.
    adj = defaultdict(set)
    for a, b in g.way:
        adj[a].add(b)
        adj[b].add(a)
    cuts = {
        "B": (2343339889, 7211938182),
        "D": (2300034610, 6279285737),
        "G": (1246473865, 290773668),
    }
    taken = set()
    output = {}
    for l, (a, b) in cuts.items():
        assert b in adj[a]
        inside = {g.snap[l]}
        queue = list(inside)
        for u in queue:
            for v in adj[u]:
                if v not in inside and key(u, v) != key(a, b):
                    inside.add(v)
                    queue.append(v)
        assert b in inside and a not in inside and inside.isdisjoint(taken)
        assert inside.intersection(g.snap.values()) == {g.snap[l]}
        taken.update(inside)
        output[l] = {
            "nodes": [a, b],
            "xy": [g.coords[a], g.coords[b]],
            "way": g.way.get((a, b), g.way.get((b, a))),
            "size": len(inside),
            "links": [
                [g.coords[u], g.coords[v]]
                for u in sorted(inside)
                for v in sorted(adj[u])
                if v in inside and u < v
            ],
        }
    return output


def focus(g, source, baseline, detour):
    # Highlight the part ridden twice plus the exact divergence and reunion.
    assert baseline[1] == detour[1] and baseline[2][:-1] == detour[2][:-1]
    p, q = baseline[2][-1], detour[2][-1]
    start = next(i for i, (a, b) in enumerate(zip(p, q)) if a != b) - 1
    tail = next(i for i, (a, b) in enumerate(zip(reversed(p), reversed(q))) if a != b)
    shared = set(pairwise(p)) & set(pairwise(baseline[2][-2]))
    repeated = [(a, b) for a, b in pairwise(p) if (a, b) in shared]
    arc = [repeated[0][0]] + [b for a, b in repeated]
    assert list(pairwise(arc)) == repeated
    way = g.way[repeated[0]]
    assert all(g.way[e] == way for e in repeated)
    ring = next(pts for wid, _, pts, _ in source["roads"] if wid == way)
    return {
        "way": way,
        "ring": ring,
        "repeated": line(g, arc),
        "original": line(g, p[start : len(p) - tail + 1]),
        "bypass": line(g, q[start : len(q) - tail + 1]),
    }


def build(source):
    places = stores()
    g = Network(source, places)
    solve = solver(g)
    baseline = solve(False)
    strict = solve(True)
    detour = solve("nodes")
    assert solve(True, baseline[1]) == detour
    near = Network(source, places, service=True)
    nearby = solver(near)(False)
    out = {
        "attribution": source["attribution"],
        "roads_utc": source["roads_utc"],
        "turns_utc": source["turns_utc"],
        "stops": {},
        "routes": {
            "baseline": route(g, baseline),
            "strict": route(g, strict, True),
            "detour": route(g, detour, "nodes"),
            "near": route(near, nearby),
        },
        "focus": focus(g, source, baseline, detour),
        "bridges": bridges(near),
    }
    for l, p in places.items():
        stop = {"store": list(p)}
        for name, network in [("street", g), ("near", near)]:
            k = network.snap[l]
            stop[name + "_node"] = k
            stop[name] = network.coords[k]
            stop[name + "_mm"] = mm(p, network.coords[k])
        out["stops"][l] = stop
    return out


def read_source():
    return json.loads(gzip.decompress((DATA / "osm.json.gz").read_bytes()))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate routes.json")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Replay requires Python assertions.")
    output = build(read_source())
    for name, r in output["routes"].items():
        print(name, r["order"], r["mm"], r["edges"], r["unique_edges"], r["unique_nodes"])
    target = DATA / "routes.json"
    payload = json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.write:
        target.write_text(payload, encoding="utf-8")
    elif target.read_text(encoding="utf-8") != payload:
        raise SystemExit("Road replay differs from the checked-in result")
