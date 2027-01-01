"""Verify the per-page name index offline. --cache also checks the parsed public pages."""
import argparse
import base64
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import Directory, counts, url
from tools.verify import expect

FILE = HERE / "notice-lookup.csv"
FIELDS = "city page row name_sha256 link_codes".split()
EVIDENCE = ("blank", "east", "extra", "first", "gallery_m", "north", "recheck", "west", "yellow",
            "planet", "szm", "cross", "sites", "direct", "binjiang", "shvenues", "counter")


def table(f):
    with f.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def from_cache(cache):
    index = Directory(cache, False)
    cities = {r['city']:r for r in table(HERE/"disclosures.csv")}
    expect(set(index.get()['cities']) == set(cities), "City list")
    out = io.StringIO(newline='')
    w = csv.writer(out, lineterminator='\n')
    w.writerow(FIELDS)
    for city, item in cities.items():
        pages = int(item['pages'])
        contents = []
        for pg in range(1, pages+1):
            obj = index.get(city, pg)
            expect(obj["last"] == pages and obj["url"] == url(city, pg), "Page number")
            for i, (digest, _, n) in enumerate(obj['rows'], 1):
                w.writerow([city, pg, i, digest, n])
            contents.extend(obj['rows'])
        check = sha256(json.dumps(contents, separators=(",", ":")).encode()).hexdigest()
        expect(check == item['digest'] and all(v == int(item[k]) for k,v in counts(contents).items()), city)
    return out.getvalue().encode('utf-8')


