"""Check the frozen TR crosswalk and simulate the two local review files offline."""
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from tools.revised_points import BASE, QUESTIONS, candidates, evidence, master, omissions, reconcile
from tools.verify import expect, rows


def check():
    old = master()
    tr = {key for key, p in old.items() if p["country"] == "TR" and p["brand"] == "kfc"}
    anchors = {r["id"]: r["source_id"] for r in rows(BASE / "lineage.csv.gz")
               if r["id"] in tr and r["source"] == "osm" and r["disposition"] == "anchor"}
    checked = list(rows(HERE / "conflicts.csv"))
    expect({r["id"] for r in checked} == tr and len(tr) == len(checked) == 11, "base coverage")
    expect(Counter(r["decision"] for r in checked) == {"retain": 5, "hold": 1, "omit": 5},
           "unexpected decisions")
    for r in checked:
        evidence(r)
        expect(anchors[r["id"]] == "node/" + r["osm_node"] and not r["same_as"], r["id"])
        expect(bool(r["listing"]) == (r["decision"] != "omit"), r["id"])

    # Directory positions in review.csv order. Positions are specific to this snapshot.
    proposed = [1, 3, 4, 5, 6, 7, 9, 10, *range(12, 17), *range(18, 24), 25,
                *range(27, 44), 45, 47, 49, 50, 51]
    entries = proposed + [int(r["listing"]) for r in checked if r["listing"]] + [8, 11, 24]
    expect(sorted(entries) == list(range(1, 52)), "directory coverage")
    points = list(candidates(old, [HERE / "review.csv"], []))
    expect(len(points) == len(proposed) and all(p["action"] == "add" and p["country"] == "TR"
           and p["brand"] == "kfc" for p in points), "additions")
    combined = omissions(old, [HERE / "conflicts.csv"], QUESTIONS)
    removed = {k: v for k, v in combined.items() if k in tr}
    live = reconcile(old, removed, points)
    expect(set(removed) == {r["id"] for r in checked if r["decision"] == "omit"}
           and len(tr & live.keys()) == 6 and len(live) == len(old) + 37, "reconciliation")
    print("TR KFC: 11 old - 5 isolated + 42 proposed = 48, including 1 unresolved")


if __name__ == "__main__":
    check()
