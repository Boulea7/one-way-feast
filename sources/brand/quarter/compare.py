"""Compare the reviewed stop IDs with market counts for 30 September 2026."""

import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BRAND = HERE.parent
DATA = BRAND.parents[1] / "data"
EDITIONS = {"revised": "comparison.csv", "fieldcheck": "fieldcheck.csv"}
sys.path.insert(0, str(BRAND))
from benchmark import MCD_GROUPS, market_for  # noqa: E402

DATE = "2026-09-30"
MCD = "https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm"
KFC = "https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx"
PROXIES = set("AG BQ GB KN KR KY MP PS SX TT VC".split())
UNMATCHED = {"AD": "Andorra", "NO": "Norway", "IM": "Isle of Man", "JE": "Jersey"}
FIELDS = "brand scope country market snapshot benchmark difference as_of mapping source".split()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def quarterly(name):
    return [r for r in rows(BRAND / name) if r["as_of"] == DATE]


def by_brand(name):
    items = quarterly(name)
    require(len(items) == 2 and all(r["source"].startswith("https://") for r in items), name)
    return {r["brand"]: r for r in items}


def compute(edition):
    folder = DATA / edition
    totals = by_brand("global.csv")
    mainland = by_brand("mainland.csv")
    require(all(not r["country"] for r in totals.values()), "Global scope")
    require(all(r["country"] == "CN" for r in mainland.values()), "Mainland scope")
    require({k: int(r["stores"]) for k, r in totals.items()} ==
            {"kfc": 34906 + 515, "mcd": 44630 + 1924}, "10-Q totals")
    require({k: int(r["stores"]) for k, r in mainland.items()} ==
            {"kfc": 11749 + 2558, "mcd": 8395}, "Mainland disclosures")
    kfc = [r for r in quarterly("markets.csv") if r["brand"] == "kfc"]
    require(len(kfc) == 152 and all(r["source"] == KFC for r in kfc), "KFC P9 table")
    mcd = list(rows(HERE / "mcd.csv"))
    other = [int(r["stores"]) for r in mcd if not r["country"]]
    named = [r for r in mcd if r["country"]]
    require(len(named) == 16 and other == [1674, 6449], "Exhibit 99.2, p. 12")
    named_counts = {r["country"]: int(r["stores"]) for r in named}
    require(named_counts["US"] == 13821, "U.S.")
    require(sum(named_counts[k] for k in "FR CA GB DE AU IT ES PL".split()) + other[0]
            == 10986, "International Operated Markets")
    require(sum(named_counts[k] for k in "CN JP BR PH IN SA TW".split()) + other[1]
            == 21747, "International Developmental Licensed Markets")

    count = {"mcd": Counter(), "kfc": Counter()}
    ids = set()
    for r in rows(folder / "stops.csv"):
        b, c = r["brand"], r["country"]
        require(r["id"] and r["id"] not in ids and len(c) == 2, r["id"])
        ids.add(r["id"])
        count[b][market_for(b, c)] += 1
    routes = json.loads((folder / "summary.json").read_text(encoding="utf-8"))["routes"]
    count["both"] = count["mcd"] + count["kfc"]
    for b, grouped in count.items():
        require(sum(grouped.values()) == routes[b]["stops"], f"Stop count for {b}")

    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)

    def emit(b, scope, code, name, n, official, mapping, source):
        delta = n - official if official is not None else None
        writer.writerow([b, scope, code, name, n, official, delta, DATE, mapping, source])

    references = []
    for b, markets, url in [("kfc", kfc, KFC), ("mcd", named, MCD)]:
        left = count[b].copy()
        reported = {r["country"]: int(r["stores"]) for r in markets}
        require(len(reported) == len(markets) and all(len(c) == 2 and n > 0
                for c, n in reported.items()), f"Unique markets for {b}")
        require(reported["CN"] == int(mainland[b]["stores"]), f"China for {b}")
        residual = int(totals[b]["stores"]) - sum(reported.values())
        require(residual == (sum(other) if b == "mcd" else 0), f"Global reconciliation for {b}")
        for r in sorted(markets, key=lambda row: row["country"]):
            c = r["country"]
            kind = "direct"
            if b == "mcd" and c in MCD_GROUPS:
                kind = "grouped"
            elif b == "kfc" and c in PROXIES:
                kind = "proxy"
            references.append([c, b, reported[c], kind])
            emit(b, "market", c, r["market"], left.pop(c, 0), reported[c], kind, url)
        if b == "mcd":
            # The interim filing does not identify the markets in each Other subtotal.
            emit(b, "other", "", "Other markets", sum(left.values()), residual, "aggregate", url)
        else:
            expected = {"IM", "JE"} if edition == "revised" else set(UNMATCHED)
            require(set(left) == expected, f"Check unmatched KFC areas: {sorted(left)}")
            for c, n in sorted(left.items()):
                emit(b, "unmatched", c, UNMATCHED[c], n, None, "unmatched", url)

    for b, grouped in count.items():
        brands = ["mcd", "kfc"] if b == "both" else [b]
        world = sum(int(totals[k]["stores"]) for k in brands)
        cn = sum(int(mainland[k]["stores"]) for k in brands)
        world_url = "|".join(totals[k]["source"] for k in brands)
        cn_url = "|".join(mainland[k]["source"] for k in brands)
        n = sum(grouped.values())
        emit(b, "global", "", "Global", n, world, "aggregate", world_url)
        emit(b, "mainland", "CN", "Mainland China", grouped["CN"], cn, "aggregate", cn_url)
        emit(b, "outside_mainland", "", "Outside mainland China", n - grouped["CN"],
             world - cn, "aggregate", world_url + "|" + cn_url)
    # Only the financial baseline is shared across editions. The atlas counts its own IDs.
    reference = dict(asOf=DATE, sources={"mcd": MCD, "kfc": KFC}, groups=MCD_GROUPS,
                     markets=references, otherMcd=sum(other))
    return {
        EDITIONS[edition]: output.getvalue().encode("utf-8"),
        "quarter.json": (json.dumps(reference, separators=(",", ":")) + "\n").encode("utf-8"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", choices=EDITIONS, default="revised")
    parser.add_argument("--write", action="store_true", help="regenerate the selected CSV and quarter.json")
    args = parser.parse_args()
    for name, result in compute(args.edition).items():
        path = HERE / name
        if args.write and (not path.exists() or path.read_bytes() != result):
            path.write_bytes(result)
        require(path.read_bytes() == result, f"{name} differs from recalculation")
        print(f"{DATE}: {name} verified")
