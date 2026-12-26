"""Direction of rounding matters for comparisons of unknown optima."""
from itertools import product
from fractions import Fraction

import pytest

from tools.audit import savings


def row(key, lo, hi):
    return {"brand": key, "stores_sha256": "same", "certificate_lower_km": str(lo),
            "route_interval_km": [str(hi), str(hi)]}


def test_exact_and_rounded():
    assert savings([row("both", 19, 19), row("mcd", 7, 7), row("kfc", 14, 14)]) == {
        "optimal_saving_km": ["2.00", "2.00"], "optimal_saving_pct": ["9.52", "9.53"]}
    cases = [row("both", "14.992", "19.006"), row("mcd", 7, 9), row("kfc", 14, 15)]
    result = savings(cases)
    assert result["optimal_saving_km"] == ["1.99", "9.01"]
    lo, hi = map(Fraction, result["optimal_saving_pct"])
    for u, m, k in product([Fraction("14.992"), Fraction("19.006")], [7, 9], [14, 15]):
        assert lo <= (m + k - u) * 100 / (m + k) <= hi
    assert lo == Fraction("9.49") and hi == Fraction("37.54")


def test_mixed_inputs():
    rows = [row("mcd", 3, 4), row("kfc", 4, 5), row("both", 5, 6)]
    with pytest.raises(ValueError, match="three routes"):
        savings(rows[:2])
    rows[1]["stores_sha256"] = "changed"
    with pytest.raises(ValueError, match="Different inputs"):
        savings(rows)
