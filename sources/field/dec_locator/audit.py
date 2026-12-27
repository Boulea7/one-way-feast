"""Replay the second pass over the 65 ATP rows not used by dec_atp."""

import argparse
from collections import Counter
from math import cos, radians
from pathlib import Path
import re
import sys

from scipy.spatial import cKDTree
from shapely import Point, from_wkt
from shapely.affinity import scale, translate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import csv_bytes, deliver
from tools.field_sources import links, xyz
from tools.revised_points import EXTRA, addition_id, evidence, read
from tools.verify import distance, expect

ATP = HERE.parent / "dec_atp"
REV = ROOT / "data/revised/stops.csv"
BERLIN = "node/1425084316"
SHARED = "Avenida Corrientes, 3247"
# Fixed pairs in the original ATP delta and revised register, not a wider search radius.
DISTANT_PT = {
    103: ("atp:292jDw8s9LjbYtDVtNE5WQnHK90=", "m-0335b37b3d6ad", "0.418520", "malveira", "N9895422219"),
    105: ("atp:0kwdF6rw5hnNuppz6LTvQ6o2rKs=", "m-4d395d809e62e", "0.169992", "maia", "W160345572"),
}


def offsets(candidates):
    result = {}
    for record in read(HERE / "landmarks.csv", ["line", "place", "version", "label", "geometry", "offset_m"]):
        n = int(record["line"])
        expect(n in candidates and n not in result and record["label"].strip(), f"Unexpected landmark {n}")
        expect(re.fullmatch(r"(way|node)/[1-9][0-9]*", record["place"]) and int(record["version"]) > 0,
               f"Invalid landmark ID {n}")
        g = from_wkt(record["geometry"])
        r = candidates[n]
        lat, lon = float(r["lat"]), float(r["lon"])
        local = scale(translate(g, xoff=-lon, yoff=-lat), 111195 * cos(radians(lat)), 111195,
                      origin=(0, 0))
        gap = local.distance(Point(0, 0))
        expect(g.is_valid and not g.is_empty and abs(gap - float(record["offset_m"])) <= .051,
               f"Check position of row {n}")
        if n == 15:
            expect(record["place"] == BERLIN and record["label"] == r["address"]
                   and 638 < gap < 640 and g.geom_type == "Point", "Frankfurter Tor")
        else:
            expect(gap < 210, f"Check distant landmark {n}")
        result[n] = record, g
    expect(len(result) == 27, "Landmark count")
    return result


def check_portugal(pool, checks, comparisons):
    """Verify branch matches against later address corrections and shop-unit decisions."""
    identity = HERE.parent / "dec_identity"
    units = {p["page"].rstrip("/"): p["unit"] for p in read(identity / "units.csv", ["page", "unit"])}
    pairs = {p["url"]: p for p in read(identity / "decisions.csv",
             ["country", "url", "id", "other", "decision", "other_address"]) if p["country"] == "PT"}
    fixed = {p["id"]: p for p in read(identity / "corrections.csv", ["id", "address", "url"])}
    for row, comparison in zip(checks, comparisons, strict=True):
        n = int(row["line"])
        if n not in (98, 100, 102, 104, 105, 108):
            continue
        key, url = comparison["nearest_id"], row["url"]
        expect(row["decision"] == "match" and row["address"] == pool[n]["address"]
               and url in units, f"Portuguese branch {n}")
        if n == 98:
            expect(fixed[key]["url"] == url and "2156" in comparison["nearest_address"]
                   and re.findall(r"\d+", fixed[key]["address"]) == re.findall(r"\d+", row["address"])
                   == ["214", "216", "218"], "Setúbal house numbers")
            continue
        pair = pairs[url]
        # The old nearest point can be either side of a later identity review.
        expect(pair["decision"] == ("hold" if n == 100 else "merge")
               and pair["id" if n in (104, 108) else "other"] == key, f"Branch pair {n}")
        if n != 105:
            unit = units[url].removeprefix("Loja ")
            expect(unit and unit in row["address"] and (n == 100 or unit in pair["other_address"]),
                   f"Branch unit {n}")


