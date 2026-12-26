"""Regression checks for a freely reordered itinerary and its stand-alone maps."""
import csv
import math
from zipfile import ZipFile

import pytest

from tools import check_trips as audit
from tools import export_trips as trips


def save(path, entries):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(entries[0]))
        out.writeheader()
        out.writerows(entries)


def route(data, version, sites):
    legs = []
    lengths = []
    for i, s in enumerate(sites):
        point = trips.xyz(audit.point(s))
        leg = 12742.0176 * math.asin(math.dist(previous,point)/2) if i else 0.
        lengths.append(leg)
        legs.append(dict(seq=str(i+1), id=s["id"], leg_km=f"{leg:.9f}", total_km=f"{sum(lengths):.9f}"))
        previous = point
    save(data/version/"both.csv",legs)
    return trips.load_route(data,"both",sites,version)


@pytest.fixture()
def packaged(tmp_path,monkeypatch):
    monkeypatch.setattr(trips, "CHAPTER", 2)
    data = tmp_path/"data"
    a = dict(id="k-a", brand="kfc", lat="31.8", lon="179.8", country="CN", region="", city="",
             name="A", address="\t＝1", sources="osm", evidence="1", ref="004", flags="single")
    a["id"] = "k-7ef466bb2deac"
    b = dict(a, id="m-54ddd7cce300b", lon="-179.9", name="B", brand="mcd",
             address="3/F Macau Ferry Terminal")
    block = dict(id="add-c", brand="mcd", lat="34.1", lon="118.3", name="C", city="",
                 country="JP", address="", source="mlit", source_id="A", basis="＠text",
                 evidence="街区", url="https://example.org/a")
    mall = dict(block, id="add-d", lon="115.4951887", lat="35.2744136", country="CN",
                source="osm", source_id="relation/12245752", evidence="\u200b=2", name="x]]><u>")
    save(data/"stores.csv",[a,b])
    save(data/"updates/extra.csv",[block])
    save(data/"records/extra.csv",[mall])
    save(data/"records/review.csv",[dict(id="add-d", precision="building", review_id="", radius_m="120")])
    c, = trips.additions(data)
    d, = trips.record_additions(data)
    base = route(data,"routes",[a,b])
    plus = route(data,"updates",[a,c,b])
    control = route(data,"records/control",[b,c,a])
    latest = route(data,"records",[d,b,a,c])
    archive = tmp_path/"feast-both.zip"
    trips.build(archive,"both",base,plus,latest,control)
    return archive,data


def test_reordered_maps_and_ranks(packaged):
    file,data = packaged
    audit.verify_archive(file,data,"both")
    with ZipFile(file) as z:
        rows = audit.verify_data(z,"record/itinerary.csv",trips.RECORD_FIELDS)
        assert [(r["film_seq"],r["supplement_seq"]) for r in rows]==[("",""),("2","3"),("1","1"),("","2")]
        assert [r["control_seq"] for r in rows] == ["", "1", "3", "2"]
        assert rows[0]["flags"].endswith("|building") and rows[-1]["precision"]=="block"
        assert rows[2]["address"]=="'\t＝1"
        assert all(r["atlas_url"].endswith("edition=record&route=both&view=stop&stop="+r["id"]) for r in rows)
        d,c = audit.verify_data(z,"record/extra.csv",trips.REVIEW_FIELDS)
        assert d["note"]=="'\u200b=2" and c["basis"]=="'＠text"
        first = audit.kml(z,"record/"+rows[0]["chapter"])
        assert first.find(".//{*}innerBoundaryIs") is not None
        assert "楼宇参考点，非入口" in "".join(first.itertext())
        assert not first.findall(".//{*}u")
        index = audit.verify_data(z,"record/chapters.csv",trips.INDEX_FIELDS)
        assert [q["buildings"] for q in index]==["1","0"]
        assert sum(float(q["km"]) for q in index) == pytest.approx(float(rows[-1]["total_km"]),abs=1e-8)


