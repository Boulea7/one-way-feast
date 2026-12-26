"""Check the published extracts offline. --write regenerates review.csv only."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path
import unicodedata

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def distance(p, q):
    a, b = map(math.radians, (float(p["lat"]), float(q["lat"])))
    delta = math.radians(float(p["lon"]) - float(q["lon"]))
    return 12742.0176 * math.asin(math.sqrt(math.sin((a-b)/2)**2 +
                              math.cos(a)*math.cos(b)*math.sin(delta/2)**2))


def build():
    counts = list(read(HERE / "coverage.csv"))
    check([p["code"] for p in counts] == [f"{i:02}" for i in range(1, 48)], "prefectures")
    check([sum(int(p[k]) for p in counts) for k in ("records", "mcd", "kfc", "missing")]
          == [1375101, 2055, 1825, 195], "totals")
    old = [p for file in ("stores.csv", "updates/extra.csv", "records/extra.csv")
           for p in read(DATA / file) if p["country"] == "JP" and p["brand"] == "mcd"]
    check(len(old) == 3079, "base count")
    leads = {p["id"]: p for p in read(DATA / "review.csv.gz")
             if p["country"] == "JP" and p["brand"] == "mcd"}
    blocks = list(read(HERE / "blocks.csv"))
    evidence = list(read(HERE / "evidence.csv"))
    check(len(blocks) == len(evidence) == len({r["ref"] for r in evidence}) == 3, "sites")
    for b, r in zip(blocks, evidence):
        lead = leads[r["lead"]]
        check(lead["city"] == b["city"] and lead["reason"] == "outside_locator", "lead")
        town = b["town"].replace("七丁目", "7-").replace("五丁目", "5-")
        check(r["address"].split("-")[:2] == (town+b["number"]).split("-") and
              int(r["seats"]) > 0, "address or seating")
        for p in old:
            check(r["branch"] not in p["name"] and b["city"]+r["address"] not in
                  unicodedata.normalize("NFKC", p["address"]), "possible duplicate")
        km, near = min((distance(b, p), p["id"]) for p in old)
        check(km > 1 and .1 < distance(b, lead) < 2, "displacement")
        yield dict(decision="propose", review_id="jpfood-"+r["ref"], brand="mcd",
                   lat=b["lat"], lon=b["lon"], country="JP", city=b["city"],
                   name="マクドナルド · "+r["branch"], source="mlit",
                   source_id="-".join([b["file"][:5], b["town"], b["number"]]),
                   url="https://map.mcdonalds.co.jp/map/"+r["ref"], precision="block",
                   basis="品牌门店页及街区代表点", nearest_id=near, nearest_km=f"{km:.6f}",
                   lead_km=f"{distance(b, lead):.6f}", **r)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    rows = list(build())
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path = HERE / "review.csv"
    content = stream.getvalue().encode()
    if parser.parse_args().write:
        path.write_bytes(content)
    check(content == path.read_bytes(), "review.csv mismatch")
    print("47 prefectures, 3 proposed blocks verified")
