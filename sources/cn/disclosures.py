"""Count public McDonald's restaurant notices by city. No images or geocoding.

Use --fetch once with a fresh cache. A rerun without --fetch is offline.
Only aggregate city totals, checksums and index links leave the cache.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

HOST = "https://www.mcdonalds.com.cn"
INDEX = HOST + "/index/Quality/publicinfo/deliveryinfo"
AGENT = "OneWayFeast/1.0"
HERE = Path(__file__).resolve().parent


def url(city, page):
    parts = {}
    if city:
        parts["data[Search][city]"] = city
    if page > 1:
        parts["page"] = page
    return INDEX + ("?" + urlencode(parts) if parts else "")


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def cities(text):
    select, = re.findall(r'<select[^>]*id="SearchCity"[^>]*>(.*?)</select>', text, re.S)
    names = [html.unescape(x) for x in re.findall(r'<option value="([^"]+)"', select)]
    if not names or len(names) != len(set(names)) or any(not name.isalpha() for name in names):
        raise ValueError("Check the city list")
    return names


def parse(text, city, page):
    table, = re.findall(r'<tbody[^>]*>(.*?)</tbody>', text, re.S)
    pager = re.search(r'class="page-pagination"[^>]*>(.*?)</div>', text, re.S)
    numbers = []
    if pager:
        items = pager[1]
        numbers = list(map(int, re.findall(r'<a [^>]*>\s*(\d+)\s*</a>', items)))
        selected = re.findall(r'<li class="active">\s*<a [^>]*>\s*(\d+)', items)
        if numbers and selected != [str(page)]:
            raise ValueError(f"Wrong page number {selected}, expected {page}")
    if page > 1 and not numbers:
        raise ValueError("Missing page numbers")
    rows = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', table, re.S):
        a, b, c = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        def value(cell):
            return html.unescape(re.sub(r'<.*?>', '', cell.split('</span>')[-1])).strip()
        if value(a) != city or not value(b):
            raise ValueError(f"Wrong or missing city ({value(a)}) or name")
        paths = sorted(set(re.findall(r'/license/(\d+)/', c)))
        # The two licence links on the same row can disagree. Never split
        # a row into multiple stores or treat a common static image as ID.
        rows.append([sha(value(b)), sha(paths[0]) if len(paths) == 1 else "", len(paths)])
    if not rows:
        raise ValueError("No notices")
    return {"last": max(numbers, default=1), "rows": rows}


class Directory:
    def __init__(self, cache, fetch):
        self.cache = cache
        self.fetch = fetch
        self.ready = 0.
        self.robots = None

    def download(self, location):
        if self.robots is not None and not self.robots.can_fetch(AGENT, location):
            raise PermissionError(location)
        time.sleep(max(0, self.ready - time.monotonic()))
        req = Request(location, headers={"User-Agent": AGENT})
        try:
            with urlopen(req, timeout=25) as response:
                body = response.read(1_000_001)
                if len(body) > 1_000_000:
                    raise ValueError("Unexpected HTML size")
                return body.decode("utf-8-sig")
        finally:
            self.ready = time.monotonic() + 2.5

    def get(self, city="", page=1):
        loc = url(city, page)
        path = self.cache / (sha(loc) + ".json")
        if not path.exists():
            if not self.fetch:
                raise FileNotFoundError(f"Not cached: {loc}")
            if self.robots is None:
                rules = self.download(HOST + "/robots.txt")
                self.robots = RobotFileParser()
                self.robots.parse(rules.splitlines())
            body = self.download(loc)
            record = parse(body, city, page) if city else {"cities": cities(body)}
            record["date"] = str(datetime.now(timezone.utc).date())
            record["url"] = loc
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            tmp.replace(path)
        value = json.loads(path.read_text(encoding="utf-8"))
        if value["url"] != loc:
            raise ValueError("Wrong cache key")
        return value


def counts(rows):
    codes = {r[1] for r in rows if r[1]}
    return {"rows": len(rows), "names": len({r[0] for r in rows}),
            "unique_unambiguous_codes": len(codes),
            "no_code": sum(r[2] == 0 for r in rows), "ambiguous": sum(r[2] > 1 for r in rows),
            "repeats": sum(r[2] == 1 for r in rows) - len(codes)}


def summarize(directory):
    base = directory.get()
    names = base["cities"]
    dates, all_rows, report, failures = {base["date"]}, [], [], []
    for i, name in enumerate(names, 1):
        try:
            page = directory.get(name)
            size = page["last"]
            records = []
            for j in range(1, size + 1):
                if j > 1:
                    page = directory.get(name, j)
                if page["last"] != size:
                    raise ValueError(f"Last page changed from {size} to {page['last']}")
                if j < size and len(page["rows"]) != 10:
                    raise ValueError(f"Unexpected number of rows on page {j}")
                dates.add(page["date"])
                records.extend(page["rows"])
        except (URLError, TimeoutError, ValueError) as err:
            if isinstance(err, HTTPError) and err.code in (403, 429):
                raise
            print(i, name, str(err), flush=True)
            failures.append(name)
            if len(failures) >= 4:
                raise
            continue
        all_rows.extend(records)
        report.append({"city": name, "pages": size, **counts(records),
                       "digest": sha(json.dumps(records, separators=(",", ":"))),
                       "url": url(name, 1)})
        print(i, "/", len(names), name, size, len(records), "total", len(all_rows), flush=True)
    if failures:
        raise RuntimeError(f"Incomplete cities {failures}. Inspect before resuming.")
    summary = {"source": INDEX, "dates_utc": sorted(dates), "cities": len(names),
               "pages": sum(r["pages"] for r in report), **counts(all_rows)}
    return report, summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, required=True)
    cli.add_argument("--fetch", action="store_true", help="Enable sequential public HTML requests")
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if args.fetch:
        args.cache.mkdir(parents=True, exist_ok=True)
    report, summary = summarize(Directory(args.cache, args.fetch))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "disclosures.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(report[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(report)
    raw = json.dumps(summary, ensure_ascii=False, indent=2)
    (args.out / "disclosures.json").write_text(raw + "\n", encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
