"""Exercise the five-edition CLI with deletions, a corrected old ID and a new ID."""
import csv
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
import sys
from zipfile import ZipFile

import pytest

from tools import check_trips as check
from tools import export_trips as trips


def save(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_routes(folder, entries):
    report = {}
    for mode in trips.MODES:
        legs, total = [], 0.
        for s in entries:
            if mode != "both" and mode != s["brand"]:
                continue
            here = check.point(s)
            km = check.distance(previous, here) if legs else 0.
            total += km
            legs.append(dict(seq=len(legs)+1, id=s["id"], leg_km=f"{km:.9f}", total_km=f"{total:.9f}"))
            previous = here
        file = folder/f"{mode}.csv"
        save(file, legs)
        high = Decimal(legs[-1]["total_km"])
        low = high - 5
        gap = (500 / low).quantize(Decimal(".01"), rounding=ROUND_CEILING)
        report[mode] = dict(n=len(legs), route_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                            lower_km=str(low), route_ceiling_km=str(high), gap_ceiling_pct=str(gap))
    return report


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    folder = tmp_path_factory.mktemp("five")
    data = folder/"data"
    revised = data/"revised"
    original = trips.ROOT/"data"
    disputed = trips.questions()
    film = [s for s in trips.rows(original/"stores.csv") if s["id"] in disputed]
    a, b, c, d = film
    film.append(dict(d, id="m-original", country="GB", lat="55.2", lon="0.1", address=""))
    supplement = next(trips.rows(original/"updates/extra.csv"))
    record = next(trips.rows(original/"records/extra.csv"))
    save(data/"stores.csv", film)
    save(data/"updates/extra.csv", [supplement])
    save(data/"records/extra.csv", [record])
    save(data/"records/review.csv", [dict(id=record["id"], precision="poi", review_id="one", radius_m="")])
    make_routes(data/"routes", film)
    make_routes(data/"updates", [*film, supplement])
    make_routes(data/"records/control", [supplement, *film])
    make_routes(data/"records", [record, supplement, *film])

    removed = [dict(id=k["id"], reason="", url="", same_as="", review_file="", action="") for k in (b, d, film[-1], supplement)]
    removed[-1].update(action="omit", review_file="review.csv", reason="合并", url="https://example.org/b", same_as=film[-1]["id"])
    save(revised/"remove.csv", removed)
    moved = dict(id=d["id"], brand="mcd", country="CN", city="菏泽", lat="35.2744136", lon="115.4951887",
                 address="Ａ号", name="新址", precision="building", action="move", source="osm",
                 source_id="relation/12245752", basis="＝1", url="https://example.org/a?b=1&c=2",
                 second_url="https://example.org/c", reason="改址 <A>]]>", flags="building|check")
    new = dict(moved, id="new-branch", brand="kfc", action="add", precision="block", lon="-179",
               reason="新增", source="mlit", source_id="02", flags="added")
    edit = dict(moved, id=film[-1]["id"], action="edit", lat="55.2", lon="0.1", precision="poi",
                source_id="node/123", country="GB", reason="订正名称", flags="")
    save(revised/"extra.csv", [new, moved, edit])
    bounds = make_routes(revised, [new, moved, a, c, record, edit])
    (revised/"bounds.json").write_text(json.dumps(bounds))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "argv", ["export_trips.py", "--folder", str(data), "--output", str(folder), "--revised"])
        trips.main()
    return folder


def test_revised_cli_and_citations(sample):
    data = sample/"data"
    for mode in trips.MODES:
        check.verify_archive(sample/f"feast-{mode}.zip", data, mode, revised=data/"revised")
    with ZipFile(sample/"feast-both.zip") as z:
        rows = check.verify_data(z, "revised/itinerary.csv", trips.REVISED_FIELDS)
        assert [r["record_seq"] for r in rows] == ["", "6", "3", "5", "1", "7"]
        assert [r["action"] for r in rows] == ["add", "move", "", "", "", "edit"]
        assert rows[1]["flags"] == "building|check"
        old = check.verify_data(z, "revised/remove.csv", trips.REMOVED_FIELDS)
        assert [r["revised_seq"] for r in old] == ["", "", "2", "6"]
        assert old[0]["action"] == "omit" and old[0]["review_file"] == "review.csv"
        assert old[0]["same_as"] == "m-original" and old[1]["reason"]
        assert old[2]["lat"] == "35.4867030" and rows[1]["lat"] == "35.2744136"
        assert "edition=record" in old[2]["atlas_url"] and "edition=revised" in rows[1]["atlas_url"]
        sources = check.verify_data(z, "revised/extra.csv", trips.REVISED_EXTRA)
        assert [r["id"] for r in sources] == [rows[i]["id"] for i in (0, 1, 4, 5)]
        assert sources[1]["basis"] == "'＝1"
        for name in ("overview.kmz", rows[1]["chapter"]):
            doc = check.kml(z, "revised/"+name)
            body = "".join(doc.itertext())
            assert "改址 &lt;A&gt;]]&gt;" in body and "楼宇参考点，非入口" in body
            assert "https://example.org/a?b=1&amp;c=2" in body
            assert "Macau Ferry Terminal" not in body
        assert doc.find(".//{*}innerBoundaryIs") is not None
        assert "Macau Ferry Terminal" in z.read("record/questions.csv").decode()


