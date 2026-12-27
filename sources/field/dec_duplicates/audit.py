"""Replay the duplicate decisions against the unchanged 66,415-stop edition."""
import argparse
import csv
import gzip
import io
import math
import re
from pathlib import Path

from pyproj import Transformer
from shapely import Point, from_wkt, transform

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"


def rows(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def distance(a, b):
    u, v, d = map(math.radians, (float(a["lat"]), float(b["lat"]), float(a["lon"])-float(b["lon"])))
    return 12742017.6 * math.asin(math.sqrt(math.sin((u-v)/2)**2 +
                                           math.cos(u)*math.cos(v)*math.sin(d/2)**2))


def normal(text):
    text = text.lower().replace("upper ground floor", "ugf").replace("ground floor", "gf")
    return re.sub("[^a-z0-9]", "", text.replace("gr floor", "gf").replace("gr flr", "gf")
                  .replace("unit no ", "unit ").replace("110 to 112", "110112"))


def check_geometry(row, record):
    project = Transformer.from_crs(4326, f"+proj=aeqd +lat_0={record['lat']} +lon_0={record['lon']} "
                                   "+datum=WGS84 +units=m", always_xy=True)
    g = transform(from_wkt(row["wkt"]), project.transform, interleaved=False)
    assert g.is_valid
    return g.distance(Point(0, 0))


def replay():
    base = {r["id"]: r for r in rows(DATA / "revised/stops.csv")}
    pairs = list(rows(HERE / "matches.csv"))
    drop, keep = [{r[k] for r in pairs} for k in ("id", "same_as")]
    assert len(base) == 66415 and len(drop) == len(pairs) and not drop & keep
    assert len(drop) == len(keep) == 31
    assert sum(base[i]["country"] == "PH" for i in drop) == 30
    for hold in rows(HERE / "hold.csv"):
        assert hold["id"] in base and hold["compare_id"] in base and hold["id"] not in drop
    ph_anchors = {key: normal(r["address"]) for key, r in base.items()
                  if r["country"] == "PH" and r["brand"] == "kfc" and "atp" in r["sources"]}
    links = {(r["source"], r["source_id"]): r["id"] for r in rows(DATA / "lineage.csv.gz")
             if r["id"] in drop | keep}
    raw = {rid: [] for rid in drop | keep}
    for r in rows(DATA / "inputs/world.csv.gz"):
        rid = links.get((r["source"], r["source_id"]))
        if rid:
            raw[rid].append(r)
    geometry = {r["way"]: r for r in rows(HERE / "geometry.csv")}
    result = io.StringIO()
    writer = csv.writer(result, lineterminator="\n")
    writer.writerow("id reason url same_as action review_file second_url".split())
    for item in pairs:
        i, j = item["id"], item["same_as"]
        a, b = base[i], base[j]
        assert (a["brand"], a["country"]) == (b["brand"], b["country"])
        for r in (a, b):
            assert any(all(t[k] == r[k] for k in ("lat", "lon", "brand")) and (t["country"] or t["geo_country"]) == r["country"]
                       for t in raw[r["id"]]), r["id"]
            assert all(key in normal(r["address"]) for key in item["keys"].split()), (r["id"], r["address"])
        if item["label"] == "Manvel":
            g = geometry["1366382935"]
            assert a["brand"] == "mcd" and a["ref"] == "39337"
            assert item["url"].endswith("/39337.html") and g["website"].endswith("/39337.html")
            assert links["osm", "way/1366382935"] == j
            assert check_geometry(g, b) == 0 and check_geometry(g, a) > 290
            assert any(t["address"] == a["address"] for t in raw[j])
        elif item["label"] == "SM Naga":
            g = geometry["901008556"]
            assert normal(a["address"]) == normal(b["address"])
            assert check_geometry(g, b) == 0 and check_geometry(g, a) > 450
        else:
            assert (a["brand"], a["country"]) == ("kfc", "PH")
            assert "atp" not in a["sources"] and "overture" in a["sources"]
            parts = item["keys"].split()
            hits = {key for key, addr in ph_anchors.items() if all(term in addr for term in parts)}
            assert hits == {j}, (i, hits)
            assert not any(distance(a, base[k]) < 175 for k in ph_anchors if k != j)
            atp = [r for r in raw[j] if r["source"] == "atp"]
            assert len(atp) == 1 and normal(atp[0]["address"]) == normal(b["address"])
            if item["second_url"].startswith("https://www.openstreetmap.org/"):
                assert links["osm", item["second_url"].split(".org/")[1]] == j
        d = distance(a, b)
        writer.writerow([i, item["reason"] + f"两点相距约 {d:.0f} 米。", item["url"], j, "omit",
                         "sources/field/dec_duplicates/review.csv", item["second_url"]])
    return result.getvalue().encode()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    content = replay()
    path = HERE / "review.csv"
    if args.write:
        path.write_bytes(content)
    assert content == path.read_bytes()
    print("OK", len(list(rows(path))), "omissions")
