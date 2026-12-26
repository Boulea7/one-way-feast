"""Rebuild the distance screen locally. Optional URL inspections never write raw data."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.verify import distance, expect, rows

DATA = ROOT / "data"
LOCATOR = "https://www.mcdonalds.co.id/locations"
BLUE = "https://www.bluebirdgroup.com/outlet-outlet-mcdonalds"


def get(url):
    req = Request(url, headers={"User-Agent": "OneWayFeast/1.0 (https://github.com/Boulea7/one-way-feast)"})
    with urlopen(req, timeout=25) as response:
        return response.read().decode()


def live(wd, matched):
    query = urlencode({"format": "json", "query": (HERE/"brand.rq").read_text().strip()})
    bindings = json.loads(get("https://query.wikidata.org/sparql?" + query))["results"]["bindings"]
    result = {tuple(x.get(k, {}).get("value", "").rsplit("/", 1)[-1] if k in ("item", "brand", "p")
                    else x.get(k, {}).get("value", "") for k in ("item", "brand", "p", "loc", "name"))
              for x in bindings}
    print("WDQS rows", len(result))
    expect(result == {tuple(x.values()) for x in wd}, "WDQS changed")
    data = json.JSONDecoder().raw_decode(get(LOCATOR).split("var geojson = ", 1)[1])[0]
    features = [f for group in data for f in group["features"]]
    hits = {}
    for f in features:
        prop = f["properties"]
        try:
            lon, lat = map(float, f["geometry"]["coordinates"])
        except (TypeError, ValueError):
            continue
        for q, p in matched.items():
            if prop["merchant"] == p["name"] and distance(p, dict(lat=lat, lon=lon)) < .0005:
                gap = distance(p, dict(lat=lat, lon=lon)) * 1000
                hits[q] = str(prop["id"]), f"{gap:.4f}"
    print("Indonesia features", len(features), "name matches within 0.5 m", hits)
    return hits


def xyz(points):
    phi, lam = np.radians([(float(p["lat"]), float(p["lon"])) for p in points]).T
    return np.column_stack([np.cos(phi)*np.cos(lam), np.cos(phi)*np.sin(lam), np.sin(phi)])


def nearest(stores):
    tree = cKDTree(xyz(stores))

    def lookup(p):
        peer = stores[int(tree.query(xyz([p])[0])[1])]
        return peer, distance(peer, p)
    return lookup


def export(name, result, write):
    stream = StringIO()
    out = csv.DictWriter(stream, fieldnames=list(result[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(result)
    raw = stream.getvalue().encode()
    if write:
        (HERE / name).write_bytes(raw)
    expect((HERE / name).read_bytes() == raw, name + " differs")


def main(args):
    wd = list(rows(HERE / "brand.csv"))
    old = [p for f in ("stores.csv", "updates/extra.csv", "records/extra.csv") for p in rows(DATA / f)]
    expect(len(old) == len({p["id"] for p in old}) == 66203, "v1.2.0 baseline")
    lookup = {b: nearest([p for p in old if p["brand"] == b]) for b in ("mcd", "kfc")}
    points = {}
    for r in wd:
        lon, lat = r["loc"].removeprefix("Point(").removesuffix(")").split()
        b = {"Q38076": "mcd", "Q524757": "kfc"}[r["brand"]]
        points[r["item"], b, lat, lon] = dict(qid=r["item"], brand=b, lat=lat, lon=lon, name=r["label"])
    print(len(wd), "rows,", len({k[0] for k in points}), "entities,", len(points), "locations by entity")
    far = {}
    for p in points.values():
        peer, km = lookup[p["brand"]](p)
        if km > 1:
            expect(p["qid"] not in far, "ambiguous item")
            far[p["qid"]] = dict(p, nearest_id=peer["id"], nearest_km=f"{km:.6f}", country=peer["country"])
    facts = {r["qid"]: r for r in rows(HERE / "facts.csv")}
    expect(len(far) == 20 and len(facts) == 10 and facts.keys() <= far.keys(), "screen")
    if args.live:
        expect(live(wd, far) == {q: (r["ref"], r["gap_m"]) for q, r in facts.items()}, "locator changed")
    ids = {v["review_id"] for v in facts.values() if v["review_id"]}
    review = {x["id"]: x for x in rows(DATA/"review.csv.gz") if x["id"] in ids}
    links = {x["id"]: x for x in rows(DATA/"lineage.csv.gz") if x["id"] in ids}
    candidates = [x for x in rows(DATA/"inputs/world.csv.gz") if x["brand"] == "mcd"]
    sources = {x["source_id"]: x for x in candidates if x["source"] == "fsq"}
    selected = []
    for q, p in sorted(far.items(), key=lambda pair: -float(pair[1]["nearest_km"])):
        f = facts.get(q, {})
        ref = f.get("ref", "")
        decision, rid = "hold", f.get("review_id", "")
        row = dict(p)
        source, sid, gap = "wikidata", q, ""
        reason = "unverified"
        note = f.get("note", "印尼官网未检出名称相同且坐标相差不到半米的记录。" if p["country"] == "ID" else "马来西亚点未核实在营及位置。")
        if rid:
            entry, link = review[rid], links[rid]
            source, sid, reason = link["source"], link["source_id"], link["disposition"]
            x = sources[sid]
            expect(source == "fsq" and reason == entry["reason"] and x["country"] == "ID"
                   and distance(entry, x) < 1e-7, rid)
            expect([z["source_id"] for z in candidates if distance(p, z) <= .15] == [sid], q)
            row.update(lat=x["lat"], lon=x["lon"])
            peer, km = lookup["mcd"](row)
            expect(km > 1 and all(distance(row, z) > 1 for z in selected if z["decision"] == "propose"), rid)
            row.update(nearest_id=peer["id"], nearest_km=f"{km:.6f}")
            decision, gap = "propose", f"{1000*distance(row, p):.2f}"
        url = "https://www.wikidata.org/wiki/" + q
        selected.append(dict(decision=decision, review_id=rid or q, **row, city=f.get("city", ""),
                             address=f.get("address", ""), source=source, source_id=sid, note=note,
                             basis="Wikidata、印尼官网及 Bluebird" if ref else "Wikidata",
                             url=LOCATOR if ref else url, secondary_url=BLUE if ref else "", reason=reason,
                             wd_url=url, wd_nearest_km=p["nearest_km"], wd_gap_m=gap, locator_ref=ref, locator_wd_m=f.get("gap_m", "")))
    export("review.csv", selected, args.write)
    print(len(far), "over 1 km,", len(facts), "name matches within 0.5 m,", len(ids), "proposed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--live", action="store_true")
    main(parser.parse_args())
