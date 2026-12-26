"""Verify India KFC candidates against the archived source inputs. No network access."""
import argparse
import csv
import gzip
import io
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
HEADER = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km reason secondary_url ref review_date brand_gap_m "
          "mall_url mall_gap_m inside").split()
R = 6371.0088


def read(path, prefixes=None):
    # The archived files have one physical line per record. Filter before parsing.
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        header = next(stream).decode("utf8").rstrip().split(",")
        for line in stream:
            if prefixes is None or line.startswith(prefixes):
                yield dict(zip(header, next(csv.reader([line.decode("utf8")]))))


def distance(a, b):
    phi, lam = map(math.radians, (float(a["lat"]), float(a["lon"])))
    y, x = map(math.radians, (float(b["lat"]), float(b["lon"])))
    h = math.sin((phi-y)/2)**2 + math.cos(phi)*math.cos(y)*math.sin((lam-x)/2)**2
    return 2*R*math.asin(math.sqrt(h))


def mall_distance(row, wkt):
    """Point in simple ring and distance to its footprint, in local metres."""
    lat, lon = float(row["lat"]), float(row["lon"])
    scale = math.radians(1000*R)
    shape = re.fullmatch(r"POLYGON\(\(([0-9., ]+)\)\)", wkt)
    ring = []
    for pt in shape[1].split(","):
        x, y = map(float, pt.split())
        ring.append(((x-lon)*scale*math.cos(math.radians(lat)), (y-lat)*scale))
    if ring[0] != ring[-1]:
        raise ValueError("Open ring")
    inside, gap = False, math.inf
    for (x, y), (u, v) in zip(ring, ring[1:]):
        dx, dy = u-x, v-y
        if (y > 0) != (v > 0) and x-y*dx/dy > 0:
            inside = not inside
        t = max(0, min(1, -(x*dx+y*dy)/(dx*dx+dy*dy)))
        gap = min(gap, math.hypot(x+t*dx, y+t*dy))
    return f"{0 if inside else gap:.2f}", str(int(inside))


def key(row):
    return row["source"], row["source_id"]


def audit(data=DATA):
    cases = list(read(HERE / "evidence.csv"))
    ids = {r["review_id"] for r in cases}
    keys = {key(r) for r in cases}
    if not len(ids) == len(keys) == len(cases):
        raise ValueError("Duplicate source or review group")
    prefixes = tuple(f"{s},{n},".encode() for s, n in keys)
    groups = {r["id"]: r for r in read(data / "review.csv.gz", tuple((i+",").encode() for i in ids))}
    links = {key(r): r for r in read(data / "lineage.csv.gz", prefixes)}
    world = {key(r): r for r in read(data / "inputs/world.csv.gz", prefixes)}
    malls = {r["place"]: r["center"] for r in read(HERE / "malls.csv")}
    old = [r for r in read(data / "stores.csv", b"k-") if r["country"] == "IN" and r["brand"] == "kfc"]
    refs = {r["ref"] for r in old}
    chosen = []
    for row in cases:
        rid = row["review_id"]
        g, link, raw = groups[rid], links[key(row)], world[key(row)]
        if (link["id"] != rid or float(link["offset_m"]) != 0
                or link["disposition"] != g["reason"] or g["reason"] != "outside_locator"
                or g["brand"] != "kfc" or g["country"] != "IN"
                or "IN" not in (raw["country"], raw["geo_country"])
                or any(raw[k] != g[k] for k in ("lat", "lon", "brand"))
                or any(not re.fullmatch(r"\d+\.\d{7}", g[k]) for k in ("lat", "lon"))
                or row["decision"] not in ("propose", "hold")
                or not all(u.startswith("https://") for u in (row["url"], row["secondary_url"]) if u)):
            raise ValueError(rid)
        row.update({k: g[k] for k in ("lat", "lon", "brand", "country", "reason")})
        row["name"] = "KFC · " + row["address"]
        km, row["nearest_id"] = min((distance(g, t), t["id"]) for t in old)
        row["nearest_km"] = f"{km:.6f}"
        match = re.fullmatch(r"https://restaurants\.kfc\.co\.in/[^/]+-(\d+)/Home", row["url"])
        row["ref"] = match[1] if match else ""
        row["basis"] = "官网单店页及外部资料" if row["secondary_url"] else "官网单店页" if match else "餐饮目录"
        if row["mall_url"]:
            row["mall_gap_m"], row["inside"] = mall_distance(g, malls[row["mall_url"]])
        if row["decision"] == "propose":
            if (not match or row["ref"] in refs or not row["secondary_url"]
                    or not 0 <= float(row["brand_gap_m"]) < 100 or km <= 1
                    or float(row.get("mall_gap_m", 0)) > 20
                    or any(distance(row, t) <= 1 for t in chosen)):
                raise ValueError(rid)
            refs.add(row["ref"])
            chosen.append(row)
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    rows = audit(args.data)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    output = HERE / "review.csv"
    expected = buf.getvalue().encode("utf8")
    if args.write:
        output.write_bytes(expected)
    if output.read_bytes() != expected:
        raise ValueError("Review differs from evidence and snapshot")
    n = sum(r["decision"] == "propose" for r in rows)
    print(f"India KFC: {n} propose, {len(rows)-n} hold")


if __name__ == "__main__":
    main()
