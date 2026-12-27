"""Freeze v1.4 comparison inputs. Later ledgers have different row types."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
HISTORICAL = (
    "ae", "amazon", "andes", "chinak", "chinam", "cnextra", "cnrail", "eurasia",
    "harbour", "highway", "hkcoords", "hkmcd", "indiak", "jpfood", "krfood",
    "levant", "pkextra", "remote", "second", "southasia", "trfood", "wdbrand",
    "westafrica",
)


def review_files(pattern="review.csv"):
    for name in HISTORICAL:
        directory = ROOT / name
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        yield from sorted(directory.glob(pattern))
