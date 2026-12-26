"""Audit the Hong Kong KFC crosswalk. Optional checks use a private licence cache."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
from io import StringIO
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from statistics import median
import xml.etree.ElementTree as ET

import shapely

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
HARBOUR = HERE.parent / "harbour"
GOV = "https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-"
DINING = GOV + "restaurant-licences"
OTHER = GOV + "food-licences"
OSM = "https://www.openstreetmap.org/"
KOWLOON = "k-aa952317035e6"
OVERRIDES = {
    "251": "https://www.festivalwalk.com.hk/en/shop/kfc",
    "313": "https://www.asiaworld-expo.com/zh-tc/our-services/food-beverage/kfc/",
    "7752": "https://www.chifulandmark.com/ct/dining",
}
FIELDS = ("id brand lat lon country city address name source source_id url precision reason "
          "basis action flags ref licence second_url").split()


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def point(d, prefix=""):
    return float(d[prefix+"lon"]), float(d[prefix+"lat"])


def gap_m(a, b):
    x, y, u, v = map(radians, (*a, *b))
    h = sin((y-v)/2)**2 + cos(y)*cos(v)*sin((x-u)/2)**2
    return 12742017.6 * asin(sqrt(min(1, h)))


def save(name, fields, items, write):
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(items)
    data = buf.getvalue().encode()
    path = HERE / name
    if write:
        path.write_bytes(data)
    assert path.read_bytes() == data, name


def government(cache):
    """No government coordinates are used to construct the route."""
    xml, refs = {}, {}
    for name in ("restaurants.xml", "other.xml"):
        tree = ET.parse(cache / name)
        assert tree.findtext("GENERATION_DATE") == "2026-12-26"
        for item in tree.findall(".//LP"):
            code = item.findtext("LICNO")
            if "肯德基" in item.findtext("SS", "").replace(" ", ""):
                assert code not in xml
                xml[code] = sha256(item.findtext("ADR").encode()).hexdigest()
            if code == "3861825513":
                assert item.findtext("SS") == "棋子" and "546" in item.findtext("ADR")
    for prefix in ("public", "other"):
        for p in cache.glob(prefix + "_*.json"):
            for x in json.loads(p.read_bytes())["features"]:
                prop = x["properties"]
                code = prop["SEARCH02_TC"]
                if code in xml:
                    assert code not in refs
                    assert "肯德基" in prop["NSEARCH03_TC"].replace(" ", "")
                    refs[code] = (float(prop["LONGITUDE"]), float(prop["LATITUDE"]))
    assert len(refs) == 81 and refs.keys() == xml.keys()
    return refs, xml


def audit(write, reproject, cache):
    old = {x["id"]: x for x in rows(DATA / "stores.csv") if x["country"] == "HK" and x["brand"] == "kfc"}
    assert len(old) == 106
    controls = {(x["source"], x["source_id"]): x for x in rows(DATA / "lineage.csv.gz")
                if x["disposition"] == "anchor" and x["id"] in old}
    raw = [x for x in rows(DATA / "inputs/world.csv.gz") if x["geo_country"] == "HK"]
    anchors = {controls[k]["id"]: x for x in raw if (k := (x["source"], x["source_id"])) in controls}
    assert old.keys() == anchors.keys()
    assert all(point(r) == point(anchors[k]) for k, r in old.items())
    atp = {r["ref"]: k for k, r in anchors.items() if r["source"] == "atp"}
    assert len(atp) == 96
    estimates = list(rows(HERE / "licences.csv"))
    assert len(estimates) == len({d["licence"] for d in estimates}) == 81
    pairs = {r["ref"]: r["keep_id"] for r in rows(HARBOUR / "pairs.csv")}
    assert len(pairs) == 9
    pairs["1246"] = KOWLOON
    omitted = {r["ref"] for r in rows(HARBOUR / "conflicts.csv")
               if r["decision"] == "omit" and not r["same_as"]}
    assert {d["ref"] for d in estimates} == atp.keys() - omitted
    assert {d["ref"] for d in estimates if d["licence"].startswith("29")} == OVERRIDES.keys()
    assert {r["ref"]: r["licence"] for r in rows(HARBOUR / "pairs.csv") if r["licence"]} == {
        d["ref"]: d["licence"] for d in estimates if d["ref"] in pairs.keys() - {"251", "1246"}}

    if reproject:
        from coord_convert.transform import gcj2wgs, bd2wgs
    if cache:
        refs, xml = government(cache)
        assert refs.keys() == {d["licence"] for d in estimates}
    shapes = {r["address"]: shapely.from_wkt(r["wkt"]) for r in rows(HERE / "buildings.csv")}
    out, distances, adjusted = [], [], []
    names = {"945": "KFC · 富雅花園", "1086": "KFC · 頌安商場"}
    # FEHD English ADR, matched on licence number. ATP differs on these units
    # and the spelling of Harcourt Road. Keep the road number for Yuen Long.
    addresses = {
        "2294809253": "Shops 065-070, G/F, Yuen Long Plaza, 249-251 Castle Peak Road, Yuen Long",
        "2262257705": "Shop A, G/F, 38 Shantung Street, Mongkok, Kowloon",
        "2218818431": "Unit B of Shop 42-68, Ground Floor, Admiralty Centre, 18 Harcourt Road, Hong Kong",
    }
    assert addresses.keys() <= {d["licence"] for d in estimates}
    for d in estimates:
        ref, code = d["ref"], d["licence"]
        a = atp[ref]
        p = anchors[a]
        original, fit = point(p), point(d, "estimate_")
        if reproject:
            assert gap_m(fit, gcj2wgs(*original)) < .01, ref
        if cache:
            assert xml[code] == d["address_sha256"], code
            assert round(gap_m(original, refs[code])) == int(d["original_gap_m"]), code
            assert round(gap_m(fit, refs[code])) == int(d["estimate_gap_m"]), code
        distances.append(int(d["original_gap_m"]))
        adjusted.append(int(d["estimate_gap_m"]))
        assert adjusted[-1] < distances[-1] and 535 < gap_m(original, fit) < 657
        key = pairs.get(ref, a)
        anchor = anchors[key]
        paired = ref in pairs
        if paired:
            assert anchor["source"] == "osm" and point(anchor) == point(old[key])
        if ref == "1246":
            for xy in [point(anchor), fit]:
                assert shapes["555"].contains(shapely.Point(xy))
                assert not shapes["546-548"].covers(shapely.Point(xy))
        action = "edit" if paired else "move"
        precision = "poi" if paired else "block"
        url = OTHER if ref in OVERRIDES else DINING
        licence = "食物业处所" if ref in OVERRIDES else "食肆"
        note = ("沿用地图点，用配对的分店资料核对地址。" if paired else
                "按本批坐标的偏移规律估算，未核实店门。")
        if ref == "1246":
            note = "地图点位于彌敦道 555 号九龍行。旧地址 546–548 号在对街，已停业。"
        if ref == "292":
            note = "地图点在家维商场，旧地址误写为另一处训练设施。"
        if ref == "313":
            note = "场馆注明只在特定活动开放。坐标按同批偏移估算。"
        if ref in ("270", "251"):
            note = "沿用商场内的地图点，补充分店地址。"
        out.append(dict(id=key, brand="kfc", country="HK", city="香港",
                        lat=old[key]["lat"] if paired else d["estimate_lat"],
                        lon=old[key]["lon"] if paired else d["estimate_lon"],
                        address=addresses.get(code, p["address"]), name=names.get(ref, p["name"].split(" | ")[0]),
                        source=anchor["source"], source_id=anchor["source_id"],
                        url=OVERRIDES.get(ref, url), precision=precision, reason=note,
                        basis=f"香港食环署 · {licence}牌照 {code} · 分店 {ref}", action=action,
                        flags="revised|"+precision+("" if paired else "|inferred")+("|event" if ref == "313" else ""),
                        ref=ref, licence=code, second_url=url if ref in OVERRIDES else OSM+anchor["source_id"]
                        if paired else "https://www.alltheplaces.xyz/"))
    assert (median(distances), median(adjusted)) == (600, 40)
    assert Counter(x["action"] for x in out) == {"move": 71, "edit": 10}
    assert {r["id"] for r in out} == old.keys() - {atp[k] for k in omitted | pairs.keys()}
    withdrawn = [dict(id=atp["1246"], decision="omit", same_as=KOWLOON,
                      reason="九龍行 555 号只计一次，保留楼内 OSM 节点并更正旧地址。",
                      url=OSM+"way/695023081", second_url="https://www.openrice.com/en/hongkong/"
                      "r-kentucky-fried-chicken-yau-ma-tei-american-r26374")]
    save("corrections.csv", FIELDS, out, write)
    save("conflicts.csv", list(withdrawn[0]), withdrawn, write)
    print(f"{len(out)} verified pairs. 71 estimated positions, 10 existing OSM anchors.")
    print(f"Median separation from the same licence: {median(distances)} to {median(adjusted)} metres.")
    if reproject:
        for brand in ("kfc", "mcd"):
            ref_points = [point(x) for x in raw if x["source"] == "osm" and x["brand"] == brand]
            before = [point(x) for x in raw if x["source"] == "atp" and x["brand"] == brand]
            after = [gcj2wgs(*v) for v in before]
            counts = [sum(min(gap_m(p, q) for p in ref_points) <= 60 for q in group)
                      for group in (before, after, [bd2wgs(*p) for p in before])]
            assert counts == ([0, 24, 1] if brand == "kfc" else [156, 2, 2])
            print(brand, len(before), "within 60 m of a same-brand OSM location", counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--reproject", action="store_true", help="Requires coord-convert 0.2.1")
    parser.add_argument("--cache", type=Path, help="Recheck the dated FEHD XML and CSDI WFS snapshots")
    args = parser.parse_args()
    audit(args.write, args.reproject, args.cache)
