"""Check decisions about older Kazakhstan references, independently of additions."""
import argparse
import json
from collections import Counter
from math import radians, cos
from pathlib import Path
import sys

from shapely import Point, Polygon
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from tools.revised_points import master, rows, distance


def local_gap(polygon, pt):
    return scale(polygon, 111195*cos(radians(pt.y)), 111195, origin=pt).distance(pt)


def short_code_center(code):
    # Decode the final three pairs of the ten-character Open Location Code.
    # This audit uses only the 9J3H area around Astana.
    letters = "23456789CFGHJMPQRVWX"
    assert len(code) == 7 and code[4] == "+"
    digits = [letters.index(c) for c in "9J3H" + code.replace("+", "")]
    step = [20, 1, .05, .0025, .000125]
    return {name: origin + sum(x*y for x,y in zip(step, digits[i::2])) + step[-1]/2
            for i, (name,origin) in enumerate([("lat",-90),("lon",-180)])}


def check(cache):
    old = master()
    records = list(rows(HERE / "conflicts.csv"))
    assert Counter(r["decision"] for r in records) == {"hold": 5, "omit": 5}
    assert len({r["id"] for r in records}) == 10
    assert {int(r["branch_id"]) for r in records if r["status"] == "temporary"} == {75,87,101,139}
    ways = json.loads((HERE / "footprints.json").read_text(encoding="utf8"))
    assert ways["osm3s"]["timestamp_osm_base"].startswith("2026-12-26")
    places = {g["id"]: Polygon([(v["lon"],v["lat"]) for v in g["geometry"]])
              for g in ways["elements"]}
    assert len(places) == 7 and all(p.is_valid for p in places.values())
    if cache:
        text = cache.read_text(encoding="utf8").split('"locations":',1)[1]
        registry = {r["id"]: r for r in json.JSONDecoder().raw_decode(text)[0]}
        assert len(registry) == 102

    def point(key):
        row = old[key]
        assert row["country"] == "KZ" and row["brand"] == "kfc"
        return Point(float(row["lon"]), float(row["lat"]))

    for row in records:
        code, key, peer = int(row["branch_id"]), row["id"], row["same_as"]
        pt = point(key)
        if cache:
            r = registry[code]
            assert bool(r["temporarily_closed"]) == (row["status"] == "temporary")
            anchor = dict(lat=r["lat"], lon=r["lng"])
            assert round(1000 * distance(anchor,old[key])) == int(row["branch_m"])
            if peer:
                assert distance(anchor,old[peer]) < distance(anchor,old[key])
        if peer:
            assert old[key]["sources"] == "overture"
            gap = distance(old[key],old[peer])
            assert abs(gap*1000-float(row["peer_m"])) < .051
            assert 0.09 < gap < .17
        area = places.get(int(row["way_id"] or 0))
        if code == 115:
            assert area.contains(point(peer)) and 70 < local_gap(area,pt) < 80
        elif code == 113:
            assert area.contains(point(peer)) and places[339298150].contains(pt)
            assert local_gap(area,pt) > 110
        elif code == 93:
            assert area.contains(pt) and area.contains(point(peer))
        elif code == 81:
            assert area.contains(pt) and local_gap(area,point(peer)) < 4
        elif code == 98:
            assert not peer
            center = short_code_center(old[key]["address"].split()[0])
            assert distance(center,old["k-2a71ce6a5a02b"]) < .01
            assert 2.04 < distance(center,old[key]) < 2.06
        elif code in (87,101):
            assert area.contains(pt) == (key != "k-83357a1c2b7e9")
    print("Kazakhstan • 5 exclusions, 5 retained for review, 7 OSM outlines",
          "registry checked" if cache else "offline")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry",type=Path,help="Local 26 December HTML snapshot")
    check(parser.parse_args().registry)
