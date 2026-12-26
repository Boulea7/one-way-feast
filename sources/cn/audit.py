"""Recount official mainland sample tables in memory without publishing their rows."""

import hashlib
import json
import re
from html.parser import HTMLParser
from urllib.request import Request, urlopen

PAGES = [
    ("https://www.mcdonalds.com.cn/page/giftcard-available-stores/", ["餐厅", "地址"]),
    ("https://www.mcdonalds.com.cn/news/20261008-McCrispy/", ["城市", "餐厅名称", "地址"]),
]


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self.rows[-1].append("".join(self.cell).strip())
            self.cell = None


def summarize(html, url, header):
    parser = Table()
    parser.feed(html)
    date = re.search(r"<time[^>]*>(\d{4}\.\d{2}\.\d{2})</time>", html)
    if not date or len(parser.rows) < 2 or parser.rows[0] != header:
        raise ValueError(f"Unexpected source structure at {url}")
    rows = parser.rows[1:]
    if any(len(row) != len(header) or not all(row) for row in rows):
        raise ValueError(f"Incomplete cell data at {url}")
    # Hash the parsed table so navigation or analytics changes do not affect the digest.
    canonical = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    result = {
        "url": url,
        "page_date": date[1].replace(".", "-"),
        "rows": len(rows),
        "distinct_names": len({row[-2] for row in rows}),
        "distinct_addresses": len({row[-1] for row in rows}),
        "table_sha256": hashlib.sha256(canonical).hexdigest(),
    }
    if header[0] == "城市":
        result["distinct_cities"] = len({row[0] for row in rows})
    return result


def audit():
    for url, header in PAGES:
        req = Request(url, headers={"User-Agent": "OneWayFeast/1.0 (public table audit)"})
        with urlopen(req, timeout=30) as response:
            yield summarize(response.read().decode("utf-8"), url, header)


if __name__ == "__main__":
    print(json.dumps(list(audit()), indent=2, ensure_ascii=False))
