"""Check four decisions against the three v1.2.0 tables and the frozen raw data."""
from collections import defaultdict
from pathlib import Path
import sys

from shapely import from_wkt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from sources.field.amazon.audit import boundary
from tools import revised_points as rev
from tools.verify import distance, expect, rows

XI = "m-5d4eec72fb126"
NO = "m-2e653d0214ad0"
MX = "k-7057f6ebcdf65"
BR = "k-59e4dcb759da5"


def audit():
    old = rev.master()
    ids = {XI, NO, MX, BR}
    groups = {rev.feature(r): r["id"] for r in rows(rev.BASE / "lineage.csv.gz") if r["id"] in ids}
    raw = defaultdict(dict)
    for r in rows(rev.BASE / "inputs/world.csv.gz"):
        key = groups.get(rev.feature(r))
        if key:
            raw[key][r["source"]] = r
    for key in ids:
        roles = {"fsq", "overture"} | ({"atp"} if key == NO else set())
        expect(raw[key].keys() == roles, key)
        left, right = raw[key]["fsq"], raw[key]["overture"]
        if key != NO:
            expect(distance(left, right) == 0 and left["address"] == right["address"], key)
    # One address, two locations. The old ID should carry the better landmark.
    match, = rows(HERE / "identity.csv")
    proposal, = (p for p in rev.from_review(rev.SRC / "cnmalls/review.csv", old)
                 if p["id"] == match["proposal"])
    expect(proposal["nearest_id"] == XI and proposal["source_id"] == "way/1264317253" and
           raw[XI]["fsq"]["address"] == "长乐西路218号", XI)
    delta = distance(proposal, old[XI])
    expect(abs(delta - 1.060727) < .000001, XI)
    rev.reidentify([proposal], old, HERE / "identity.csv")
    expect(proposal["id"] == XI and proposal["action"] == "move" and
           "西北商贸中心" in proposal["address"], XI)
    rev.validate(dict(proposal, review_file='sources/cnmalls/review.csv'))
    # The longitude fails independently of whether the other branch is the same shop.
    conflict, = rows(HERE / "conflicts.csv")
    west = -(98 + 36/60)
    expect(conflict["id"] == MX and conflict["decision"] == "omit" and not conflict["same_as"] and
           old[MX]["city"] == "Reynosa" and float(old[MX]["lon"]) < west, MX)
    outside = distance(old[MX], dict(old[MX], lon=west))
    expect(66 < outside < 67, MX)
    edit, restored = rev.candidates(old, [HERE / "review.csv"], [])
    for r in (edit, restored):
        rev.validate(r)
    expect(edit["id"] == NO and edit["action"] == "edit" and distance(edit, old[NO]) == 0 and
           rev.feature(edit) == rev.feature(raw[NO]["atp"]) and old[NO]["ref"] == "92" and
           edit["address"] == raw[NO]["overture"]["address"] == "Tuvenbøygen 2", NO)
    for source in ("fsq", "overture"):
        p = raw[NO][source]
        expect(p["city"] == edit["city"] == "Notodden" and distance(p, edit) < .07, NO)
    expect(restored["review_id"] == BR and restored["action"] == "add" and BR not in old and
           rev.feature(restored) == rev.feature(raw[BR]["fsq"]) and
           distance(restored, raw[BR]["fsq"]) == 0 and "1762" in raw[BR]["fsq"]["address"], BR)
    previous, = (r for r in rows(HERE.parent / "amazon/review.csv") if r["review_id"] == BR)
    expect(previous["decision"] == "hold" and rev.feature(restored) == rev.feature(previous), BR)
    area, = rows(HERE / "geometry.csv")
    expect(area["source_id"] == "way/46553966" and "Sumaúma" in area["name"], BR)
    boundary_m = boundary(restored, from_wkt(area["wkt"]))
    expect(boundary_m == "34.39", BR)
    nearest = min((distance(restored, p), p["id"]) for p in old.values() if p["brand"] == "kfc")
    expect(nearest[0] > 1100, BR)
    print(f"Xi'an {1000*delta:.3f} m. Notodden, text only. Reynosa {outside:.3f} km west.")
    print(f"Manaus {boundary_m} m inside the mall, {nearest[0]:.3f} km to {nearest[1]}.")


if __name__ == "__main__":
    audit()
