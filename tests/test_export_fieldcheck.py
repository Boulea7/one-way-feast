"""Open the standalone atlas files as CSV, KML and GPX, without a map service."""
import csv
from hashlib import sha256
import io
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pytest

from tests.test_fieldcheck import point, products, save
from tools import check_trips, export_fieldcheck as export, export_trips as trips, fieldcheck


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    old, work = tmp_path / "revised", tmp_path / "new"
    old.mkdir()
    work.mkdir()
    monkeypatch.setattr(fieldcheck, "BASE", tmp_path)
    monkeypatch.setattr(trips, "CHAPTER", 3)
    # Old KFC and McDonald's ranks differ from the combined ranks.
    before = [point(i, precision="reference", action="carry", single_seq=str(i//2+1),
                    both_seq=str(i+1), sources="osm") for i in range(8)]
    before[1].update(action="add", precision="poi")
    save(old / "stops.csv", fieldcheck.COLUMNS, before)
    save(tmp_path / "stores.csv", ["brand", "country"], before)
    save(tmp_path / "markets.csv", ["brand", "country", "snapshot"],
         [dict(brand=b, country="GB", snapshot=4) for b in ("kfc", "mcd")])
    moved = point(0, action="move", lon="-0.75", name="A < B & C", address="=1+1",
                  second_url="https://example.org/a|https://example.org/b?x=1&y=2")
    added = point(8, lon="3", precision="building", radius_m="25", source="atp")
    save(work / "extra.csv", fieldcheck.EXTRA, [moved, added])
    save(work / "remove.csv", fieldcheck.REMOVE, [moved, point(4, action="omit", same_as=added["id"])])
    products(work, [moved, *before[1:4], added, *before[5:]])
    fieldcheck.build(work, True, old)
    return tmp_path / "output", work, old


def records(z, name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"), newline="")))


def test_open_all_maps(inputs):
    target = export.build(*inputs)
    assert target.name == "feast-routes.zip"
    assert export.build(*inputs, check=True) == target
    with ZipFile(target) as z:
        assert set(trips.LICENSES) <= set(z.namelist())
        assert export.WARNING in z.read("README.txt").decode()
        assert "feast-data.zip" in z.read("README.txt").decode()
        assert records(z, "remove.csv")[1]["same_as"] == point(8)["id"]
        assert records(z, "extra.csv")[0]["address"] == "'=1+1"
        checks = z.read("SHA256SUMS").decode().splitlines()
        assert len(checks) == len(z.namelist())-1
        for record in checks:
            digest, name = record.split("  ")
            assert sha256(z.read(name)).hexdigest() == digest
        for mode, n in (("kfc", 4), ("mcd", 4), ("both", 8)):
            route = check_trips.verify_data(z, f"{mode}/itinerary.csv", export.FIELDS)
            assert len(route) == n
            assert all(r["atlas_url"] == trips.atlas(mode, r["id"], "fieldcheck") for r in route)
            root = ET.fromstring(z.read(f"{mode}/route.gpx"))
            assert root.tag == "{http://www.topografix.com/GPX/1/1}gpx"
            points = root.findall("{*}wpt")
            assert [p.findtext("{*}name") for p in points] == [f'{r["seq"]} · {r["id"]}' for r in route]
            assert [p.attrib for p in points] == [dict(lat=r["lat"], lon=r["lon"]) for r in route]
            cover = ET.fromstring(z.read(f"{mode}/overview.kml"))
            assert len(cover.findall(".//{*}Point")) == 2
            paths, markers = [], []
            for file in sorted({r["chapter"] for r in route}):
                chapter = ET.fromstring(z.read(f"{mode}/{file}"))
                assert {t.text for t in chapter.findall(".//{*}href")} == {"dot.png"}
                assert z.read(f"{mode}/chapters/dot.png").startswith(b"\x89PNG")
                paths.extend(check_trips.paths(chapter))
                markers.extend(chapter.findall(".//{*}Placemark[{*}Point]"))
            assert paths == check_trips.paths(cover)
            assert len(markers) == n
            for marker, r in zip(markers, route):
                assert r["id"] in marker.findtext("{*}description")
                assert marker.findtext("{*}Point/{*}coordinates") == f'{r["lon"]},{r["lat"]}'
            assert all(a[-1] == b[0] for a, b in zip(paths, paths[1:]))
            if mode == "both":
                html = markers[0].findtext("{*}description")
                assert 'href="https://example.org/a"' in html
                assert 'href="https://example.org/b?x=1&amp;y=2"' in html
                assert route[0]["action"] == "move" and route[0]["address"] == "'=1+1"
                assert route[1]["action"] == "carry" and route[1]["revised_action"] == "add"
                assert route[4]["action"] == "add" and route[4]["revised_seq"] == ""
                assert route[4]["precision"] == "building" and route[4]["radius_m"] == "25"
                assert points[4].attrib == points[3].attrib and float(route[4]["leg_km"]) == 0
                assert points[0].findtext("{*}desc").startswith("A < B & C")
            if mode == "mcd":
                assert route[1]["revised_seq"] == "2"


def test_seam_and_identical_sites():
    route = [point(i, lon=x, seq=str(i+1)) for i, x in enumerate(("179", "179", "180", "-179"))]
    root = ET.fromstring(export.gpx("Transit", route))
    parts = root.findall("{*}trk/{*}trkseg")
    assert len(parts) == 2 and len(root.findall("{*}wpt")) == 4
    for p in [*root.findall("{*}wpt"), *root.findall(".//{*}trkpt")]:
        assert -180 <= float(p.attrib["lon"]) < 180
    for part in parts:
        xs = [float(p.attrib["lon"]) for p in part]
        assert all(0 < abs(a-b) <= .250001 for a, b in zip(xs, xs[1:]))


def test_reproducible_and_rejects_tampering(inputs):
    dest, folder, previous = inputs
    target = export.build(*inputs)
    original = target.read_bytes()
    assert export.build(dest / "again", folder, previous).read_bytes() == original
    with ZipFile(target, "a") as z:
        z.writestr("stale.csv", b"stale")
    with pytest.raises(ValueError, match="Unexpected archive members"):
        export.build(*inputs, check=True)
    with ZipFile(target) as z:
        assert "stale.csv" in z.namelist()
    (folder / "summary.json").write_text("{}")
    with pytest.raises(ValueError, match="Stale file"):
        export.build(*inputs)
    with ZipFile(target) as z:
        assert "stale.csv" in z.namelist()
