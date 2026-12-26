"""Scan Overture Places shards and export auditable restaurant candidates."""

import argparse
from collections import Counter
import csv
import gzip
import io
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

import duckdb
import shapely

FIELDS = "source,source_id,brand,lat,lon,country,region,city,address,name,confidence,updated,ref"
UPSTREAM = "source_id,dataset,record_id,license,property"
LICENSES = {"CDLA-Permissive-2.0", "CC0-1.0", "Apache-2.0"}
QIDS = {"Q38076": "mcd", "Q524757": "kfc"}

# Keep the database pass broader than the final matching rules. SQL's RE2
# and Python's regular expressions do not agree on Unicode word boundaries.
MCD = (
    r"mc[ .’'-]*donald(?:['’‘`ʼ´ ]?s)?|mcdonalds|麦当劳|麥當勞|マクドナルド|맥도날드|"
    r"мак[ -]?донал(?:ь|д|дь|ьд)?с|макдональдс|ماكدونالدز?|ماك دونالدز?|"
    r"מקדונלד[ס׳']?|แมคโดนัลด์|แมคโดนัลดส์|แมคโดนัล|แมคโดน|แม็กโดนัลด์|"
    r"mcdo\b|macca[’']?s\b|मैकडॉनल्ड्स|मैकडोनाल्ड्स|მაკდონალდსი|მაკდონალდს"
)
KFC = (
    r"pfk\b|poulet frit kentucky|k[ .-]*f[ .-]*c|ｋｆｃ|kentucky[ -]+fried[ -]+chicken|肯德基|"
    r"ケンタッキー(?:フライドチキン)?|케이에프씨|کے ایف سی|كنتاكي|كنتاكى|دجاج كنتاكي|"
    r"كي إف سي|كي اف سي|เคเอฟซี|кфс|к[еи]нтукки фрайд чикен|केएफसी"
)
MATCH = {b: re.compile(expr, re.I) for b, expr in (("mcd", MCD), ("kfc", KFC))}
EXCLUDE = re.compile(
    r"\b(?:office|headquarters|hq|warehouse|regional office|distribution|training|museum|"
    r"corporate|jobs?|careers?|logistics|foundation|charities|support cent(?:er|re)|"
    r"closed|storage|factory|university|franchisee|administration|playground|"
    r"recruitment|delivery hub|stores? locator|equipment|ronald|farm|insurance|corporation|"
    r"corp|llc|inc|enterprises|fechad[ao]|cerrad[ao]|fermé|chiuso|geschlossen|закрыт|pub|bar|"
    r"employment|empleo|distribution|centro de distribución)\b|"
    r"辦公室|办公室|本社|总部|總部|閉店|已停业|已歇業|已停業|已关闭|已關閉|闭店", re.I
)
AMBIGUOUS = re.compile(
    r"\b(?:karachi|kerala|korean|kashmir|kolkata|kabul|kathmandu|karnataka|khan|king|"
    r"kings|karnal|kandy|kebab|khyber|kanpur|karim|khulna)\s+fried\s+chicken\b", re.I
)
QUERY = """
SELECT id, geometry, names."primary" AS storefront, brand.names."primary" AS chain,
       brand.wikidata AS qid, addresses[1] AS addr, confidence, sources,
       operating_status AS status, basic_category AS category, taxonomy.hierarchy[1] AS sector
FROM read_parquet(?)
WHERE brand.wikidata IN ('Q38076','Q524757')
   OR regexp_matches(brand.names."primary", ?, 'i')
   OR regexp_matches(names."primary", ?, 'i')
"""


def clean(value):
    return " ".join(unicodedata.normalize("NFKC", value or "").split())


def public_field(value):
    # Upstream sometimes places contact information in an address field.
    text = clean(value).lstrip("-+@= ")
    if re.search(r"@|https?://|www\.|\+\d(?:[ .()-]*\d){7,}|\d{11,}", text, re.I):
        return ""
    return text


PREFIXES = re.compile(
    r"^(?:restaurant rapide|restauran(?:te|t)|restauracja|restaurace|ресторан|レストラン|"
    r"hamburguesas|pollo|postres|centro de postres|helader[ií]a|sorvetes|日本|ร้าน|"
    r"restoran|مطاعم دجاج|مطعم|مطاعم|מסעדת|the) *", re.I
)


def detect(value, country):
    value = PREFIXES.sub("", value)
    value = re.sub(r" ?['’‘`ʼ´] ?[sS]\b", "'s", value)
    if re.match(r"pfk\b|poulet frit kentucky", value, re.I) and country != "CA":
        return None
    if re.match(r"mcdo\b", value, re.I) and country not in {"FR", "BE", "PH", "CA"}:
        return None
    if re.match(r"macca[’']?s\b", value, re.I) and country not in {"AU", "NZ"}:
        return None
    for brand, pattern in MATCH.items():
        m = pattern.match(value)
        if m and (m.end() == len(value) or not re.match(r"[a-zA-Z]", value[m.end()])):
            return brand
    return None


