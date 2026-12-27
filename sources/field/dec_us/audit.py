"""Offline evidence replay. --write regenerates remove.csv here only."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path
from urllib.parse import urlsplit

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"


def read(file):
    with (gzip.open if file.suffix == ".gz" else open)(file, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def point(r):
    return Point(float(r["lon"]), float(r["lat"]))


def metres(a, b):
    u, v, w = map(math.radians, (a.y, b.y, a.x - b.x))
    h = math.sin((u - v) / 2)**2 + math.cos(u) * math.cos(v) * math.sin(w / 2)**2
    return 12742017.6 * math.asin(math.sqrt(h))


def replay():
    base = {r["id"]: r for r in read(DATA / "revised/stops.csv")
            if (r["country"], r["brand"]) == ("US", "mcd")}
    rows = list(read(HERE / "evidence.csv"))
    drop = {r["id"] for r in rows}
    keep = {r["same_as"] for r in rows if r["same_as"]}
    other = {r[key] for r in read(HERE.parent / "dec_duplicates/review.csv") for key in ("id", "same_as")}
    check(len(rows) == len(drop) == 13 and len(keep) == 3 and not drop & keep, "withdrawals")
    check(not (drop | keep) & other and len(base) == 14064, "baseline or duplicate overlap")
    d_store = "m-3537476595a3f"
    selected = drop | keep | {d_store}
    links = {(r["source"], r["source_id"]): r["id"] for r in read(DATA / "lineage.csv.gz")
             if r["id"] in selected}
    inputs = {k: [] for k in selected}
    for r in read(DATA / "inputs/world.csv.gz"):
        key = links.get((r["source"], r["source_id"]))
        if key:
            inputs[key].append(r)
    for k in selected:
        check(any(t["brand"] == "mcd" and point(t) == point(base[k]) for t in inputs[k]), k)
    osm = {r["object"]: r for r in read(HERE / "map.csv")}
    geo = {k: from_wkt(r["wkt"]) for k, r in osm.items()}
    check(len(geo) == 7 and all(p.is_valid for p in geo.values()), "map")
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow("id reason url same_as action review_file second_url".split())
    for r in rows:
        i, j, ref = r["id"], r["same_as"], r["ref"]
        a = base[i]
        check((a["address"], a["city"]) == (r["address"], r["city"]), i)
        check(urlsplit(r["url"]).hostname == "www.mcdonalds.com" and r["note"], i)
        check(all(urlsplit(u).scheme == "https" and urlsplit(u).hostname
                  for u in r["second_url"].split("|")), i)
        note = r["note"]
        if j:
            b = base[j]
            check(r["url"].endswith(f"/{ref}.html"), i)
            if ref == "39681":
                way = "way/1268226560"
                check(links["osm", way] == j and osm[way]["url"].endswith("/39681.html"), j)
                check(geo[way].contains(point(b)) and not geo[way].contains(point(a)), j)
                check(all(any(t["address"].lower().replace(".", "") == "8000 e 56th"
                              for t in inputs[k]) for k in (i, j)), j)
            elif ref == "31969":
                ring = geo["relation/89605"]
                check(a["ref"] == ref and a["address"] == b["address"], i)
                check(ring.contains(point(b)) and not ring.contains(point(a)), j)
                check(links["osm", "node/12472002048"] == j, j)
            elif ref == "31398":
                check(a["ref"] == ref and base[d_store]["ref"] == "31413", i)
                for key, node, gate, gate_name, number in [
                    (j, "node/2792872999", "node/3367681072", "A3", ref),
                    (d_store, "node/4664622614", "node/3708327960", "D20", "31413"),
                ]:
                    check(links["osm", node] == key and osm[node]["url"].endswith(f"/{number}.html"), node)
                    check(osm[gate]["label"] == gate_name and metres(geo[node], geo[gate]) < 55, gate)
                    check(metres(geo[node], point(base[key])) < 45, key)
            else:
                raise ValueError(i)
            note += f"两点相距约 {round(metres(point(a), point(b)))} 米。"
        else:
            check(not ref and "atp" not in a["sources"] and r["url"].endswith(".pdf"), i)
            check(any(t["address"] == a["address"] for t in inputs[i]), i)
            if a["city"] == "Marion":
                check(metres(geo["way/243363760"], point(a)) < 15, i)
        writer.writerow([i, note, r["url"], j, "omit", "sources/field/dec_us/remove.csv", r["second_url"]])
    return out.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    data = replay()
    target = HERE / "remove.csv"
    if parser.parse_args().write:
        target.write_bytes(data)
    check(target.read_bytes() == data, "remove.csv differs")
    print("US McDonald's: 3 duplicate records, 10 former sites. Offline checks passed.")
