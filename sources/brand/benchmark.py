"""Compare the published market series with their same-date systemwide totals."""

from argparse import ArgumentParser
from collections import Counter
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Footnotes (a)–(f) in Restaurants by Market, plus geographic proxies for islands.
MCD_GROUPS = {
    "US": ("CU", "GU", "MP"),
    "AU": ("AS", "FJ", "NC", "PF", "WS"),
    "FR": ("MC",),
    "ES": ("AD", "GI"),
    "CH": ("LI",),
    "GB": ("IM", "JE"),
}
PARENTS = {area: parent for parent, areas in MCD_GROUPS.items() for area in areas}


def market_for(brand: str, country: str) -> str:
    """Return the approximate reporting market key. Unknown areas stay separate."""
    return PARENTS.get(country, country) if brand == "mcd" else country


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def compare_workbook(path, rows, first, total, digest):
    from openpyxl import load_workbook

    check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"Unexpected file: {path}")
    sheet = load_workbook(path, data_only=True)["Unit Summary Division & Market"]
    check(sheet[f"D{first - 3}"].value.strip() == "KFC", "Unexpected brand")
    counts = {}
    for name, _, owned, licensed, count in sheet.iter_rows(
        min_row=first, max_row=total - 1, min_col=2, max_col=6, values_only=True
    ):
        check(owned + licensed == count, name)
        if count:
            check(name not in counts, name)
            counts[name] = count
    check(sum(counts.values()) == sheet[f"F{total}"].value, "KFC workbook total")
    check(counts == {r["market"]: int(r["stores"]) for r in rows if r["brand"] == "kfc"},
          "KFC market mismatch")


def verify():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--q4-25", type=Path)
    parser.add_argument("--q3-26", type=Path)
    args = parser.parse_args()
    totals = read("global.csv")
    expected = {(r["brand"], r["as_of"]): int(r["stores"]) for r in totals}
    check(len(totals) == len(expected) == 4, "Duplicate or missing global total")
    check(expected == {("mcd", "2025-12-31"): 45356, ("kfc", "2025-12-31"): 33897,
                       ("mcd", "2026-09-30"): 46554, ("kfc", "2026-09-30"): 35421},
          "Unexpected global figure")
    previous = read("markets-2025.csv")
    latest = read("markets.csv")
    check([r for r in latest if r["brand"] == "mcd"] ==
          [r for r in previous if r["brand"] == "mcd"], "McDonald's baseline changed")
    for rows, kfc_n, kfc_date in [(previous, 149, "2025-12-31"), (latest, 152, "2026-09-30")]:
        counts = Counter()
        seen = set()
        for r in rows:
            key = r["brand"], r["country"]
            check(len(key[1]) == 2 and key not in seen and market_for(*key) == key[1], key)
            seen.add(key)
            check(int(r["stores"]) > 0 and r["source"].startswith("https://"), key)
            counts[r["brand"], r["as_of"]] += int(r["stores"])
        check(Counter(b for b, _ in seen) == {"mcd": 97, "kfc": kfc_n}, "Market counts")
        check(set(counts) == {("mcd", "2025-12-31"), ("kfc", kfc_date)}, "Unexpected period")
        for key, count in counts.items():
            check(expected[key] == count, key)
            print(*key, count)
    if args.q4_25:
        compare_workbook(args.q4_25, previous, 19, 181,
                         "38b5f15461fd40afff2451a9efba795740e2572c0154f7c407d82af6f103a3ac")
    if args.q3_26:
        compare_workbook(args.q3_26, latest, 7, 169,
                         "dfb3646a214907ce82e4c4d91665b656c33f60ed76d3184afbdf6a1841587bbd")


if __name__ == "__main__":
    verify()
