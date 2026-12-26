"""Collect global OpenStreetMap restaurant candidates via QLever's OSM Planet index."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from shapely import from_wkt

BASE = Path(__file__).resolve().parent
URL = "https://qlever.dev/api/osm-planet"
OSM = "https://www.openstreetmap.org/"
FIELDS = "source source_id brand lat lon country region city address name confidence updated ref".split()
SCANS = ("master", "joint", "name", "brand", "name_en", "supplemental")
BRANDS = {"Q38076": "mcd", "Q524757": "kfc"}
NAMES = {
    "mcd": re.compile(r"(?<![a-z])mc ?donald['’‘`´ʼ]?s?(?![a-z])|macca's|麦当劳|麥當勞|麦當勞|マクドナルド|맥도날드|ماكدونالدز|مكدونالدز|מקדונלד'?ס|მაკდონალდსი|Макдоналдс|Макдональдз|Макдональдс|แมคโดนัลด์|ম্যাকডোনাল্ডস|मैकडॉनल्ड्स", re.I),
    "kfc": re.compile(r"(?<![a-z])k[ .]?f[ .]?c(?![a-z])|kentucky fried chicken|poulet frit kentucky|^pfk(?![a-z])|肯德基|ケンタッキー|كنتاكي|კეი ეფ სი|เคเอฟซี|КФС|Кей Еф Сі|Кентукки Фрайд Чикен|কেএফসি|केएफसी|케이에프씨", re.I),
}
DESSERT = re.compile(r"dessert|แมค คาเฟ่|sorve|helad|ice.cream|postre|甜品|sundae|sobremesa|mcfloat|^mc ?caf[eé]|^macca's cafe", re.I)
CONFLICT = re.compile(r"rosti[cс]|ростик|вкусно.{0,5}точка|wendy['’]s|church's chicken|krispy fried|khorugh fried|kamal food|snooker|kfc (bakery|tanduri)|pfk kebab|saucy by kfc|finish, close|كنتاكي (هوم|هاوس)|Mazzali KFC|McDonald's Libya|переименован|закрыт|已停业|已关闭|閉店|已結業", re.I)


# Reject clear replacements when the old brand ID survived a rename.
OTHER_NAMES = {
    "Food Solutions", "Burger King", "I’m", "I'm", "Додо пицца", "Casa Chévez",
    "Whataburger", "Pizza Hut and Sam's Grill", "金桥缘米线", "Delhi Darbar", "Rosic's",
    "bfc", "松のや", "Las empanadas de Paco", "Fromagerie Victoria", "Salgado da Hora",
    "Hot Chicks", "Z Burger", "肯得其", "Soro's", "Touch of India", "Los Cebollines",
    "M Originals", "Richeese Factory", "ラーメン門倉", "Habit Burger & Grill",
    "बर्गर क्लब र केएफसी चिकन", "वाह बर्गर केएफसी चिकन",
}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def download(path, query=None):
    args = ["curl", "-fsSL", "--compressed", "--max-time", "180",
            "-A", "OneWayFeast-research/1.0 (https://github.com/Boulea7/one-way-feast)"]
    if query:
        args.extend(["-H", "Accept: text/csv", "-G", "--data-urlencode", f"query@{query}", URL])
    else:
        args.append(URL + "?cmd=stats")
    result = subprocess.run(args, capture_output=True, check=True)
    if query and not result.stdout.startswith((b"place,", b"qid,")):
        raise ValueError(f"Unexpected CSV header in {path.name}")
    path.write_bytes(result.stdout)


def read(folder, key):
    with (folder / f"{key}.csv").open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Malformed CSV in {key} at line {reader.line_num}")
            yield row


def exclusions(folder, snapshot):
    skipped = set()
    for key in ("status", "checks"):
        for row in read(folder, key):
            field, value = row["key"].split("Key:")[-1], row["val"].lower()
            if field == "access":
                exclude = value in ("private", "no")
            elif field in ("opening_date", "end_date"):
                exclude = bool(re.fullmatch(r"\d{4}-\d\d-\d\d", value)) and (
                    value > snapshot if field == "opening_date" else value <= snapshot)
            else:
                exclude = value not in ("no", "false", "0")
            if exclude:
                skipped.add(row["place"])
    return skipped


def clean(value):
    value = " ".join(value.split())
    return "" if value.startswith(("=", "+", "-", "@")) else value


def candidate(row, excluded):
    key = row["place"].removeprefix(OSM)
    if not re.fullmatch(r"(node|way|relation)/[0-9]+", key):
        raise ValueError(key)
    if row["place"] in excluded:
        return "inactive_or_private"
    if row["amenity"] == "ice_cream" or DESSERT.search(row["name"]):
        return "dessert_or_coffee"
    if not {"fast_food", "restaurant", "food_court"} & set(row["amenity"].split(";")):
        return "other_amenity"
    if row["name"] in OTHER_NAMES or CONFLICT.search(row["name"] + " " + row["brand"]):
        return "changed_or_unrelated_brand"
    qids = {q.strip() for q in row.get("qid", "").split(";") if q.strip()}
    brands = {BRANDS[q] for q in qids if q in BRANDS}
    if not brands:
        if qids and not (qids == {"Q752941"} and "kfc" in row["name"].lower()):
            return "conflicting_qid"
        brands = {b for b, p in NAMES.items() for f in ("brand", "name", "name_en")
                  if p.search(unicodedata.normalize("NFKC", row.get(f, "")).strip())}
    if len(brands) != 1:
        return "ambiguous_name"
    brand = brands.pop()
    if row["name"] == "PFK" and not (-82 < float(from_wkt(row["coord"]).centroid.x) < -55):
        return "ambiguous_name"
    if any(b != brand and p.search(row["name"]) for b, p in NAMES.items()):
        return "ambiguous_name"
    geom = from_wkt(row["coord"])
    if geom.is_empty:
        return "empty_geometry"
    point = geom.centroid
    if not geom.covers(point):
        point = geom.representative_point()
    lon, lat = point.x, point.y
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon)):
        raise ValueError(key)
    country = row["country"].strip().upper()
    country = {"UK": "GB", "EL": "GR"}.get(country, country)
    if not re.fullmatch("[A-Z]{2}", country):
        country = ""
    address = row["house"] + " " + row["street"]
    name = row["name"] or row["brand"] or {"mcd":"McDonald's", "kfc":"KFC"}[brand]
    ref = row["ref"]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,9}", ref) or len(re.sub(r"\D", "", ref)) >= 9:
        ref = ""
    return ["osm", key, brand, f"{lat:.7f}", f"{lon:.7f}", country, clean(row["region"]),
            clean(row["city"]), clean(address), clean(name), "", row["updated"][:10], ref]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--fetch", action="store_true", help="Download missing files into a new cache.")
    args = parser.parse_args()
    folder = args.folder
    folder.mkdir(parents=True, exist_ok=True)
    keys = (*SCANS, "count", "status", "checks")
    if args.fetch:
        if any((folder / f"{k}.csv").exists() for k in keys):
            raise ValueError("Use an empty cache to avoid mixing release dates.")
        download(folder / "stats.json")
        for k in keys:
            download(folder / f"{k}.csv", BASE / f"{k}.rq")
        download(folder / "after.json")
    index = json.loads((folder / "stats.json").read_text())["name-index"]
    if index != json.loads((folder / "after.json").read_text())["name-index"]:
        raise ValueError("Index changed during the scan. Retry with a clean cache.")
    snapshot = re.findall(r"\d{4}-\d\d-\d\d", index)[-1]
    meta = {"index": index, "input_sha256": {k: digest(folder / f"{k}.csv") for k in keys}}
    excluded = exclusions(folder, snapshot)
    places, refs, rejected, by_query = {}, defaultdict(set), Counter(), Counter()
    for scan in SCANS:
        for r in read(folder, scan):
            ident = r["place"]
            refs[ident].add(r["ref"])
            if ident not in places:
                r["scan"] = scan
                places[ident] = r
            elif r.get("name_en"):
                places[ident]["name_en"] = r["name_en"]
        if scan == "master":
            actual = Counter((r["qid"], r["amenity"]) for r in places.values())
            expected = {(r["qid"], r["amenity"]): int(r["n"]) for r in read(folder, "count")}
            if expected != actual:
                raise ValueError("Mismatch between independent counts and geocoded master rows.")
            meta["master_unique"] = len(places)
    output = folder / "candidates.csv"
    rows = []
    for k, r in sorted(places.items()):
        if len(refs[k]) > 1:
            r["ref"] = ""
        result = candidate(r, excluded)
        if isinstance(result, str):
            rejected[result] += 1
        else:
            rows.append(result)
            by_query[r["scan"]] += 1
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    meta.update(unique=len(places), excluded=rejected, retained_by_first_match=by_query,
                candidates=Counter(r[2] for r in rows), csv_sha256=digest(output))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
