"""Offline checks for the South American field sample."""
import pytest
from shapely import box

from sources.field.amazon.audit import HEADER, HERE, audit, boundary, csv_bytes, verify_origin


def test_review():
    report = audit()
    assert csv_bytes(HEADER, report) == (HERE / "review.csv").read_bytes()
    assert [r["review_id"] for r in report if r["decision"] == "hold"] == ["k-59e4dcb759da5"]
    proposed = [r for r in report if r["decision"] == "propose"]
    assert len(proposed) == 5
    assert sum(float(r["nearest_km"]) > 1100 for r in proposed) == 2
    assert sum(r["boundary_m"] != "" for r in proposed) == 3


def test_point_on_edge_is_not_inside():
    with pytest.raises(ValueError):
        boundary(dict(lon="0", lat="0", review_id="edge"), box(0, 0, 1, 1))


def test_changed_coordinate_is_rejected():
    row = dict(review_id="test", source="fsq", source_id="1", reason="weak_address",
               brand="kfc", country="BR", lat="0", lon="1")
    link = dict(row, id="test", offset_m="0", disposition=row["reason"])
    verify_origin(row, link, row)
    with pytest.raises(ValueError):
        verify_origin(row, link, dict(row, lat="0.1"))
