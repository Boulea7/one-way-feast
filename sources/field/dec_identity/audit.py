"""Verify the common-page, shop-number and alternate-address decisions offline."""

import argparse
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))

from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, REMOVE, evidence, read
from tools.verify import distance, expect, rows

BASE = HERE.relative_to(ROOT).as_posix() + "/"
RECORD = ["id", "country", "brand", "lat", "lon", "address", "ref"]


def location(value):
    url = urlsplit(value)
    expect(url.scheme in ("http", "https") and url.hostname and not url.query and not url.fragment
           and not url.username and not url.password, "Only public paths are retained")
    return url.hostname.removeprefix("www."), unquote(url.path.strip("/")).lower()


def verify_links(points, lineage):
    # The URL alone is a lead. Retain rejected home-page matches and conflicting refs.
    pages = defaultdict(set)
    links, branches = {}, {}
    for v in read(HERE / "page-refs.csv", ["source_id", "id", "page", "updated_or_spider", "branch"]):
        sid = v["source_id"]
        expect(sid not in links and v["updated_or_spider"] and lineage.get(sid) == v["id"], sid)
        ref = location(v["page"])
        links[sid] = ref
        branches[sid] = v["branch"].strip().casefold()
        pages[ref].add(v["id"])
    expect(len(links) == 125, "Incomplete URL evidence")
    pending = {tuple(sorted((a, b))) for group in pages.values() for a, b in combinations(group, 2)
               if all(points[a][k] == points[b][k] for k in ("country", "brand"))}
    decisions, selected = Counter(), {}
    for row in read(HERE / "web-pairs.csv", ["a", "b", "source_a", "source_b", "decision"]):
        a, b = row["a"], row["b"]
        i, j = row["source_a"], row["source_b"]
        expect((a, b) in pending and [lineage[i], lineage[j]] == [a, b] and links[i] == links[j],
               f"Unmatched URL pair {a} / {b}")
        pending.remove((a, b))
        verdict = row["decision"]
        decisions[verdict] += 1
        if verdict in ("merge", "distinct"):
            expect(i.startswith("atp:") != j.startswith("atp:"), "Check the locator and map")
            selected[frozenset([a, b])] = verdict, links[i], j if i.startswith("atp:") else i
        elif verdict == "conflict":
            # An index page can also span different store numbers. Require a
            # branch URL in addition to a contradiction in the source records.
            host, path = links[i]
            prefix = {
                "mcdonalds.be": "nl/restaurants/", "mcdonalds.de": "de/restaurant/",
                "mcdonalds.pl": "restauracje/", "kfc.pt": "encontra-a-tua-kfc/",
                "mcdonalds.com": "us/en-us/location/", "order.kfc.co.za": "restaurants/",
            }.get(host)
            refs = {points[a]["ref"], points[b]["ref"]}
            names = {branches[i], branches[j]}
            expect(prefix and path.startswith(prefix) and len(path) > len(prefix)
                   and (len(refs) == 2 and "" not in refs or
                        host == "kfc.pt" and len(names) == 2 and "" not in names),
                   f"Missing branch conflict {a} / {b}")
    expect(not pending and decisions == dict(index=49, conflict=8, distinct=1, merge=23),
           "Check the partition of URL pairs")
    return selected


def words(value):
    plain = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", plain.lower())


def check_units(points, lineage):
    units = {}
    for v in read(HERE / "units.csv", ["source_id", "updated", "branch", "unit", "page"]):
        sid = v["source_id"]
        key = lineage.get(sid)
        expect(key in points and key not in units and points[key]["country"] == "PT"
               and v["updated"] and v["branch"].strip(), sid)
        host, path = location(v["page"])
        domain = "mcdonalds.pt" if points[key]["brand"] == "mcd" else "kfc.pt"
        expect(host == domain and path.rsplit("/", 1)[-1].removeprefix("kfc-") ==
               "-".join(words(v["branch"])), f"Portuguese branch {sid}")
        units[key] = v
    expect(len(units) == 9, "Portuguese unit evidence")
    return units


def match_unit(row, units):
    # Either side may carry the OSM shop number. The other side must
    # independently supply it for a merge based on a unit.
    pair = {row["id"], row["other"]}
    linked = pair.intersection(units)
    expect(len(linked) == 1, f"Unmatched unit evidence {pair}")
    key = linked.pop()
    v = units.pop(key)
    expect(location(v["page"]) == location(row["url"]), f"Branch mismatch {key}")
    if row["decision"] == "hold":
        branch = " ".join(words(v["branch"]))
        expect(all(" ".join(words(field)).startswith(branch) for field in (row["address"], row["other_address"]))
               and v["unit"] and v["unit"].removeprefix("Loja ") in row["reason"]
               and v["unit"].removeprefix("Loja ") not in row["address"] + row["other_address"],
               f"Unresolved unit {key}")
        return
    expect("https://www.openstreetmap.org/" + v["source_id"] in row["second_url"].split("|"), key)
    if row["basis"] == "铺号":
        def shop(value):
            m = re.search(r"(?:Loja|Lj)\.?\s*(\d[\d.-]*)", value, re.I)
            return m.group(1) if m else None

        numbers = [shop(row["address"]), shop(row["other_address"])]
        index = int(key == row["other"])
        if v["unit"]:
            code = shop(v["unit"])
            expect(code and numbers[index] in (None, code), f"Conflicting unit {key}")
            numbers[index] = code
        else:
            expect(v["branch"].casefold() == "ubbo", f"Missing shop number {key}")
        expect(numbers[0] and numbers[0] == numbers[1], f"Shop number mismatch {key}")
    else:
        expect(row["basis"] == "门牌" and not v["unit"], key)


