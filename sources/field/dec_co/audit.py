"""Recheck Colombian KFC identity decisions against the unmodified 66,415-stop register."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path
from urllib.parse import urlsplit

from pyproj import Transformer
from shapely import Point, from_wkt, transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data"
EXTRA = ("id brand lat lon country city address name source source_id url precision reason "
         "basis action flags radius_m review_id review_file second_url").split()
REMOVE = "id reason url same_as action review_file second_url".split()
SOURCE = (HERE / "evidence.csv").relative_to(ROOT).as_posix()


def rows(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def key_by(records, key):
    result = {}
    for row in records:
        assert row[key] not in result, row[key]
        result[row[key]] = row
    return result


def csv_bytes(fields, table):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    return stream.getvalue().encode()


def distance(a, b):
    x, y, z = map(math.radians, (float(a["lat"]), float(b["lat"]), float(a["lon"]) - float(b["lon"])))
    h = math.sin((x-y)/2)**2 + math.cos(x)*math.cos(y)*math.sin(z/2)**2
    return 12742.0176 * math.asin(math.sqrt(h))


def projected(geom, r):
    crs = f"+proj=aeqd +lat_0={r['lat']} +lon_0={r['lon']} +datum=WGS84 +units=m"
    project = Transformer.from_crs(4326, crs, always_xy=True)
    shape = transform(geom, project.transform, interleaved=False)
    assert shape.is_valid
    return shape


def boundary(geom, r):
    shape = projected(geom, r)
    assert shape.contains(Point(0, 0)), r
    return shape.boundary.distance(Point(0, 0))


def lineage(records):
    keys = {(r["source"], r["source_id"]): r for r in rows(DATA / "lineage.csv.gz")
            if r["id"] in records}
    anchors = {}
    evidence = {k: [] for k in records}
    for t in rows(DATA / "inputs/world.csv.gz"):
        link = keys.get((t["source"], t["source_id"]))
        if link is None:
            continue
        rid = link["id"]
        evidence[rid].append(t)
        if float(link["offset_m"]) == 0 and all(t[k] == records[rid][k] for k in ("brand", "lat", "lon")):
            assert rid not in anchors and (t["country"] or t["geo_country"]) == "CO"
            anchors[rid] = t
    assert records.keys() == anchors.keys()
    return anchors, evidence


def crosscheck(stores, evidence, streets, shapes):
    refs = {x["source_id"]: key for key, group in evidence.items() for x in group if x["source"] == "overture"}
    meta = {k: set() for k in evidence}
    for r in rows(ROOT / "sources/overture/upstream.csv.gz"):
        if r["dataset"] == "meta" and r["source_id"] in refs:
            meta[refs[r["source_id"]]].add(r["record_id"])
    for a, b, record in [
        ("k-c4aa9908cec30", "k-aa3e9104f35df", "544796945941373"),
        ("k-ab5b34c62e5d5", "k-2f81ccb5bb50d", "115646579031570"),
        ("k-affaea3b0281c", "k-60b84e5377d9c", "2137058913214812")
    ]:
        assert record in meta[a] & meta[b]
    assert stores["k-c4aa9908cec30"]["address"] == stores["k-aa3e9104f35df"]["address"] == "Carrera 100 20C"
    assert "Unicentro" in stores["k-affaea3b0281c"]["address"]
    assert "12B" in stores["k-60b84e5377d9c"]["address"]
    assert any("Portal del Quindio" in t["address"] for t in evidence["k-d56ad7661f7ed"])
    assert "Local 1" in stores["k-f3cdd798527a4"]["address"]
    assert "Centro Mayor" in stores["k-ab5b34c62e5d5"]["name"]
    assert "Centro Mayor" in stores["k-2f81ccb5bb50d"]["address"]
    for rid, way, limit in [
        ("k-affaea3b0281c", "512957830", 10), ("k-aa3e9104f35df", "1154503115", 15),
        ("k-aa3e9104f35df", "174714047", 15), ("k-c4aa9908cec30", "90903531", 2),
        ("k-d56ad7661f7ed", "300562933", 14), ("k-d56ad7661f7ed", "53183791", 18)
    ]:
        gap = projected(streets[way], stores[rid]).distance(Point(0, 0))
        print(rid, way, f"{gap:.2f} m to road")
        assert gap < limit
    assert 44 < projected(shapes["10577553"], stores["k-f3cdd798527a4"]).distance(Point(0, 0)) < 45
    assert 2 < boundary(shapes["10577553"], stores["k-d56ad7661f7ed"]) < 3


def check():
    baseline = key_by(rows(DATA / "revised/stops.csv"), "id")
    assert len(baseline) == 66415
    stores = {k: r for k, r in baseline.items() if r["country"] == "CO" and r["brand"] == "kfc"}
    cases = key_by(rows(HERE / "evidence.csv"), "id")
    anchors, evidence = lineage({k: stores[k] for k in set(cases) | {"k-aa3e9104f35df", "k-2f81ccb5bb50d", "k-60b84e5377d9c"}})
    shapes = {r["osm_url"].split("/")[-1]: from_wkt(r["wkt"]) for r in rows(HERE / "geometry.csv")}
    assert len(shapes) == 13
    streets = {r["way"]: from_wkt(r["wkt"]) for r in rows(HERE / "streets.csv")}
    crosscheck(stores, evidence, streets, shapes)
    expected = {k: set() for k in shapes}
    for k, row in cases.items():
        if row["osm_number"] in shapes and k != "k-f3cdd798527a4":
            expected[row["osm_number"]].add(k)
    expected["153413633"].add("add-ad86d4c5d4172")
    expected["260857787"].add("k-9ae90251a272b")
    expected["35770790"].update(("k-665e9e7c35a89", "k-6bd70d061ba20"))
    expected["54168221"].update(("k-2f81ccb5bb50d", "k-ab5b34c62e5d5"))
    for number, polygon in shapes.items():
        inside = {k for k, r in stores.items() if polygon.contains(Point(float(r["lon"]), float(r["lat"])))}
        assert expected[number] == inside, (number, inside)
    groups = (
        ("k-d56ad7661f7ed", "k-f3cdd798527a4", 0.107, 0.108),
        ("k-c4aa9908cec30", "k-aa3e9104f35df", 1.52, 1.55),
        ("k-ab5b34c62e5d5", "k-2f81ccb5bb50d", 0.112, 0.113),
        ("k-ac1d7fca82ca3", "k-5d3dc7e4f9805", 0.125, 0.126),
        ("k-c8efa75dbfb72", "add-ad86d4c5d4172", 3.6, 3.8),
        ("k-d0800b23c9b08", "k-9ae90251a272b", 8.2, 8.4),
    )
    for i, j, low, high in groups:
        km = distance(stores[i], stores[j])
        assert low < km < high
        print(i, j, f"{km:.3f} km")
    assert shapes["35584086"].disjoint(shapes["153413633"])
    assert shapes["92975733"].disjoint(shapes["260857787"])
    assert "Premium Plaza" in stores["add-ad86d4c5d4172"]["address"]
    assert "2171" in stores["k-9ae90251a272b"]["address"]
    assert "Loc 371" in anchors["k-ac1d7fca82ca3"]["address"]
    assert "371" in cases["k-5d3dc7e4f9805"]["address"]
    assert "1191" in cases["k-c8efa75dbfb72"]["address"]
    assert "4306" in cases["k-d0800b23c9b08"]["address"]
    for rid, needle in (
        ("k-5d3dc7e4f9805", "Local 3-71"),
        ("k-c8efa75dbfb72", "El Tesoro"),
        ("k-d0800b23c9b08", "43A # 7 Sur - 170"),
        ("k-6f15df171322c", "Bulevar Niza"),
        ("k-ea91cdd2a2092", "Portal De La Sabana"),
        ("k-4aac1f824f124", "KFC Unicentro"),
    ):
        ref = next(x for x in evidence[rid] if x["source"] == "fsq" and needle in x["name"] + x["address"])
        assert distance(stores[rid], ref) < 0.1
        if rid in {"k-5d3dc7e4f9805", "k-c8efa75dbfb72"}:
            boundary(shapes[cases[rid]["osm_number"]], ref)
    extra, remove = [], []
    for rid, decision in cases.items():
        old, raw = stores[rid], anchors[rid]
        if decision["osm_number"] in shapes and rid != "k-f3cdd798527a4":
            gap = boundary(shapes[decision["osm_number"]], old)
            print(decision["action"], rid, decision["branch"], f"{gap:.2f} m inside")
        for field in ("url", "second_url", "corroboration"):
            url = decision[field]
            if field == "corroboration" and not url:
                continue
            assert urlsplit(url).scheme == "https" and urlsplit(url).hostname
        common = {k: decision[k] for k in ("id", "reason", "url", "action", "second_url")}
        common["review_file"] = SOURCE
        remove.append(dict(common, same_as=decision["same_as"]))
        if decision["action"] == "omit":
            assert decision["same_as"] == {
                "k-ac1d7fca82ca3": "k-5d3dc7e4f9805",
                "k-f3cdd798527a4": "k-d56ad7661f7ed",
                "k-c4aa9908cec30": "k-aa3e9104f35df",
                "k-ab5b34c62e5d5": "k-2f81ccb5bb50d",
            }[rid]
            continue
        assert decision["action"] == "edit" and not decision["same_as"]
        assert decision["address"] and decision["address"] != old["address"]
        extra.append(dict(common, brand=old["brand"], lat=old["lat"], lon=old["lon"], country=old["country"],
                          city=old["city"], address=decision["address"], name="KFC · " + decision["branch"],
                          source=raw["source"], source_id=raw["source_id"], precision="poi",
                          basis=decision["basis"], flags="fieldcheck|poi", radius_m="", review_id=""))
    assert len(extra) == 10 and len(remove) == 14
    return {"extra.csv": csv_bytes(EXTRA, extra), "remove.csv": csv_bytes(REMOVE, remove)}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild this folder's two decision tables")
    args = parser.parse_args()
    for filename, content in check().items():
        path = HERE / filename
        if args.write:
            path.write_bytes(content)
        assert path.read_bytes() == content, path
    print("OK: 10 edits, 4 duplicates omitted")
