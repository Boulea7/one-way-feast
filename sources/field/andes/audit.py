"""Offline reconciliation for the EC/PE KFC field notes. Does not edit core data."""
import argparse
import csv
import gzip
import hashlib
import io
from pathlib import Path

import numpy as np
from pyproj import CRS, Transformer
import shapely

HERE = Path(__file__).resolve().parent
FIELDS = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km reason secondary_url osm_urls distances_m "
          "first_polygon entel_code regional_id").split()


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream)


def keyed(path, key):
    data = list(rows(path))
    out = {r[key]: r for r in data}
    assert len(data) == len(out), path
    return out


def angles(points):
    return np.radians(np.array([(float(p["lat"]), float(p["lon"])) for p in points])).T


def distances(row, targets):
    a, b = angles([row])[:, 0]
    x, y = targets
    h = np.sin((a-x)/2)**2 + np.cos(a)*np.cos(x)*np.sin((b-y)/2)**2
    return 12742.0176 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def geometry(row, shapes):
    features = [shapes[url] for url in row["osm_urls"].split("|")]
    crs = CRS.from_proj4(f"+proj=aeqd +lat_0={row['lat']} +lon_0={row['lon']} +datum=WGS84 +units=m")
    project = Transformer.from_crs(4326, crs, always_xy=True)
    xy = shapely.transform(features, project.transform, interleaved=False)
    centre = shapely.Point(0, 0)
    gaps = shapely.distance(centre, xy)
    assert gaps[0] < 65 and max(gaps) < 80, row
    row["distances_m"] = "|".join(f"{d:.2f}" for d in gaps)
    if xy[0].geom_type == "Polygon":
        row["first_polygon"] = "inside" if xy[0].contains(centre) else "outside"
    if row["entel_code"] == "192":
        assert len(xy[0].interiors) == 1 and xy[0].contains(centre)
        assert xy[0].boundary.distance(centre) > 32


def audit(root):
    data = root / "data"
    evidence = keyed(HERE / "evidence.csv", "review_id")
    holds = keyed(HERE / "holds.csv", "review_id")
    shapes = {k: shapely.from_wkt(r["wkt"]) for k, r in keyed(HERE / "geometry.csv", "osm_url").items()}
    assert len(shapes) == 61 and all(g.is_valid for g in shapes.values())
    assert set(shapes) == {k for r in evidence.values() for k in r["osm_urls"].split("|")}
    regional = {r["id"] for r in rows(root / "sources/regional/bizlocationdb-kfc-free-2026-08.csv.gz")
                if r["country_code"] == "EC"}
    extra = {r["regional_id"] for r in evidence.values() if r["regional_id"]}
    assert len(extra) == 24 and extra <= regional
    groups = {r["id"]: r for r in rows(data / "review.csv.gz")
              if r["brand"] == "kfc" and r["country"] in {"PE", "EC"}}
    assert len(groups) == 144 and set(evidence).isdisjoint(holds)
    assert (set(evidence) | set(holds)) <= set(groups)
    links = {(r["source"], r["source_id"]): r for r in rows(data / "lineage.csv.gz") if r["id"] in groups}
    refs = {}
    for raw in rows(data / "inputs/world.csv.gz"):
        key = raw["source"], raw["source_id"]
        if key not in links:
            continue
        link = links[key]
        rid = link["id"]
        g = groups[rid]
        if all(g[k] == raw[k] for k in ("lat", "lon", "brand", "country")):
            assert float(link["offset_m"]) == 0 and link["disposition"] == g["reason"]
            refs.setdefault(rid, []).append(key)
    old = [p for p in rows(data / "stores.csv") if p["brand"] == "kfc"]
    targets = angles(old)
    report = []
    for rid, g in sorted(groups.items()):
        d = distances(g, targets)
        idx = d.argmin()
        source, source_id = min(refs[rid])
        row = {k: g[k] for k in ("brand", "lat", "lon", "country", "reason")}
        row.update(decision="hold", review_id=rid, source=source, source_id=source_id, name="KFC",
                   nearest_id=old[idx]["id"], nearest_km=f"{d[idx]:.6f}", basis="原组待核",
                   note="尚未同时核实分店身份、坐标和独立性。")
        if rid in evidence:
            row.update(evidence[rid], decision="propose")
            assert row["source"] in {"fsq", "overture"}
            assert (row["source"], row["source_id"]) in refs[rid]
            assert row["url"].startswith("https://") and bool(row["entel_code"]) == (g["country"] == "PE")
            geometry(row, shapes)
        else:
            row.update(holds.get(rid, {}))
        report.append(row)
    new = [r for r in report if r["decision"] == "propose"]
    assert len(new) == 37 and sum(r["country"] == "EC" for r in new) == 25
    assert len({r["entel_code"] for r in new if r["entel_code"]}) == 12
    near = {r["nearest_id"] for r in new if float(r["nearest_km"]) < 1}
    assert near == {"k-366f93c6065ef", "k-26722dd262d32", "k-33c3775f752ca", "k-ecceefa35120b",
                    "k-b3418af0e1625", "k-999800dbf54ee"}
    pairs = [(d, a, b) for i, a in enumerate(new[:-1]) for d, b in
             zip(distances(a, angles(new[i+1:])), new[i+1:]) if d < 1]
    assert len(pairs) == 2
    for d, a, b in pairs:
        assert d > 0.135
        if d < 0.2:
            assert a["first_polygon"] == b["first_polygon"] == "inside"
            assert shapes[a["osm_urls"]].disjoint(shapes[b["osm_urls"]])
    print(f"{len(old)} old KFC points. EC 25/79, PE 12/65 proposed. 107 held. {len(near)} near old.")
    return sorted(report, key=lambda r: (r["country"], -float(r["nearest_km"]), r["review_id"]))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--entel", type=Path, help="optional local PDF for checksum only")
    parser.add_argument("--write", action="store_true", help="regenerate local review.csv")
    args = parser.parse_args()
    if args.entel:
        digest = hashlib.sha256(args.entel.read_bytes()).hexdigest()
        assert digest == "d21ced1fae524c7ae99a3126bf8949f3a44cf3e07cdfdf588daa129f3deb1861"
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(audit(args.root))
    path = HERE / "review.csv"
    result = out.getvalue().encode("utf8")
    if args.write:
        path.write_bytes(result)
    assert path.read_bytes() == result, "review.csv differs from recomputed evidence"
    print("OK", hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    main()