def replay():
    points = {p["id"]: p for p in read(DATA / "revised/stops.csv", RECORD)}
    lineage = {r["source_id"]: r["id"] for r in rows(DATA / "lineage.csv.gz")
               if r["source"] in ("osm", "atp") and r["id"] in points}
    selected = verify_links(points, lineage)
    units = check_units(points, lineage)
    pairs, retained, holds = set(), set(), set()
    removed, extra = [], []
    merged, kept, status = set(), set(), Counter()
    for row in read(HERE / "decisions.csv", ["id", "other", "country", "brand", "metres", "address",
                                            "other_address", "decision", "basis", "locator", "reason",
                                            "url", "second_url"]):
        a, b = points[row["id"]], points[row["other"]]
        key, peer = a["id"], b["id"]
        pair = frozenset([key, peer])
        expect(pair not in pairs, f"Repeated decision {key} / {peer}")
        pairs.add(pair)
        verdict = row["decision"]
        status[verdict] += 1
        evidence(row)
        expect(key != peer and all(row[k] == a[k] == b[k] for k in ("country", "brand")), key)
        expect((row["address"], row["other_address"]) == (a["address"], b["address"]), key)
        expect(row["metres"] == f"{1000 * distance(a, b):.2f}", f"Pair offset {key}")
        if row["country"] == "PT":
            match_unit(row, units)
        if verdict == "hold":
            holds.add((a["country"], a["brand"]))
            if a["country"] == "MX":
                expect(all(words(p["address"])[-3:] == ["anillo", "periferico", "1911"] for p in (a, b))
                       and location(row["second_url"]) == ("kfc.com.mx", "stores/kfc_cabeza_de_juarez"),
                       "Periférico review")
        if verdict in ("hold", "distinct"):
            retained.update(pair)
        if row["basis"] == "店页":
            expected, url, osm = selected.pop(frozenset([key, peer]))
            expect(expected == verdict and location(row["url"]) == url, f"Website {key}")
            if verdict == "merge":
                expect(lineage[osm] == peer and a["ref"] == row["locator"]
                       and "https://www.openstreetmap.org/" + osm in row["second_url"].split("|"), key)
            else:
                expect({a["ref"], b["ref"]} == {"869", "1316"}, "Serris stores")
        if verdict == "merge":
            expect(key not in merged, key)
            merged.add(key)
            kept.add(peer)
            removed.append(dict(row, same_as=peer, action="omit", review_file=BASE + "decisions.csv"))
    expect(holds == {("PT", "mcd"), ("MX", "kfc")} and not retained & merged, "Retained pairs")
    expect(not selected and status == dict(merge=56, distinct=1, hold=2)
           and len(kept) == 52 and not kept & merged, "Check identity decisions")
    expect(Counter(points[k]["brand"] for k in merged) == dict(mcd=33, kfc=23), "Removal totals")
    for edit in read(HERE / "corrections.csv", ["id", "source_id", "city", "address", "name",
                                               "reason", "url", "second_url"]):
        key, sid = edit["id"], edit["source_id"]
        p = points[key]
        evidence(edit)
        if p["country"] == "PT":
            expect(key in units and units[key]["source_id"] == sid
                   and location(units[key]["page"]) == location(edit["url"]), f"Correction page {key}")
            units.pop(key)
        expect(key not in merged and lineage.get(sid) == key and
               any(edit[k] != p[k] for k in ("city", "address", "name")), f"Unchanged field {key}")
        flags = "fieldcheck|poi|check" + ("|access_unknown" if sid == "node/1602008162" else "")
        fix = dict(p, **{k: v for k, v in edit.items() if k != "id"})
        fix.update(action="edit", review_id=key, review_file=BASE + "corrections.csv",
                   source="atp" if sid.startswith("atp:") else "osm", precision="poi", flags=flags,
                   radius_m="", basis="分店目录、门牌与地图来源复核")
        extra.append(fix)
        removed.append(dict(fix, same_as=""))
    expect(not units and len(extra) == 5 and len(set(p["id"] for p in removed)) == 61, "Correction pairs")
    return extra, removed


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    additions, withdrawals = replay()
    for name, records, fields in [("extra", additions, EXTRA), ("remove", withdrawals, REMOVE)]:
        deliver(HERE / (name + ".csv"), csv_bytes(fields, [{k: p[k] for k in fields} for p in records]), args.write)
    print("81 common-page pairs, 56 duplicate IDs mapped to 52 retained stops, 5 metadata revisions")
