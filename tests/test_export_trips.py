import csv
import io
import math
import xml.etree.ElementTree as ET
import zipfile

import pytest

from tools import export_trips as trips


@pytest.mark.parametrize("sign", [-1, 1])
def test_antimeridian(sign):
    a, b = (179.9 * sign, 60), (-179.9 * sign, 60)
    first, second = trips.split_line([a, b])
    assert first[0] == a and second[-1] == b
    # A linearly interpolated latitude would wrongly give exactly 60 degrees.
    lat = math.degrees(math.atan(math.tan(math.radians(60)) / math.cos(math.radians(0.1))))
    assert first[-1] == pytest.approx((180 * sign, lat))
    assert second[0] == pytest.approx((-180 * sign, lat))
    for lon in (180, -180):
        left, right = trips.split_line([a, a, (lon, 60), b, b])
        assert left == [a, (180 * sign, 60)]
        assert right == [(-180 * sign, 60), b]


def test_great_circle():
    a, b = (-175, 65), (152, 46)
    parts = list(trips.split_line([a, b]))
    assert len(parts) == 2

    def angle(p, q):
        return 2 * math.asin(math.dist(trips.xyz(p), trips.xyz(q)) / 2)

    steps = [angle(p, q) for part in parts for p, q in zip(part, part[1:])]
    assert max(steps) <= math.radians(0.25)
    assert sum(steps) == pytest.approx(angle(a, b), abs=1e-12)
    assert list(trips.split_line([a, a])) == []
    with pytest.raises(ValueError):
        list(trips.arc((0, 0), (180, 0)))


@pytest.mark.parametrize("value", ["=9", "-1", "+3", "@test", "\ufeff\t =9", "\r＝9", "＋2"])
def test_untrusted_text(value):
    assert trips.safe_text(value) == "'" + value


def read_kmz(data):
    with zipfile.ZipFile(io.BytesIO(data)) as inner:
        assert inner.testzip() is None
        doc = ET.fromstring(inner.read("doc.kml"))
        for icon in doc.findall(".//{*}href"):
            assert inner.read(icon.text).startswith(b"\x89PNG")
        assert "OpenStreetMap contributors" in doc.find(".//{*}description").text
        return doc


def test_archive(monkeypatch):
    monkeypatch.setattr(trips, "CHAPTER", 2)
    route = [
        dict(seq=str(i), brand="kfc", name="<i>]]>&", address='=1,"路"', city="", region="",
             country="US", lat="-10.0000000", lon=str(lon), leg_km="0", total_km="0",
             id=f"k-{i}", sources="atp|osm", evidence="2", ref="0050", flags="")
        for i, lon in enumerate([179.8, 179.9, -179.9], 1)
    ]
    out = io.BytesIO()
    trips.build(out, "kfc", route)
    again = io.BytesIO()
    trips.build(again, "kfc", route)
    assert out.getvalue() == again.getvalue()
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for name in trips.LICENSES:
            assert z.read(name) == (trips.ROOT / name).read_bytes()
        raw = z.read("itinerary.csv")
        assert raw.startswith(b"\xef\xbb\xbf")
        items = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        assert [s["id"] for s in items] == ["k-1", "k-2", "k-3"]
        assert items[0]["address"] == "'" + route[0]["address"]
        assert items[0]["lat"] == "-10.0000000"
        doc = read_kmz(z.read("overview.kmz"))
        assert len(doc.findall(".//{*}Point")) == 2
        assert len(doc.findall(".//{*}LineString")) == 3
        one, two = (read_kmz(z.read(items[i]["chapter"])) for i in (0, 2))
        assert len(one.findall(".//{*}Point")) == 2
        assert len(two.findall(".//{*}Point")) == 1
        assert "&lt;i&gt;" in two.find(".//{*}Folder/{*}Placemark/{*}description").text
        line = two.findall(".//{*}LineString/{*}coordinates")
        assert len(line) == 2
        assert line[0].text.split()[0] == "179.9000000,-10.0000000"
        assert line[1].text.split()[-1] == "-179.9000000,-10.0000000"


def test_added_stops_have_matching_chapter_and_citation(monkeypatch):
    monkeypatch.setattr(trips, "CHAPTER", 1)
    q = next(trips.additions(trips.ROOT/"data"))
    original = dict(q, id="base", seq="1", leg_km="0", total_km="0")
    one = dict(q, seq="2", leg_km="10", total_km="10")
    out = io.BytesIO()
    trips.build(out, "mcd", [original], [original,one])
    with zipfile.ZipFile(out) as z:
        assert len(read_kmz(z.read("supplement/overview.kmz")).findall(".//{*}Point")) == 2
        def read(name):
            return list(csv.DictReader(io.StringIO(z.read(name+".csv").decode("utf-8-sig"))))
        first, = read("itinerary")
        a,b = read("supplement/itinerary")
        assert first == a
        source, = read("supplement/extra")
        assert b["id"] == source["id"] == q["id"]
        assert q["url"] == source["url"]
        assert b["ref"] == source["source_id"]
        chapter = read_kmz(z.read("supplement/"+b["chapter"]))
        assert len(chapter.findall(".//{*}Point")) == 1
        assert b["id"] in "".join(chapter.itertext())
    with pytest.raises(ValueError,match="base stop order"):
        trips.build(io.BytesIO(), "mcd", [original], [one])