@pytest.mark.parametrize("name,old,new", [
    ("itinerary.csv", "edition=revised", "edition=record"),
    ("itinerary.csv", '"move"', '"edit"'),
    ("extra.csv", "https://example.org/a", "https://example.org/b"),
    ("extra.csv", "Ａ号", "Ｂ号"),
    ("extra.csv", "building|check", "poi|check"),
    ("remove.csv", "35.4867030", "35.4867031"),
    ("remove.csv", "合并", "撤销"),
    ("bounds.json", "route_sha256", "invalid"),
    ("chapters.csv", "00006.kmz", "00007.kmz"),
])
def test_changed_archive_fails(sample, tmp_path, name, old, new):
    output = tmp_path/"changed.zip"
    with ZipFile(sample/"feast-both.zip") as src, ZipFile(output, "w") as dest:
        for member in src.namelist():
            blob = src.read(member)
            if member == "revised/"+name:
                assert old.encode() in blob
                blob = blob.replace(old.encode(), new.encode(), 1)
            dest.writestr(member, blob)
    with pytest.raises(ValueError):
        check.verify_archive(output, sample/"data", "both", revised=sample/"data/revised")


def test_bad_changes_and_route_binding(sample, tmp_path):
    folder = sample/"data/revised"
    new, move, edit = trips.rows(folder/"extra.csv")
    for bad in (dict(new, action="move"), dict(new, url="javascript:alert(1)"), dict(new, precision="door"),
                dict(new, brand="both"), dict(new, reason=""), move, edit):
        save(tmp_path/"extra.csv", [bad])
        with pytest.raises(ValueError):
            trips.revised_stores(tmp_path, {})
    save(tmp_path/"remove.csv", [dict(id="unknown")])
    with pytest.raises(ValueError, match="removal"):
        trips.revised_stores(tmp_path, {})
    (tmp_path/"bounds.json").write_bytes((folder/"bounds.json").read_bytes())
    (tmp_path/"both.csv").write_bytes((folder/"both.csv").read_bytes()+b"\n")
    with pytest.raises(ValueError, match="bounds"):
        trips.revised_bounds(tmp_path, "both", list(trips.rows(folder/"both.csv")))


