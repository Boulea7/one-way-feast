"""Offline tests including a direct check of the published coordinates."""

import gzip
import hashlib
import json
from collections import Counter
from itertools import pairwise

from solver.iceland import roads


def test_replay():
    payload = gzip.decompress((roads.DATA / "osm.json.gz").read_bytes())
    assert (
        hashlib.sha256(payload).hexdigest()
        == "5421444deafb3df3af2c6dbb0138694e8ab439f260ee1af02d1a134960af310a"
    )
    source = json.loads(payload)
    assert (len(source["roads"]), len(source["turns"])) == (7909, 1025)
    output = roads.build(source)
    assert output == json.loads((roads.DATA / "routes.json").read_text(encoding="utf-8"))
    assert {k: (r["order"], r["mm"]) for k, r in output["routes"].items()} == {
        "baseline": ("FCEHGBDA", 122012434),
        "strict": ("ABDGHECF", 122051592),
        "detour": ("FCEHGBDA", 122118469),
        "near": ("FCEHGBDA", 122132889),
    }
    assert {l: b["size"] for l, b in output["bridges"].items()} == {"B": 37, "D": 2, "G": 7}


def test_rendered_paths():
    data = json.loads((roads.DATA / "routes.json").read_text(encoding="utf-8"))
    for name, r in data["routes"].items():
        kind = "near" if name == "near" else "street"
        nodes = []
        for leg, (a, b) in zip(r["legs"], pairwise(r["order"]), strict=True):
            xy = list(map(tuple, leg["xy"]))
            assert (leg["from"], leg["to"]) == (a, b)
            assert xy[0] == tuple(data["stops"][a][kind])
            assert xy[-1] == tuple(data["stops"][b][kind])
            assert sum(roads.mm(x, y) for x, y in pairwise(xy)) == leg["mm"]
            nodes.extend(xy[:-1])
        nodes.append(xy[-1])
        edges = Counter(frozenset(e) for e in pairwise(nodes))
        assert len(edges) == r["unique_edges"]
        assert len(set(nodes)) == r["unique_nodes"]
        assert len(nodes) - 1 == r["edges"]
        assert sum(leg["mm"] for leg in r["legs"]) == r["mm"]
        if name in ("strict", "detour"):
            assert max(edges.values()) == 1
        if name == "detour":
            assert len(set(nodes)) == len(nodes)
        if name == "baseline":
            repeated = list(map(tuple, data["focus"]["repeated"]["xy"]))
            assert {e for e, n in edges.items() if n > 1} == {
                frozenset(e) for e in pairwise(repeated)
            }
            assert all(Counter(pairwise(nodes))[e] == 2 for e in pairwise(repeated))
            assert r["repeat_mm"] == data["focus"]["repeated"]["mm"] == 17676
    f = data["focus"]
    assert f["original"]["xy"][0] == f["bypass"]["xy"][0]
    assert f["original"]["xy"][-1] == f["bypass"]["xy"][-1]
    assert f["bypass"]["mm"] - f["original"]["mm"] == 106035


def test_turns_at_and_between_stops():
    g = roads.Network(roads.read_source(), roads.stores())
    assert len(g.via_ways) == 55
    assert g.incomplete == [9494419, 10281753, 12941038]
    assert not g.legal(1229726429, g.snap["G"], 1229726372)
    assert roads.conflict(g, [[1229726429, g.snap["G"]], [g.snap["G"], 1229726372]], False) == [
        (0, ("end", 1229726429)),
        (1, ("start", 1229726372)),
    ]
    assert g.turns[2913217316, 667923014] == [("no_u_turn", 287754415)]
    assert (14587093, 14772868) not in g.way
    assert g.way[14772868, 14587093] == 178722655
