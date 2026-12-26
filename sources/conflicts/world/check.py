"""Verify the original records and shortcuts for the published conflict review."""
import csv
import gzip
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
EXCLUDED = {"CN", "HK", "MO", "TW"}


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="", encoding="utf-8") as stream:
        yield from csv.DictReader(stream)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def coords(r):
    return tuple(math.radians(float(r[k])) for k in ("lat", "lon"))


def distance(a, b):
    lat, lon = a
    y, x = b
    h = math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2
    return 12742.0176 * math.asin(math.sqrt(min(1, h)))


def check_sources(ids, shops):
    def key(r):
        return r["source"], r["source_id"]

    links = {}
    for r in read(DATA / "lineage.csv.gz"):
        if r["id"] in ids:
            require(key(r) not in links, f"duplicate source {key(r)}")
            links[key(r)] = r
    evidence = list(read(HERE / "evidence.csv"))
    expected = {key(r): r for r in evidence}
    require(len(expected) == len(evidence) and expected.keys() == links.keys(), "source set")
    anchors = Counter()
    mall = None
    for r in read(DATA / "inputs/world.csv.gz"):
        if key(r) == ("fsq", "6b19436353b4486f3406445d"):
            mall = r
        if key(r) not in links:
            continue
        link = links[key(r)]
        sid = link["id"]
        shop = shops[sid]
        record = expected.pop(key(r))
        merged = dict(r, id=sid, disposition=link["disposition"])
        require(all(merged[k] == v for k, v in record.items()), f"changed {key(r)}")
        require(r["brand"] == shop["brand"], sid)
        if link["disposition"] == "anchor":
            anchors[sid] += 1
            require(all(r[k] == shop[k] for k in ("lat", "lon")), f"anchor {sid}")
    require(mall and mall["brand"] == "mcd" and "Zenteno 21" in mall["address"], "mall")
    require(distance(coords(mall), coords(shops["k-963698dc5d764"])) < 0.1, "mall distance")
    require(not expected and anchors == Counter(ids), "missing input or anchor")
    print(f"{len(ids)} 站，{len(links)} 条原始记录与归组一致")


def check_route(brand, shops, xy, review, omit):
    path = DATA / "records" / f"{brand}.csv"
    rows = list(read(path))
    ids = [r["id"] for r in rows]
    wanted = {k for k, r in shops.items() if brand in ("both", r["brand"])}
    require(len(ids) == len(wanted) and set(ids) == wanted, f"{brand} coverage")
    legs = [0.0] + [distance(xy[a], xy[b]) for a, b in zip(ids, ids[1:])]
    total = math.fsum(legs)
    require(abs(total - float(rows[-1]["total_km"])) < 1e-5, f"{brand} total")
    large = set()
    for i, (sid, leg) in enumerate(zip(ids, legs)):
        r = rows[i]
        require(int(r["seq"]) == i+1 and abs(float(r["leg_km"])-leg) < 1e-6, sid)
        if shops[sid]["country"] in EXCLUDED:
            continue
        if i == 0 or i == len(ids)-1:
            delta = legs[1] if i == 0 else legs[-1]
        else:
            delta = leg + legs[i+1] - distance(xy[ids[i-1]], xy[ids[i+1]])
        if delta > 1000:
            large.add(sid)
        if sid in review:
            column = "both_km" if brand == "both" else "solo_km"
            require(abs(float(review[sid][column])-delta) <= 0.0005, f"{sid} {column}")
            print(f"{brand} #{i+1} {sid} {review[sid]['decision']} {delta:.3f} km")
    require(large == (set() if brand == "mcd" else {"k-7a6eb6120e41a", "k-cca0f593fa39c"}),
            f"{brand} shortcuts above 1000 km {large}")
    keep = [k for k in ids if k not in omit]
    shorter = math.fsum(distance(xy[a], xy[b]) for a, b in zip(keep, keep[1:]))
    print(f"{brand} 一起略过 {len(ids)-len(keep)} 站，少走 {total-shorter:.6f} km")


def main():
    shops = {}
    for name in ("stores.csv", "updates/extra.csv", "records/extra.csv"):
        for r in read(DATA / name):
            require(r["id"] not in shops, r["id"])
            shops[r["id"]] = r
    require(len(shops) == 66203, "snapshot")
    print("筛查范围", sum(r["country"] not in EXCLUDED for r in shops.values()))
    xy = {k: coords(r) for k, r in shops.items()}
    rows = list(read(HERE / "review.csv"))
    review = {r["id"]: r for r in rows}
    require(len(review) == len(rows) and Counter(r["decision"] for r in rows)
            == {"omit": 5, "hold": 1, "retain": 4}, "review decisions")
    omit = {k for k, r in review.items() if r["decision"] == "omit"}
    ids = set(review)
    for sid, r in review.items():
        shop = shops[sid]
        require(shop["country"] not in EXCLUDED and r["reason"] and r["url"].startswith("https://"), sid)
        require(bool(r["same_as"]) == (sid in omit), sid)
        for other in (r["same_as"], r["compare_id"]):
            if other:
                require(other != sid and other not in omit and
                        all(shops[other][f] == shop[f] for f in ("country", "brand")), sid)
                ids.add(other)
        peer = r["same_as"] or r["compare_id"]
        if peer:
            gap = distance(xy[sid], xy[peer])
            require(abs(gap - float(r["separation_km"])) <= 0.0005, f"{sid} separation")
        else:
            require(not r["separation_km"], sid)
    # INEGI municipal longitude limits, given in degrees and minutes west.
    for sid, west, east in (("k-573ad66bc2af0", 101, 99+28/60),
                            ("k-7057f6ebcdf65", 98+36/60, 98+9/60)):
        peer = review[sid]["same_as"] or review[sid]["compare_id"]
        require(not east <= -float(shops[sid]["lon"]) <= west, sid)
        require(east <= -float(shops[peer]["lon"]) <= west, peer)
    check_sources(ids, shops)
    for brand in ("kfc", "mcd", "both"):
        check_route(brand, shops, xy, review, omit)


if __name__ == "__main__":
    main()
