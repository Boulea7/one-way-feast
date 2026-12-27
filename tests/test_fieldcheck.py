"""Small open paths with a shared site, covering both the CSV join and report checks."""
import csv
from decimal import Decimal
import json

import pytest

from solver.revised_path.audit import verify
from tools import fieldcheck as fc
from tools.revised_summary import percent


def save(path, fields, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def point(n, **changes):
    brand = "mcd" if n % 2 else "kfc"
    item = dict(id=f"{brand[0]}-{n:013x}", brand=brand, country="GB", lat="0", lon=str(n),
                name=f"Test {n}", city="Town", address=str(n), source="osm", source_id=f"node/{n+1}",
                reason="survey", url=f"https://example.org/{n}", basis="directory", precision="poi",
                flags="fieldcheck|poi", action="add")
    item.update(changes)
    return item


def products(folder, points):
    # In this fixture all sites lie in order on one short arc. Its endpoint distance
    # is an exact lower bound. Reuse the solver's independent interval audit.
    audits, proof, lengths = [], {}, {}
    for b in fc.BRANDS:
        selected = {p["id"]: p for p in points if b in (p["brand"], "both")}
        table, last, km = [], None, 0.
        for key, p in selected.items():
            leg = fc.distance(last, p) if last else 0.
            km += leg
            table.append(dict(seq=len(table)+1, id=key, leg_km=f"{leg:.9f}", total_km=f"{km:.9f}"))
            last = p
        path = folder / f"{b}.csv"
        save(path, table[0].keys(), table)
        row = verify(path, selected, list(selected))
        audits.append(json.dumps({b: row}))
        low, high = lengths[b] = tuple(map(Decimal, row["route_interval_km"]))
        proof[b] = dict(n=len(selected), lower_km=str(low), route_ceiling_km=str(high),
                        route_sha256=row["route_sha256"], gap_ceiling_pct=percent(high-low, low, True))
    a, b = map(sum, zip(lengths["kfc"], lengths["mcd"]))
    low, high = lengths["both"]
    proof["optimal_saving_pct"] = [percent(a-high, a, False), percent(b-low, b, True)]
    (folder / "bounds.json").write_text(json.dumps(proof))
    (folder / "audit.jsonl").write_text("\n".join(audits) + "\n")


@pytest.fixture
def edition(tmp_path, monkeypatch):
    previous, folder = tmp_path/"previous", tmp_path/"fieldcheck"
    previous.mkdir()
    folder.mkdir()
    monkeypatch.setattr(fc, "BASE", tmp_path)
    points = [point(n, action="carry", precision="reference") for n in range(6)]
    # One reviewed stop was already absent from the original film.
    save(tmp_path/"stores.csv", ["brand", "country"], points[:-1])
    save(tmp_path/"markets.csv", ["brand", "country", "snapshot"],
         [dict(brand="kfc", country="GB", snapshot=3), dict(brand="mcd", country="GB", snapshot=2)])
    save(previous/"stops.csv", fc.COLUMNS, points)
    save(folder/"extra.csv", fc.EXTRA, [])
    save(folder/"remove.csv", fc.REMOVE, [])
    return previous, folder, points


@pytest.mark.parametrize("bom", [False, True])
def test_round_trip_and_deltas(edition, bom):
    previous, folder, old = edition
    extra = [point(0, action="edit", address="=1+1"), point(1, action="move", lon="1.5"),
             point(6, lon="3", country="JE"), point(7), point(8, id="add-0000000000008")]
    save(folder/"extra.csv", fc.EXTRA, extra)
    save(folder/"remove.csv", fc.REMOVE,
         [*extra[:2], point(4, action="omit", same_as=old[2]["id"])])
    if bom:
        for name in ("extra.csv", "remove.csv"):
            file = folder / name
            file.write_bytes(b"\xef\xbb\xbf" + file.read_bytes())
    products(folder, [*extra[:2], old[2], old[3], extra[2], old[5], *extra[3:]])
    result = fc.build(folder, True, previous)
    assert result == fc.build(folder, False, previous)
    assert result["revision"]["actions"] == {"add": 3, "omit": 1, "move": 1, "edit": 1}
    assert result["revision"]["same_as"] == 1
    assert result["revision"]["median_shift_m"] == 55597.54
    routes = result["routes"]
    assert routes["kfc"]["additional_points"] == {"GB": 1}  # Jersey grouped with the UK.
    assert routes["mcd"]["additional_points"] == {"GB": 2}
    assert routes["both"]["additional_points"] == {"GB": 2, "JE": 1}
    assert routes["both"]["co_located"] == 1 and routes["both"]["sites"] == 7
    with (folder/"stops.csv").open(encoding="utf-8-sig", newline="") as stream:
        table = list(csv.DictReader(stream))
    assert list(table[0]) == fc.COLUMNS and table[0]["address"] == "'=1+1"
    assert table[4]["sources"] == "osm" and table[4]["ref"] == "node/7"
    assert (table[4]["single_seq"], table[4]["both_seq"], float(table[4]["both_leg_km"])) == ("3", "5", 0)
    assert old[4]["id"] not in {r["id"] for r in table}
    (folder/"stops.csv").write_bytes(b"stale")
    with pytest.raises(ValueError, match="Stale file"):
        fc.build(folder, False, previous)
    assert (folder/"stops.csv").read_bytes() == b"stale"


def test_empty_batch_and_stale_audit(edition):
    previous, folder, old = edition
    products(folder, old)
    summary = fc.build(folder, True, previous)
    assert summary["revision"]["actions"] == {}
    assert summary["routes"]["both"]["additional_points"] == {"GB": 1}
    audit = folder/"audit.jsonl"
    first, *rest = audit.read_text().splitlines()
    bad = json.loads(first)
    bad["kfc"]["geometry"]["pass_through_sites"] = 1
    audit.write_text("\n".join([json.dumps(bad), *rest]))
    with pytest.raises(ValueError, match="geometry"):
        fc.build(folder, False, previous)


@pytest.mark.parametrize("field", ["seq", "total_km", "leg_km"])
def test_reject_stale_distances_even_with_matching_hash(edition, field):
    from tools.editions import digest
    previous, folder, old = edition
    products(folder, old)
    path = folder/"both.csv"
    table = list(fc.rows(path))
    table[1][field] = "12345"
    save(path, table[0].keys(), table)
    proof = json.loads((folder/"bounds.json").read_text())
    report = json.loads((folder/"audit.jsonl").read_text().splitlines()[-1])["both"]
    proof["both"]["route_sha256"] = report["route_sha256"] = digest(path)
    (folder/"bounds.json").write_text(json.dumps(proof))
    with pytest.raises(ValueError, match="Invalid both leg 2"):
        fc.route(folder, "both", {p["id"]: p for p in old}, report)


@pytest.mark.parametrize("extra,removed", [
    ([point(6), point(6)], []), ([point(0)], []), ([point(0, action="move")], [point(0, action="move")]),
    ([point(0, action="edit", lon="1")], [point(0, action="edit")]),
    ([point(6, lat="nan")], []), ([point(6, id="m-0000000000006")], []),
    ([], [point(0, action="edit")]), ([], [point(6, action="omit")]),
    ([], [point(0, action="omit", same_as=point(1)["id"])]),
])
def test_reject_invalid_updates(edition, extra, removed):
    previous, folder, _ = edition
    save(folder/"extra.csv", fc.EXTRA, extra)
    save(folder/"remove.csv", fc.REMOVE, removed)
    with pytest.raises(ValueError):
        fc.merge(folder, previous)

@pytest.mark.parametrize("moved_country", [False, True])
def test_spelling_edit_keeps_shop_reference_only_within_the_same_country(edition, moved_country):
    previous, folder, old = edition
    old[2].update(region="North", sources="osm|fsq", ref="1796", flags="near|inferred")
    save(previous/"stops.csv", fc.COLUMNS, old)
    fix = point(2, action="edit", address="Unit 102", country="IE" if moved_country else "GB")
    save(folder/"extra.csv", fc.EXTRA, [fix])
    save(folder/"remove.csv", fc.REMOVE, [fix])
    active, _ = fc.merge(folder, previous)
    changed = active[fix["id"]]
    assert changed["address"] == "Unit 102" and changed["source_id"] == "node/3"
    if moved_country:
        assert not changed.get("region")
        assert (changed["sources"], changed["ref"], changed["flags"]) == ("osm", "node/3", fix["flags"])
    else:
        assert (changed["region"], changed["sources"], changed["ref"]) == ("North", "osm|fsq", "1796")
        assert changed["flags"] == fix["flags"] + "|inferred"
