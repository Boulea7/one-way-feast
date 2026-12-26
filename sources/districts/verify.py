"""Replay the local landmark and address checks without querying a map service."""
from pathlib import Path
import sys

from pyproj import Proj
from shapely import Point, from_wkt, transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))
from tools.verify import distance, expect, rows


def point(row):
    return Point(float(row["lon"]), float(row["lat"]))


def metres(a, b):
    return f"{1000 * distance(a, b):.3f}"


def main():
    shapes = {}
    for file, count in (("india", 4), ("landmark", 3), ("vn", 6)):
        batch = list(rows(HERE / f"{file}.csv"))
        expect(len(batch) == count, file)
        for r in batch:
            way = int(r["osm_url"].split("/")[-1])
            shape = from_wkt(r["wkt"])
            expect(way not in shapes and shape.is_valid and not shape.is_empty, way)
            shapes[way] = shape

    audit = {r["review_id"]: r for r in rows(DATA / "records/review.csv")}
    additions = {r["id"]: r for r in rows(DATA / "records/extra.csv")}
    selected = {key: additions[r["id"]] for key, r in audit.items()}
    old = {r["id"]: r for f in ("stores.csv", "updates/extra.csv") for r in rows(DATA / f)}
    pairs = {
        "m-f6344a4596402": (194579567, 384551648),
        "m-ff9646f08429d": (510511580, 353760926),
    }
    # Additional context around the previous Vietnamese points, when available.
    nearby = {
        "k-b6835eda233dc": (),
        "k-eae45110a7c70": (),
        "k-31530ab9df1e1": (686792754,),
        "k-e8b8ac3b2762c": (118674592, 204836910),
        "k-7805a6c22ffca": (685081353,),
        "k-54a9808899f25": (32587582, 1017695736),
    }
    exceptions = {k for k, r in audit.items() if r["decision"] in ("hold", "close")}
    expect(exceptions == pairs.keys() | nearby.keys(), "Check exceptions")
    vn = {r["review_id"]: r for r in rows(HERE.parent / "vietnam/evidence.csv")}
    for market, keys in (("india", pairs), ("vietnam", nearby)):
        first = {r["review_id"]: r for r in rows(HERE.parent / market / "review.csv")}
        for key in keys:
            r, original, new = audit[key], first[key], selected[key]
            prior = old[r["old_id"]]
            expect(r["old_id"] == original["nearest_id"] and r["decision"] == original["decision"], key)
            expect(point(new) == point(original) and new["brand"] == prior["brand"], key)
            expect(metres(new, prior) == r["old_m"] and float(r["old_m"]) < 1000, key)
            print(key, r["old_id"], r["old_m"], "m")
            if market == "india":
                own, other = (shapes[i] for i in pairs[key])
                expect(own.contains(point(new)) and other.contains(point(prior)) and own.disjoint(other), key)
                expect(new["url"] == (original["brand_url"] or original["jobs_url"]), key)
            else:
                target = from_wkt(vn[key]["shape"])
                p = point(new)
                project = Proj(proj="aeqd", lat_0=p.y, lon_0=p.x, ellps="WGS84")
                gap = transform(target, project, interleaved=False).distance(Point(0, 0))
                expect(abs(gap - float(original["osm_gap_m"])) < 0.5, key)
                q = point(prior)
                project = Proj(proj="aeqd", lat_0=q.y, lon_0=q.x, ellps="WGS84")
                for way in nearby[key]:
                    shape = transform(shapes[way], project, interleaved=False)
                    expect(shape.distance(Point(0, 0)) < 60 < shape.distance(Point(*project(p.x, p.y))), way)
    parc = selected["k-31530ab9df1e1"]
    expect(shapes[686792754].contains(point(old["k-c64e41d3b80d2"])), "Centre Mall")
    expect(from_wkt(vn["k-31530ab9df1e1"]["shape"]).contains(point(parc)), "Parc Mall")
    held = next(r for r in rows(DATA / "review.csv.gz") if r["id"] == "k-a3eeb2cfbcf5f")
    expect(held["id"] not in audit, held["id"])
    print("Parc Mall", held["address"], metres(parc, held), "m")

    premium, tesoro = selected["k-fd85d0223ad95"], old["k-c8efa75dbfb72"]
    expect(shapes[153413633].contains(point(premium)), "Premium Plaza")
    expect(shapes[35584086].contains(point(tesoro)), "El Tesoro")
    print("Premium Plaza / El Tesoro", metres(premium, tesoro), "m")
    a, b = old["k-ac1d7fca82ca3"], old["k-5d3dc7e4f9805"]
    expect(all(shapes[28551320].contains(point(r)) for r in (a, b)), "Santafé")
    print("Santafé", metres(a, b), "m")
    fontanar = next(r for r in rows(HERE.parent / "colombia/geometry.csv")
                    if r["osm_url"].endswith("/1533048346"))
    expect(from_wkt(fontanar["wkt"]).contains(point(selected["k-84d7b678d768d"])), "Fontanar")


if __name__ == "__main__":
    main()