def index_data():
    """Pack 32 bytes per row and keep ambiguous row numbers separate. Index order follows disclosures()."""
    report = table(HERE/"disclosures.csv")
    names = defaultdict(list)
    issues, counts_by_city, positions = Counter(), Counter(), {}
    for r in table(FILE):
        city, pg, i, count = r["city"], int(r["page"]), int(r["row"]), int(r["link_codes"])
        dst = names[city]
        expect((pg,i) == (len(dst)//10+1,len(dst)%10+1) and count>=1, "Non-consecutive notices")
        digest = bytes.fromhex(r['name_sha256'])
        expect(len(digest) == 32 and r['name_sha256'] == digest.hex(), "Invalid name fingerprint")
        positions[city,pg,i] = r['name_sha256']
        dst.append((digest,count))
        counts_by_city[city] += 1
        issues[city] += int(count > 1)
    expect(set(names) == {r['city'] for r in report}, 'Missing or unexpected cities')
    packed = bytearray()
    ambiguous = []
    keys = {}
    for r in sorted(report, key=lambda a:-int(a["rows"])):
        city = r['city']
        expect(issues[city]==int(r['ambiguous']) and counts_by_city[city]==int(r['rows']), city)
        expect(len({k for k,_ in names[city]}) == int(r['names']), 'Distinct names in '+city)
        for i,(digest,n) in enumerate(names[city]):
            key = len(packed)//32
            keys[city, i//10+1, i%10+1] = key
            if n > 1:
                ambiguous.append(key)
            packed.extend(digest)
    total = json.loads((HERE/"disclosures.json").read_text())
    expect(len(packed)==32*total['rows'] and len(set(positions.values()))==total['names']
           and len(ambiguous)==total['ambiguous'], 'Lookup totals')
    refs = {}
    for area in EVIDENCE:
        folder = HERE.parent/"field"/("dec_"+area)
        added = {p['id']:p for p in table(folder/"extra.csv") if p['brand']=='mcd'}
        for r in table(folder/"evidence.csv"):
            if not r.get('notice_name_sha256'):
                continue
            city = r.get("city") or added[r['id']]['city']
            point = city, int(r["notice_page"]), int(r["notice_row"])
            expect(positions.get(point) == r["notice_name_sha256"], "Notice changed for "+r['id'])
            expect(keys[point] not in refs and r['id'] in added, "Repeated or missing note")
            refs[keys[point]] = r['id']
    # Two corrections of mixed-source addresses can also be linked by
    # exact current disclosure names and the historical shop and street.
    corrected = {p["id"]: p for p in table(HERE.parent / "field/dec_pairs/addresses.csv")}
    for uid, city, page, row, shop, address in [
        ("m-2584dbcaa1b97", "上海市", 29, 6, "龙腾大道", "龙腾大道 2121 号"),
        ("m-70b27eb56697f", "北京市", 6, 8, "朝外", "昆泰国际中心 2728"),
    ]:
        pos = city, page, row
        digest = sha256(("麦当劳" + city[:-1] + shop + "餐厅").encode()).hexdigest()
        r = corrected[uid]
        expect(r["city"] == city and r["name"] == "麦当劳 · " + shop and address in r["address"]
               and positions[pos] == digest and keys[pos] not in refs, "Unexpected corrected address " + uid)
        refs[keys[pos]] = uid
    # Anchor the five accepted shake-list venues, including the warning on
    # Tianjin's ambiguous link. No link is inferred from a map distance.
    by_item = {r["item"]: r for r in table(HERE.parent/"field/dec_shakes/screen.csv") if r["stage"] == "site"}
    for p in table(HERE.parent/"field/dec_venues/extra.csv"):
        if p["brand"] != "mcd":
            continue
        r = by_item.pop(p["review_id"].removeprefix("shake-"))
        city = r["city"]
        pos = city, int(r["page"]), int(r["row"])
        digest = sha256(("麦当劳" + city[:-1] + r["branch"] + "餐厅").encode()).hexdigest()
        expect(city == p["city"] and positions.get(pos) == digest and p["name"] == "麦当劳 · " + r["branch"]
               and keys[pos] not in refs, "Unverified venue notice " + p["id"])
        refs[keys[pos]] = p["id"]
    expect(not by_item, "Missing shake venue")
    # Older batches used a common review.csv, and the two recent OSM
    # restaurants stored the notice page in the URL. Link by exact source
    # feature, then re-check the same official row in the current snapshot.
    from urllib.parse import parse_qs, urlsplit
    anchors = refs.copy()
    geo = defaultdict(set)
    for edition in ("records", "updates", "revised", "fieldcheck"):
        for p in table(ROOT/"data"/edition/"extra.csv"):
            if p["brand"]=="mcd" and p["country"]=="CN":
                geo[p["city"],p["source_id"]].add(p["id"])
    surveys = ("cnroad", "cnmalls", "field/chinam", "field/cnextra", "field/highway",
               "field/dec_china", "field/dec_osm")
    for survey in surveys:
        for r in table(HERE.parent/survey/"review.csv"):
            if r["decision"] not in ("propose", "mall_building", "neighbour", "add"):
                continue
            digest = r.get("notice_name_sha256")
            if not digest:
                continue
            page = r.get("notice_page") or parse_qs(urlsplit(r["url"]).query).get("page", ["1"])[0]
            pos = r["city"], int(page), int(r["notice_row"])
            expect(positions.get(pos)==digest, f"{survey} row changed: {pos}")
            ids = geo[r["city"],r["source_id"]]
            expect(len(ids)==1 and keys[pos] not in anchors, f"Ambiguous map link: {pos}")
            anchors[keys[pos]] = next(iter(ids))
            if survey.startswith("field/dec_"):
                refs[keys[pos]] = anchors[keys[pos]]
    expect(len(set(refs.values()))==len(refs)==405, 'Missing note references')
    expect(len(set(anchors.values()))==len(anchors)==502, 'Missing map references')
    return dict(digests=base64.b64encode(packed).decode('ascii'), multi=ambiguous,
                notes=refs, stops=anchors)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path)
    cli.add_argument("--write",action="store_true")
    args = cli.parse_args()
    if args.write and not args.cache:
        cli.error("--write requires --cache")
    if args.cache:
        data = from_cache(args.cache)
        if args.write:
            FILE.write_bytes(data)
        expect(data==FILE.read_bytes(),"Notice lookup differs from the parsed pages")
    v = index_data()
    print(len(base64.b64decode(v['digests']))//32, "notice rows,", len(v["multi"]), "ambiguous,",
          len(v['notes']), "linked edits,", len(v['stops']), "linked stops")


if __name__=="__main__":
    main()