@pytest.mark.parametrize("legacy", [False, True])
def test_old_editions_match_revised_package(sample, tmp_path, monkeypatch, legacy):
    args = ["export_trips.py", "--folder", str(sample/"data"), "--output", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", args + (["--legacy"] if legacy else []))
    trips.main()
    for mode in trips.MODES:
        name = f"feast-{mode}.zip"
        check.verify_archive(tmp_path/name, sample/"data", mode, legacy=legacy)
        with ZipFile(tmp_path/name) as old, ZipFile(sample/name) as revised:
            assert not any(s.startswith("revised/") for s in old.namelist())
            assert ("record/overview.kmz" in old.namelist()) != legacy
            for member in old.namelist():
                if member != "README.txt":
                    assert old.read(member) == revised.read(member)


def test_paired_action_and_same_as(sample, tmp_path):
    data = sample/"data"
    stores = {s["id"]:s for s in trips.rows(data/"stores.csv")}
    _, move, _ = trips.rows(data/"revised/extra.csv")
    save(tmp_path/"extra.csv", [move])
    save(tmp_path/"remove.csv", [dict(id=move["id"], action="omit")])
    with pytest.raises(ValueError, match="Unpaired correction"):
        trips.revised_stores(tmp_path, stores)
    save(tmp_path/"remove.csv", [dict(id=move["id"], action="move", same_as="unknown")])
    with pytest.raises(ValueError, match="same_as"):
        trips.revised_stores(tmp_path, stores)


def exercise_reviews(source, tmp_path, monkeypatch):
    """Keep all reviews and historical additions, with short synthetic orders for each mode."""
    original = trips.ROOT/"data"
    data = tmp_path/"data"
    revised = data/"revised"
    revised.mkdir(parents=True)
    for name in ("remove.csv", "extra.csv"):
        (revised/name).write_bytes((source/name).read_bytes())
    changes = {r["id"]: r for r in trips.rows(revised/"extra.csv")}
    removed = {r["id"]: r for r in trips.rows(revised/"remove.csv")}
    keep = removed.keys() | {r["same_as"] for r in removed.values()} | trips.questions().keys()
    film = [s for s in trips.rows(original/"stores.csv") if s["id"] in keep]
    save(data/"stores.csv", film)
    for name in ("updates/extra.csv", "records/extra.csv", "records/review.csv"):
        save(data/name, list(trips.rows(original/name)))
    supplement = [*film, *trips.additions(data)]
    record = [*supplement, *trips.record_additions(data)]
    current = [s for s in record if s["id"] not in removed] + list(changes.values())
    for folder, stops in ((data/"routes", film), (data/"updates", supplement),
                          (data/"records/control", supplement), (data/"records", record),
                          (revised, current)):
        bounds = make_routes(folder, sorted(stops, key=check.point))
    (revised/"bounds.json").write_text(json.dumps(bounds))
    monkeypatch.setattr(sys, "argv", ["export_trips.py", "--folder", str(data), "--output", str(tmp_path), "--revised"])
    trips.main()
    for mode in trips.MODES:
        check.verify_archive(tmp_path/f"feast-{mode}.zip", data, mode, revised=revised)
    with ZipFile(tmp_path/"feast-both.zip") as archive:
        route = check.verify_data(archive, "revised/itinerary.csv", trips.REVISED_FIELDS)
        extras = check.verify_data(archive, "revised/extra.csv", trips.REVISED_EXTRA)
        old = check.verify_data(archive, "revised/remove.csv", trips.REMOVED_FIELDS)
        published = {s["id"]: s for s in route if s["action"]}
        assert published.keys() == changes.keys()
        assert {s["id"] for s in old} == removed.keys()
        for row in old:
            assert all(row[k] == trips.safe_text(v) for k, v in removed[row["id"]].items())
        for row in extras:
            if row["action"]:
                source_row = changes[row["id"]]
                for k, value in source_row.items():
                    assert row[k] == (value if k in ("lat", "lon") else trips.safe_text(value))
        # Only area surveys have a radius. Never infer an outline from a building address.
        expected = {s["seq"]: s["precision"] for s in extras if s["radius_m"]}
        actual = {}
        for chapter in {s["chapter"] for s in route}:
            doc = check.kml(archive, "revised/"+chapter)
            for tag in doc.findall(".//{*}Placemark[{*}Polygon]"):
                name = tag.findtext("{*}name")
                actual[name.split()[1]] = name.split(" · ")[1]
        assert actual == {seq: trips.PRECISION[kind] for seq, kind in expected.items()}
        assert any(s["precision"] == "building" and s["seq"] not in actual for s in extras)
        assert any(kind == "block" for kind in expected.values())


def test_all_reviewed_changes(tmp_path, monkeypatch):
    from tools import revised_points as rev

    # Exercise the source surveys even before a new route or manifest is published.
    old = rev.master()
    removed = rev.omissions(old, rev.CONFLICTS, rev.QUESTIONS)
    points = list(rev.candidates(old, rev.REVIEWS, rev.INCLUDES))
    rev.reidentify(points, old, rev.MATCHES)
    rev.reconcile(old, removed, points)
    source = tmp_path/"changes"
    save(source/"extra.csv", points)
    save(source/"remove.csv", list(removed.values()))
    exercise_reviews(source, tmp_path, monkeypatch)


@pytest.mark.parametrize("changes", [
    {"source_id": "way/9999999999"}, {"lon": "115.4952"},
    {"review_file": "sources/field/highway/review.csv"},
])
def test_wrong_reference_polygon(sample, tmp_path, changes):
    _, moved, _ = trips.rows(sample/"data/revised/extra.csv")
    save(tmp_path/"extra.csv", [moved | {"action": "add"} | changes])
    with pytest.raises(ValueError, match="polygon"):
        trips.revised_stores(tmp_path, {})


def test_changed_chapter_reference_fails(sample):
    folder = sample/"data/revised"
    stores = {s["id"]: s for s in trips.rows(sample/"data/stores.csv")}
    stores.update((s["id"], s) for s in trips.additions(sample/"data"))
    current, _ = trips.revised_stores(folder, stores)
    with ZipFile(sample/"feast-both.zip") as archive:
        route = check.verify_data(archive, "revised/itinerary.csv", trips.REVISED_FIELDS)
        doc = check.kml(archive, "revised/"+route[0]["chapter"])
        coords = doc.find(".//{*}Polygon//{*}coordinates")
        coords.text = coords.text.replace("115.", "116.")
        with pytest.raises(ValueError, match="Changed footprint"):
            check.check_footprints(doc, route, current)
        doc.find(".//{*}Point/{*}coordinates").text = "-179.000,35.2744136"
        with pytest.raises(ValueError, match="Review details"):
            check.check_points(doc, route, stores=current)


def test_edit_cannot_move_a_point(sample, tmp_path):
    _, moved, _ = trips.rows(sample/"data/revised/extra.csv")
    stores = {s["id"]: s for s in trips.rows(sample/"data/stores.csv")}
    save(tmp_path/"extra.csv", [dict(moved, action="edit")])
    save(tmp_path/"remove.csv", [dict(id=moved["id"], action="edit")])
    with pytest.raises(ValueError, match="coordinates"):
        trips.revised_stores(tmp_path, stores)
