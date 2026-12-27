"""Validate shortlisted records against the v1.4 snapshot, with optional public-page checks."""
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
          "basis nearest_id nearest_km secondary_url ref review_date precision").split()
STATES = {"mh": "Maharashtra", "ts": "telangana", "gujarat": "gujarat"}


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def distance(a, b):
    lat, lon, y, x = map(math.radians, map(float, (a["lat"], a["lon"], b["lat"], b["lon"])))
    h = math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2
    return 12742.0176*math.asin(math.sqrt(h))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def build(pages):
    evidence = list(rows(HERE / "evidence.csv"))
    ids = {r["review_id"] for r in evidence}
    refs = {r["ref"] for r in evidence}
    check(len(ids) == len(refs) == len(evidence) == 7, "duplicate or missing entries")
    base = [r for r in rows(DATA / "revised/stops.csv") if r["country"] == "IN" and r["brand"] == "mcd"]
    check(len(base) == 666 and ids.isdisjoint(r["id"] for r in base), "v1.4 baseline changed")
    candidates = {r["id"]: r for r in rows(DATA / "review.csv.gz") if r["id"] in ids}
    check(ids == candidates.keys(), "missing review group")
    keys = {}
    for r in rows(DATA / "lineage.csv.gz"):
        uid = r["id"]
        if uid in ids and float(r["offset_m"]) == 0:
            key = r["source"], r["source_id"]
            keys[uid] = min(keys.get(uid, key), key)
    selected = set(keys.values())
    records = {(r["source"], r["source_id"]): r for r in rows(DATA / "inputs/world.csv.gz")
               if (r["source"], r["source_id"]) in selected}
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(HEADER)
    for row in evidence:
        uid, ref, page = row["review_id"], row["ref"], row["page"]
        old = candidates[uid]
        source, sid = keys[uid]
        raw = records[source, sid]
        check(old["reason"] == "unconfirmed" and raw["brand"] == "mcd" and raw["country"] == "IN", uid)
        check(all(old[k] == raw[k] for k in ("brand", "country", "lat", "lon")), uid)
        km, nearest = min((distance(old, r), r["id"]) for r in base)
        check(km > .7 and all(distance(old, candidates[i]) > 1 for i in ids - {uid}), uid)
        check(0 <= float(row["brand_gap_m"]) < 1, uid)
        url = "https://www.mcdonaldsindia.com/googlemap.php?state=" + STATES[page]
        entry = row["url"]
        check(re.fullmatch(r"https://mcdelivery\.co\.in/restaurants/[a-z-]+/" + ref + r"/[a-z0-9-]+", entry), ref)
        if pages:
            check("<loc>" + entry + "</loc>" in (pages / "sw.xml").read_text(), ref)
            text = (pages / (page + ".html")).read_text(errors="replace")
            (lat, lon), = re.findall(r" lat='([.\d]+)' long='([.\d]+)'>" + re.escape(row["marker"]) + "</li>", text)
            check(f'{distance(old, dict(lat=lat, lon=lon))*1000:.2f}' == row["brand_gap_m"], uid)
        writer.writerow(["add", uid, "mcd", old["lat"], old["lon"], "IN", row["city"], row["address"],
                         "McDonald's · " + row["address"], entry, row["note"], source, sid,
                         "HRPL 店号、分州定位页与原始输入对照", nearest, f"{km:.6f}", url, ref, "2026-12-27",
                         "building" if ref == "575" else "reference"])
    return out.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = build(args.pages)
    if args.output:
        with args.output.open("xb") as f:
            f.write(result)
    else:
        check(result == (HERE / "review.csv").read_bytes(), "review.csv differs")
    print("Verified 7 original points against 666 Indian McDonald's stops.")