def classify(row):
    label = clean(row["storefront"]) or clean(row["chain"])
    chain = clean(row["chain"])
    status = row["status"]
    if status not in (None, "", "open", "unknown"):
        return None, "status:" + status
    if row["confidence"] is not None and row["confidence"] < 0.1:
        return None, "confidence"
    if row["sector"] != "food_and_drink" and row["category"] not in (
        "restaurant", "fast_food_restaurant", "cafe", "burger_restaurant", "chicken_restaurant"
    ):
        return None, "sector"
    if row["category"] == "bar" or not label or EXCLUDE.search(label) or AMBIGUOUS.search(label):
        return None, "exclusion"
    country = (row["addr"] or {}).get("country")
    via_brand = QIDS.get(row["qid"]) or detect(chain, country)
    via_name = detect(label, country)
    if via_brand and via_name and via_brand != via_name:
        return None, "conflict"
    if via_brand:
        # A chain site locator may supply only a street or branch nickname.
        # Social pages with an unrelated label are weaker evidence.
        if (not via_name and row["sources"][0]["dataset"].lower() == "meta"
                and not MATCH[via_brand].search(label)):
            return None, "unrelated-label"
        return via_brand, "brand"
    if not via_name or chain:
        return None, "name"
    # The English surname McDonald in isolation is not distinctive.
    if re.fullmatch(r"mc[ .-]*donald(?:\s+[^’'´‘`ʼsS].*)?", label, re.I):
        return None, "surname"
    return via_name, "name-only"


def preselect(con, shard, cache):
    cache_dir = cache / "matches"
    cache_dir.mkdir(exist_ok=True)
    target = cache_dir / (shard.stem + ".parquet")
    expr = MCD + "|" + KFC
    params = [str(shard), expr, expr]
    fingerprint = sha256((QUERY + expr + shard.name).encode()).hexdigest()
    stamp = target.with_suffix(".stamp")
    if not target.exists() or not stamp.exists() or stamp.read_text() != fingerprint:
        con.execute(f"COPY ({QUERY}) TO ? (FORMAT PARQUET)", [*params, str(target)])
        stamp.write_text(fingerprint)
    print("Scanned", shard.name, flush=True)


def export_status(cache):
    with (cache / "audit.csv").open(encoding="utf-8", newline="") as audit, \
         (cache / "status.csv.gz").open("wb") as out:
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as stream:
            with io.TextIOWrapper(stream, encoding="utf-8", newline="") as text:
                writer = csv.writer(text, lineterminator="\n")
                writer.writerow(["source_id", "operating_status"])
                for row in csv.DictReader(audit):
                    if row["brand"]:
                        writer.writerow([row["id"], row["status"]])


def extract(cache):
    con = duckdb.connect(config={"threads": 2, "enable_geoparquet_conversion": False})
    paths = sorted(cache.glob("part-*.parquet"))
    for path in paths:
        preselect(con, path, cache)
    manifest = json.loads(Path(__file__).with_name("objects.json").read_text())
    if [s.name for s in paths] != sorted(Path(o["key"]).name for o in manifest):
        raise ValueError("Expected the full set of published source objects")
    n = con.execute("SELECT count(*) FROM read_parquet(?)", [list(map(str, paths))]).fetchone()[0]
    if n != 99_022_406:
        raise ValueError(f"Unexpected row count: {n}")
    rows = con.execute("SELECT * FROM read_parquet(?) ORDER BY id",
                       [str(cache / "matches" / "*.parquet")])
    names = [col[0] for col in rows.description]
    counts = Counter()
    countries = Counter()
    status = Counter()
    datasets = Counter()
    emitted = set()
    with (cache / "candidates.csv").open("w", newline="", encoding="utf-8") as c, \
         (cache / "upstream.csv").open("w", newline="", encoding="utf-8") as u, \
         (cache / "audit.csv").open("w", newline="", encoding="utf-8") as a:
        candidates, upstream, audit = (csv.writer(f, lineterminator="\n") for f in (c, u, a))
        candidates.writerow(FIELDS.split(","))
        upstream.writerow(UPSTREAM.split(","))
        audit.writerow("id,brand,reason,sector,category,status,chain,label,country".split(","))
        while batch := rows.fetchmany(4096):
            for item in batch:
                row = dict(zip(names, item))
                brand, reason = classify(row)
                addr = row["addr"] or {}
                country = addr.get("country") or ""
                counts[reason] += 1
                audit.writerow([row["id"], brand, reason, row["sector"], row["category"],
                                row["status"], row["chain"], row["storefront"], country])
                if not brand:
                    continue
                point = shapely.from_wkb(row["geometry"])
                if point is None or point.is_empty or not (-90 <= point.y <= 90 and -180 <= point.x <= 180) \
                        or (point.x == 0 and point.y == 0):
                    raise ValueError(f"Bad coordinates for {row['id']}")
                if row["id"] in emitted:
                    raise ValueError("Duplicate GERS ID")
                emitted.add(row["id"])
                sources = row["sources"]
                primary = next((s for s in sources if not s["property"]), sources[0])
                for src in sources:
                    if src["license"] not in LICENSES:
                        raise ValueError(f"Unreviewed license {src['license']}")
                    identifier = src["record_id"] or ""
                    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.:=/-]{0,127}", identifier):
                        identifier = ""
                    upstream.writerow([row["id"], src["dataset"], identifier,
                                       src["license"], src["property"]])
                status[row["status"] or "unspecified"] += 1
                countries[(brand, country)] += 1
                datasets[(primary["dataset"], primary["license"])] += 1
                candidates.writerow(["overture", row["id"], brand, point.y, point.x, country,
                                     public_field(addr.get("region")), public_field(addr.get("locality")),
                                     public_field(addr.get("freeform")),
                                     public_field(row["storefront"]) or public_field(row["chain"]),
                                     row["confidence"], primary["update_time"], ""])
    export_status(cache)
    with (cache / "upstream.csv.gz").open("wb") as out:
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as stream:
            stream.write((cache / "upstream.csv").read_bytes())
    print("Total", n, "candidates", len(emitted), "filters", counts)
    print("Status", status, "datasets", datasets)
    for brand in ("mcd", "kfc"):
        markets = {k[1]: v for k, v in countries.most_common() if k[0] == brand}
        print(brand, sum(markets.values()), len(markets), markets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    extract(parser.parse_args().cache)
