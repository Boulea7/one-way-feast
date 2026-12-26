"""Check disputed anchors and measure fixed-order shortcuts. Standard library only."""
import argparse
import csv
import gzip
import json
import math
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
EDITIONS = {"film": "routes", "plus": "updates", "control": "records/control", "record": "records"}


def rows(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def check_sources(points, online):
    conflict, = [p for p in points if not p.get("osm")]
    pair = {r["id"]: r for r in rows(DATA / "stores.csv")
            if r["id"] in {conflict["id"], "m-d6609748ed33e"}}
    q, m = pair[conflict["id"]], pair["m-d6609748ed33e"]
    if (q["country"], q["city"], q["address"], m["country"], m["address"]) != (
            "CN", "Macau", conflict["tag"], "MO", "外港客運碼頭3樓3006號舖"):
        raise ValueError("Macao terminal address changed")
    def radians(r):
        return (math.radians(float(r["lat"])), math.radians(float(r["lon"])))
    print(f'青海与澳门两条记录相距 {distance(radians(q), radians(m)):,.3f} km')
    points = [p for p in points if p.get("osm")]
    nodes = {"node/" + p["osm"]: p["id"] for p in points}
    anchors = {r["source_id"]: r["id"] for r in rows(DATA / "lineage.csv.gz")
               if r["source"] == "osm" and r["disposition"] == "anchor" and r["source_id"] in nodes}
    if anchors != nodes or len(nodes) != len(points):
        raise ValueError("OSM anchor mismatch")
    dates = {r["source_id"]: r["updated"] for r in rows(DATA / "inputs/world.csv.gz")
             if r["source"] == "osm" and r["source_id"] in nodes}
    for p in points:
        node = "node/" + p["osm"]
        day = dates[node]
        if online:
            url = f"https://api.openstreetmap.org/api/0.6/{node}/history.json"
            request = Request(url, headers={"User-Agent": "one-way-feast/1.0 (github.com/boulea7/one-way-feast)"})
            with urlopen(request, timeout=20) as response:
                history = json.load(response)["elements"]
            match = [v for v in history if v["timestamp"][:10] == day
                     and v.get("tags", {}).get("name:en") == p["tag"]]
            if not match:
                raise ValueError(f"{node} {day} name:en mismatch")
        print(p["city"], node, day, p["tag"], "已核原名" if online else "离线核对编号与日期")


def distance(p, q):
    a, b = p
    c, d = q
    h = math.sin((a-c)/2)**2 + math.cos(a)*math.cos(c)*math.sin((b-d)/2)**2
    return 2 * 6371.0088 * math.asin(math.sqrt(min(1, h)))


def report(path, coords, points):
    route = list(rows(path))
    ids = [r["id"] for r in route]
    index = {key: i for i, key in enumerate(ids)}
    if len(index) != len(ids) or any(int(r["seq"]) != i for i, r in enumerate(route, 1)):
        raise ValueError(f"{path} invalid sequence")
    xy = [coords[key] for key in ids]
    legs = [distance(a, b) for a, b in zip(xy, xy[1:])]
    total = math.fsum(legs)
    if abs(total - float(route[-1]["total_km"])) > 0.00001:
        raise ValueError(f"{path} mileage mismatch")

    def shortcut(i):
        if i == 0 or i == len(ids)-1:
            return legs[0 if i == 0 else -1]
        return legs[i-1] + legs[i] - distance(xy[i-1], xy[i+1])

    print(f'{len(ids):,} 站，{total:,.3f} km')
    for p in points:
        i = index[p["id"]]
        print(f'  {p["city"]} 第 {i+1:,} 站，略过少走 {shortcut(i):,.3f} km')
    skip = {p["id"] for p in points}
    kept = [v for k, v in zip(ids, xy) if k not in skip]
    after = math.fsum(distance(a, b) for a, b in zip(kept, kept[1:]))
    print(f'  全部略过余 {len(kept):,} 站，{after:,.3f} km，少走 {total-after:,.3f} km')
    biggest = sorted(range(len(ids)), key=shortcut, reverse=True)[:2]
    print("  单站影响最大两处", *(f"{ids[i]} ({shortcut(i):,.3f} km)" for i in biggest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="核对 OSM 历史版本的英文名称")
    points = json.loads((HERE / "points.json").read_text(encoding="utf-8"))
    check_sources(points, parser.parse_args().online)
    coords = {}
    for filename in ("stores.csv", "updates/extra.csv", "records/extra.csv"):
        for r in rows(DATA / filename):
            coords[r["id"]] = (math.radians(float(r["lat"])), math.radians(float(r["lon"])))
    for edition, folder in EDITIONS.items():
        for route in ("kfc", "mcd", "both"):
            print(edition, route, end="  ")
            report(DATA / folder / f"{route}.csv", coords,
                   [p for p in points if route == "both" or p["id"].startswith(route[0] + "-")])


if __name__ == "__main__":
    main()
