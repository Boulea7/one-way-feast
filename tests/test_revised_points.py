"""Offline checks for the revision manifest and optional field surveys."""
import gzip
import json

import pytest

from tools import revised_points as rev


def point(**changes):
    p = dict(id="", brand="kfc", lat="22.300", lon="114.180", country="HK", city="香港",
             address="A", name="店", source="osm", source_id="way/123",
             url="https://example.org/a", precision="building", reason="同楼", basis="目录",
             action="add", flags="revised|building", radius_m="18", review_file="test.csv", review_id="")
    p.update(changes)
    if not p["id"]:
        p["id"] = rev.addition_id(p)
    return p


def test_mixed_sources_and_readback(tmp_path, monkeypatch):
    old = {k: point(id=k, source_id=f"node/{i}") for i, k in enumerate(("a", "b", "c"), 1)}
    monkeypatch.setattr(rev, "master", lambda: old)
    monkeypatch.setattr(rev, "BASE", tmp_path)
    monkeypatch.setattr(rev, "REVIEWS", [])
    monkeypatch.setattr(rev, "CONFLICTS", [])
    monkeypatch.setattr(rev, "INCLUDES", [])
    monkeypatch.setattr(rev, "QUESTIONS", tmp_path / "questions.json")
    rev.QUESTIONS.write_text(json.dumps([dict(id="a", info="位置", cc="HK", url=old["a"]["url"])]))
    (tmp_path / "inputs").mkdir()
    for path in ("inputs/world.csv.gz", "lineage.csv.gz"):
        (tmp_path / path).write_bytes(gzip.compress(b"source,source_id,id\n"))
    conflict = tmp_path / "conflict.csv"
    conflict.write_text("id,decision,same_as,reason,url,second_url\n"
                        "a,omit,b,复核,https://example.org/1,https://example.org/2\n"
                        "b,retain,,,,\n", encoding="utf-8")
    survey = tmp_path / "survey.csv"
    fields = ["decision", "review_id", "note", "basis", *rev.INPUT[1:11], "second_url"]
    case = {k: old["b"].get(k) for k in fields}
    case.update(decision="edit", review_id="b", note="更正", address="B", second_url="https://example.org/b")
    survey.write_bytes(rev.csv_bytes(fields, [case, dict(case, decision="hold")]))
    include = tmp_path / "accepted.csv"
    entries = [dict(old["c"], lat="22.31", action="move", second_url="https://example.org/c#page=3"),
               dict(point(), id="")]
    fields = [*rev.INPUT, "second_url"]
    include.write_bytes(rev.csv_bytes(fields, [{k: p.get(k, "") for k in fields} for p in entries]))
    options = dict(reviews=[survey], conflicts=[conflict], includes=[include])
    out = tmp_path / "out"
    rev.materialize(out, write=True, **options)
    rev.materialize(out, **options)
    removed = {p["id"]: p for p in rev.rows(out / "remove.csv")}
    extra = {p["id"]: p for p in rev.rows(out / "extra.csv")}
    assert set(removed) == {"a", "b", "c"}
    assert removed["a"]["same_as"] == "b" and removed["a"]["review_file"] == "conflict.csv|questions.json"
    assert removed["a"]["url"] == "https://example.org/1" and removed["a"]["second_url"] == "https://example.org/2"
    assert set(extra) == {"b", "c", point()["id"]}
    assert extra["b"]["address"] == "B" and extra["c"]["lat"] == "22.31"
    assert extra["b"]["review_id"] == "b" and extra["b"]["source_id"] == old["b"]["source_id"]
    assert extra["b"]["url"] == old["b"]["url"]
    assert extra["b"]["second_url"] == removed["b"]["second_url"] == "https://example.org/b"
    assert extra["c"]["second_url"] == removed["c"]["second_url"] == "https://example.org/c#page=3"
    assert extra[point()["id"]]["second_url"] == ""
    (out / "extra.csv").write_bytes(b"stale")
    with pytest.raises(ValueError, match="Stale file extra.csv"):
        rev.materialize(out, **options)


@pytest.mark.parametrize("changes", [
    {"lat": "nan"}, {"lon": "-181"}, {"country": "XX1"}, {"brand": "other"},
    {"precision": "mall"}, {"action": "drop"}, {"flags": "revised|block"},
    {"radius_m": "inf"}, {"source": "unknown"}, {"source_id": "way/12.2"},
    {"basis": ""}, {"reason": ""}, {"url": "https:///missing-host"},
    {"second_url": "https:///missing-host"}, {"second_url": "http://example.org/"},
    {"second_url": "https://example.org/1|http://example.org/2"},
])
def test_invalid_point(changes):
    with pytest.raises(ValueError):
        rev.validate(point(**changes))


@pytest.mark.parametrize("changes", [
    {"action": "edit"}, {"action": "move"}, {"action": "edit", "lat": "23", "address": "B"},
    {"action": "add"}, {"action": "move", "brand": "mcd", "lat": "23"},
])
def test_requires_consistent_corrections(changes):
    p = point(id="k-existing")
    with pytest.raises(ValueError):
        rev.reconcile({p["id"]: p}, {}, [{**p, **changes}])


def test_no_missing_retained_station():
    deleted = {k: dict(id=k, action="omit", same_as="b") for k in ("a", "b")}
    with pytest.raises(ValueError, match="counterpart"):
        rev.reconcile({"a": point(), "b": point()}, deleted, [])


def test_nearby_stops_are_advisory_but_duplicate_sources_are_not():
    a, b = point(), point(brand="mcd")
    with pytest.raises(ValueError, match="same source"):
        rev.check_sources({}, [a, b])
    other = point(brand="mcd", source_id="way/456")
    east = point(lon="179.999", source_id="way/789")
    west = point(lon="-179.999", source_id="way/900")
    points = [a, other, east, west]
    live = rev.reconcile({}, {}, points)
    messages = rev.proximity(live, points)
    assert len(messages) == 2
    assert "other brand" in messages[0] and "0.00 m" in messages[0]
    assert "same brand" in messages[1]


def test_review_distance(tmp_path):
    path = tmp_path / "survey.csv"
    row = dict(point(), decision="propose", review_id="new", nearest_id="b", nearest_km="10")
    path.write_bytes(rev.csv_bytes(list(row), [row]))
    with pytest.raises(ValueError, match="nearest"):
        list(rev.from_review(path, {"b": point()}))


def test_lineage_rejects_prior_group_alias_and_changed_coordinates(monkeypatch):
    """Two separate raw identifiers may already have been merged as one site."""
    anchor = point(source_id="node/12")
    alias = point(source_id="node/13", review_id="group")

    def source_rows(path):
        for p in (anchor, alias):
            yield dict(p, id="group") if path.name == "lineage.csv.gz" else p

    monkeypatch.setattr(rev, "rows", source_rows)
    old = {anchor["id"]: anchor}
    with pytest.raises(ValueError, match="repeated group"):
        rev.check_sources(old, [alias])
    rev.check_sources({}, [alias])
    with pytest.raises(ValueError, match="position changed"):
        rev.check_sources({}, [dict(alias, lat="22.1")])
    # A correction to the original feature can retain its source attribution.
    rev.check_sources(old, [dict(anchor, action="move", lat="22.1")])


def test_reject_duplicate_or_unknown_corrections():
    p = point(id="existing")
    edit = dict(p, action="edit", address="B")
    with pytest.raises(ValueError, match="conflicting decisions"):
        rev.reconcile({"existing": p}, {"existing": {}}, [edit])
    with pytest.raises(ValueError, match="must match old"):
        rev.reconcile({}, {}, [edit])