def replay():
    delta = list(read(ATP / "delta.csv", ["source_id", "lat", "lon", "brand", "ref", "nearest_km"]))
    first = {p["atp_id"] for p in read(ATP / "review.csv", ["atp_id"])}
    pool = {i: p for i, p in enumerate(delta, 2) if p["source_id"] not in first}
    expect(len(delta) == 110 and len(first) == 45 and len(pool) == 65
           and len({p["source_id"] for p in delta}) == 110, "Incomplete partition of ATP delta")
    geo = offsets(pool)
    old = list(read(REV, ["brand", "id", "lat", "lon", "address", "ref"]))
    buckets = {brand: [p for p in old if p["brand"] == brand] for brand in ("mcd", "kfc")}
    indices = {k: cKDTree(xyz(v)) for k, v in buckets.items()}
    malls = [p for p in old if p["country"] == "AR" and p["address"] == SHARED and p["brand"] == "mcd"]
    expect({p["ref"] for p in malls} == {"AB1", "AB2"} and len(malls) == 2 and pool[78]["ref"] == "AB3"
           and pool[78]["address"] == SHARED, "Abasto locator refs")
    checks = list(read(HERE / "decisions.csv", ["line", "source_id", "country", "brand", "name", "ref",
                                                    "decision", "city", "address", "reason", "url", "second_url"]))
    expect([int(c["line"]) for c in checks] == sorted(pool), "Each remaining row must be reviewed once")
    expect(Counter(c["decision"] for c in checks) == {"add": 28, "match": 23, "hold": 14}, "Decision counts")
    additions, comparisons = [], []
    for c in checks:
        n = int(c["line"])
        p = pool[n]
        b = p["brand"]
        expect(all(p[f] == c[f] for f in ("source_id", "country", "brand", "name", "ref"))
               and c["reason"].strip(), f"Stale evidence for line {n}")
        if c["url"] or c["second_url"]:
            evidence({**c, "id": p["source_id"]})
        coord = dict(lat=p["lat"], lon=p["lon"])
        source, sid, level = "atp", p["source_id"], "poi"
        changed = ""
        other = c["second_url"]
        if n in geo:
            record, g = geo[n]
            other = links(other, "https://www.openstreetmap.org/" + record["place"])
            if n == 15:
                coord = dict(lat=f"{g.y:.7f}", lon=f"{g.x:.7f}")
                source, sid, level = "osm", record["place"], "block"
                changed = "|corrected"
        _, j = indices[b].query(xyz([coord])[0])
        nearest = buckets[b][j]
        km = distance(coord, nearest)
        expect(n == 15 or abs(km - float(p["nearest_km"])) < .000001, f"Stale distance for row {n}")
        key = ""
        if n in DISTANT_PT:
            atp, old_id, gap, slug, feature = DISTANT_PT[n]
            expect(c["decision"] == "match" and b == "mcd" and p["country"] == nearest["country"] == "PT"
                   and sid == atp and nearest["id"] == old_id and f"{km:.6f}" == gap
                   and c["url"] == "https://www.mcdonalds.pt/restaurantes/" + slug
                   and c["second_url"] == "https://mapcarta.com/" + feature,
                   f"Check Portuguese locator evidence for row {n}")
        elif c["decision"] == "add":
            expect(c["city"] and c["address"] and c["url"].startswith("https://"), f"Missing source for {n}")
            row = {k: c.get(k, "") for k in EXTRA}
            row.update(coord, source=source, source_id=sid, action="add", precision=level,
                       review_id=f"locator-{n}", review_file="sources/field/dec_locator/decisions.csv",
                       basis="ATP 定位器 · " + (p["ref"] or p["spider"]) + (" · OSM 门牌" if n == 15 else ""),
                       second_url=other, flags="fieldcheck|" + level + changed)
            key = row["id"] = addition_id(row)
            evidence(row)
            additions.append(row)
        elif c["decision"] == "match":
            expect(km < .13, f"Revisit distant probable match {n}")
        comparisons.append(dict(line=n, decision=c["decision"], id=key, nearest_id=nearest["id"],
                                nearest_name=nearest["name"], nearest_address=nearest["address"],
                                nearest_km=f"{km:.6f}"))
    expect(Counter(r["brand"] for r in additions) == {"kfc": 11, "mcd": 17}, "Brand totals")
    check_portugal(pool, checks, comparisons)
    return additions, comparisons


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    adds, pairs = replay()
    deliver(HERE / "extra.csv", csv_bytes(EXTRA, adds), args.write)
    deliver(HERE / "nearby.csv", csv_bytes(list(pairs[0]), pairs), args.write)
    print(f"{len(pairs)} locator checks, {len(adds)} additions across {len({p['country'] for p in adds})} markets")
