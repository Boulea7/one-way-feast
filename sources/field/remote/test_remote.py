"""Checks for the selected McDonald's field notes."""
import pytest
from shapely import box

from sources.field.remote.audit import HERE, audit, check_geometry, code_centre, render, verify_origin


def test_report():
    cases = audit()
    assert render(cases) == (HERE / "review.csv").read_bytes()
    proposed = [r for r in cases if r["decision"] == "propose"]
    assert sorted(r["country"] for r in proposed) == ["BR", "CA", "MU", "NO", "SA"]
    assert len(cases) == 8
    assert sum(float(r["insertion_km"]) for r in proposed) == pytest.approx(1039.548245, abs=1e-6)
    assert all("after_seq" not in r for r in cases if r["decision"] == "hold")


def test_code():
    assert code_centre("37R8+P8X", 25.091939, 37.265829) == pytest.approx(
        (25.0918625, 37.265859375), abs=1e-9)


def test_changed_location():
    row = dict(source="osm", source_id="way/1", review_id="x", reason="outside_locator",
               brand="mcd", lat="1", lon="2", country="CA")
    link = dict(row, id="x", disposition=row["reason"], offset_m="0")
    raw = dict(row, country="", geo_country="CA")
    verify_origin(row, link, raw)
    with pytest.raises(ValueError):
        verify_origin(row, link, dict(raw, lon="2.00001"))


def test_boundary_is_not_inside():
    row = dict(lat="0", lon="0", decision="propose", osm_urls="mall", short_code="")
    with pytest.raises(AssertionError):
        check_geometry(row, {"mall": box(0, 0, 0.001, 0.001)})
