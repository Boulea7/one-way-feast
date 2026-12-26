"""Check the link inventory against the reporting markets. Does not contact websites."""
from collections import Counter
from datetime import date
import csv
from pathlib import Path
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def check():
    markets = {r["country"]: r["market"] for r in rows(HERE.parents[2] / "data/markets.csv")
               if r["brand"] == "mcd"}
    links = rows(HERE / "locators.csv")
    if len(links) != len(markets) or {r["country"]: r["market"] for r in links} != markets:
        raise ValueError("Expected one row for each McDonald's reporting market")
    for row in links:
        date.fromisoformat(row["checked"])
        if row["type"] not in ("locator", "brand", "unverified") or not row["note"]:
            raise ValueError(row["country"])
        url = urlsplit(row["url"])
        if row["type"] == "unverified":
            if row["url"]:
                raise ValueError("Unverified link present")
        elif url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("Expected a public https link")
    print(len(links), dict(Counter(r["type"] for r in links)))


if __name__ == "__main__":
    check()