def test_disputed_stop_keeps_order_and_links(packaged):
    file,_ = packaged
    with ZipFile(file) as z:
        for prefix,seq in (("", "1"), ("supplement/", "1"), ("control/", "3"), ("record/", "3")):
            reviews = audit.verify_data(z, prefix+"questions.csv", trips.QUESTION_FIELDS)
            q, = [r for r in reviews if r["brand"] == "kfc"]
            other, = [r for r in reviews if r["brand"] == "mcd"]
            assert other["history"] == "" and other["tag"] == "3/F Macau Ferry Terminal"
            assert other["id"] == "m-54ddd7cce300b"
            for member in ("overview.kmz", other["chapter"]):
                doc = audit.kml(z, prefix+member)
                body, = [d.text for d in doc.findall(".//{*}Placemark/{*}description")
                         if other["id"] in d.text]
                assert "原始地址 · 3/F Macau Ferry Terminal" in body
                assert "OSM 节点历史" not in body and 'href=""' not in body
                assert audit.escape(other["url"]) in body
            assert q["seq"] == seq and q["tag"] == "Burgers likes KFC"
            assert q["history"] == "https://www.openstreetmap.org/node/6787262985/history"
            for member in ("overview.kmz", q["chapter"]):
                doc = audit.kml(z, prefix+member)
                body = "".join(doc.itertext())
                assert all(q[k] in body for k in ("tag", "history", "info", "url"))
                assert "未判定为已关闭" in body


@pytest.mark.parametrize("member,match,replacement",[
    ("questions.csv", "Burgers likes KFC", "KFC"),
    ("record/questions.csv", "3/F Macau Ferry Terminal", "Qinghai"),
    ("control/questions.csv", '"mcd"', '"kfc"'),
    ("supplement/itinerary.csv", "|question", ""),
    ("control/questions.csv", "6787262985", "6787262986"),
    ("control/itinerary.csv", "edition=control", "edition=record"),
    ("record/questions.csv", "玉树", "山罗"),
    ("record/itinerary.csv", "edition=record","edition=plus"),
    ("record/itinerary.csv", '"kfc"','"mcd"'),
    ("record/itinerary.csv", '""\r\n','"=1"\r\n'),
    ("record/extra.csv","building","poi"),
    ("record/chapters.csv","00002.kmz","00001.kmz"),
    ("record/chapters/00001-00002.kmz",None,None),
])
def test_consistent_zip_with_changed_member_is_rejected(packaged, member, match, replacement):
    file,data = packaged
    output = file.with_name("corrupt.zip")
    with ZipFile(file) as src, ZipFile(output,"w") as dst:
        for name in src.namelist():
            raw = src.read(name)
            if name==member:
                if match is None:
                    raw = src.read("record/chapters/00003-00004.kmz")
                else:
                    assert match.encode() in raw
                    raw = raw.replace(match.encode(),replacement.encode(),1)
            dst.writestr(name,raw)
    with pytest.raises(ValueError):
        audit.verify_archive(output,data,"both")


def test_altered_length_in_both_source_and_export(packaged):
    file,data = packaged
    path = data/"records/both.csv"
    rows = list(trips.rows(path))
    rows[-1]["total_km"] = "123"
    save(path,rows)
    with ZipFile(file) as z:
        stops = audit.verify_data(z,"record/itinerary.csv",trips.RECORD_FIELDS)
        stops[-1]["total_km"] = "123"
    all_stores = [*trips.rows(data/"stores.csv"),*trips.additions(data),*trips.record_additions(data)]
    with pytest.raises(ValueError, match="Geodesic"):
        audit.check_stops("both",stops,path,{s["id"]:s for s in all_stores},[])


@pytest.mark.parametrize("field,value",[("lat","-1+2"),("lon","=1"),("lon","inf"),("leg_km","@test")])
def test_reject_invalid_numeric_values(tmp_path,field,value):
    store = dict(id="m-a",brand="mcd",lat="24",lon="119")
    leg = dict(seq="1",id=store["id"],leg_km="0",total_km="0")
    (store if field in store else leg)[field] = value
    save(tmp_path/"records/mcd.csv",[leg])
    with pytest.raises(ValueError,match="invalid"):
        trips.load_route(tmp_path,"mcd",[store],"records")
