"""Audit public price statistics and an ID cross-check. No restaurant addresses or coordinates exported."""
import argparse
import csv
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
from time import sleep
from urllib.parse import quote, unquote, urlsplit
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
HOST = "https://drivethruindex.com"
NATIONAL = HOST + "/brands/kfc-cn"
REGION = NATIONAL + "/tibet"
CITY = HOST + "/prices/tibet/" + quote("拉萨")
EXAMPLE = HOST + "/restaurants/cn/xz/" + quote("山南") + "/kfc-XJV018"
PRICES_AS_OF = "2026-12-06"
LOCAL = "https://bizlocationdb.com/locations/kfc"
CREDIT = "Drive Thru Index"
CODE = re.compile(r'^/restaurants/cn/xz/([^/]+)/kfc-([A-Za-z0-9-]+)$')


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ensure(condition, msg):
    if not condition:
        raise ValueError(msg)


class Table(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.rows, self.links, self.cells, self.hrefs = [], set(), [], []
        self.buf = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.cells, self.hrefs = [], []
        if tag == "td":
            self.buf = ""
        if tag == "a":
            path = unquote(urlsplit(dict(attrs).get("href", "")).path)
            self.links.add(path)
            if self.buf is not None:
                self.hrefs.append(path)

    def handle_data(self, data):
        if self.buf is not None:
            self.buf += data

    def handle_endtag(self, tag):
        if tag == "td" and self.buf is not None:
            self.cells.append(self.buf.strip())
            self.buf = None
        if tag == "tr" and self.cells:
            self.rows.append((self.cells, self.hrefs))


def digest(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def rows_from_page(text, base):
    ensure("You are welcome to quote any figure on this page." in text, "Review citation terms")
    ensure(re.search(r'"dateModified"\s*:\s*"'+PRICES_AS_OF+'"', text), "Page date changed")
    result = {}
    for cells, hrefs in Table(text).rows:
        if len(cells) != 5 or not cells[0].isdigit() or len(hrefs) != 1:
            continue
        if not hrefs[0].startswith("/brands/kfc-cn/"):
            continue
        region = cells[1]
        ensure(region not in result, "Duplicate region")
        result[region] = (int(cells[4].replace(",", "")), HOST + hrefs[0])
    national = re.search(r"across ([0-9,]+) restaurants in China", text)
    ensure(national is not None and int(national[1].replace(",", "")) == 14228, "National count changed")
    ensure(len(result) == 31 and sum(n for n,_ in result.values()) == 14228, "Province rows changed")
    rows = []
    for old in read(base / "cn-kfc-regions.csv"):
        region = old["region"].removesuffix(" Province")
        n, url = result.pop(region)
        raw = int(old["rows"])
        rows.append(dict(region_zh=old["region_zh"], region=region, menu_count=n,
                         directory_ids=raw, difference=n-raw, price_date=PRICES_AS_OF,
                         menu_source=CREDIT, national_url=NATIONAL, region_url=url,
                         directory_source="BizLocationDB", directory_url=LOCAL,
                         directory_license="https://creativecommons.org/licenses/by/4.0/"))
    ensure(not result, "Missing region")
    return rows


def compare(rows, base):
    old = read(base / "cn-kfc-regions.csv")
    ensure(len(rows) == len(old) == 31, "Expected 31 regions")
    for r, source in zip(rows, old, strict=True):
        ensure(r["region_zh"] == source["region_zh"] and int(r["directory_ids"]) == int(source["rows"]), "Source drift")
        ensure(int(r["menu_count"]) - int(r["directory_ids"]) == int(r["difference"]), "Invalid difference")
    positive = [int(r["difference"]) for r in rows if int(r["difference"])>0]
    stats = (sum(int(r["menu_count"]) for r in rows),sum(int(r["directory_ids"]) for r in rows),
             len(positive),sum(positive),sum(-int(r["difference"]) for r in rows if int(r["difference"]) < 0))
    ensure(stats == (14228,15725,15,324,1821), f"Counts changed: {stats}")
    return dict(zip(("menu_count","directory_ids","more_menu_regions","positive_sum","absolute_negative_sum"),stats))


def urls(table):
    return {match[2]:match[1] for path in table.links if (match:=CODE.fullmatch(path))}


def spot_check(tibet, lhasa, example, base):
    regional,cities = urls(Table(tibet)),urls(Table(lhasa))
    local = read(base/"cn-kfc.csv")
    original = {r["id"] for r in local}
    subset = {r["id"] for r in local if r["region"]=="Tibet"}
    province = set(regional) | set(cities)
    other = {key for key,name in regional.items() if name != "拉萨"}
    ensure(set(cities.values())=={"拉萨"}, "Unexpected city")
    ensure(len(original) == 15725 and len(local) == 15725, "Check directory IDs")
    result = (len(subset),len(province),len(cities),len(cities.keys() & original),
              len(other),len(other & original),len(subset-province))
    ensure(result == (16,24,15,15,9,0,1), f"Sample IDs changed: {result}")
    dates = sorted(set(re.findall(r'checked (2026-\d{2}-\d{2})',example)))
    ensure("XJV018" in other and PRICES_AS_OF in dates and "2026-12-25" in dates,"Review store sample")
    return dict(province_url=REGION, city_url=CITY, example_url=EXAMPLE,
                example_check_dates=dates, regional_directory_ids=result[0], regional_menu_ids=result[1],
                city_menu_ids=result[2], matched_in_directory_city=result[3], outside_city_menu_ids=result[4],
                matched_in_directory_outside=result[5], directory_ids_not_seen=result[6])


def fetch(url):
    # Four linked public HTML documents only; no map calls or API requests.
    with urlopen(url, timeout=24) as response:
        ensure(response.headers.get_content_type()=="text/html", "Not an HTML document")
        content=response.read(600000)
    ensure(len(content)<600000, "Unexpected document size")
    return content.decode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--base", type=Path,default=HERE,help="Directory containing cn-kfc.csv and cn-kfc-regions.csv")
    external = cli.add_mutually_exclusive_group()
    external.add_argument("--live", action="store_true",help="Recheck four public HTML documents, 3 s apart")
    external.add_argument("--samples", type=Path,help="Read four previously retrieved documents from a private directory")
    cli.add_argument("--write",action="store_true",help="Generate a new, dated comparison")
    args=cli.parse_args()
    table=HERE/"dti.csv"
    summary=HERE/"dti.json"
    if args.live or args.samples:
        docs=[]
        for url,filename in [(NATIONAL,"china.html"),(REGION,"xz.html"),(CITY,"lhasa.html"),(EXAMPLE,"xjv018.html")]:
            if args.live and docs:
                sleep(3)
            docs.append(fetch(url) if args.live else (args.samples/filename).read_text(encoding="utf-8"))
        rows=rows_from_page(docs[0],args.base)
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        data=buf.getvalue()
        report={"source":CREDIT,"url":NATIONAL,"checked":PRICES_AS_OF,
                "retrieved":"2026-12-26","scope":"KFC only, public price counts, no row-level redistribution",
                "comparison":compare(rows,args.base),"sample":spot_check(*docs[1:],args.base),
                "csv_sha256":digest(data)}
        if args.write:
            table.write_text(data,encoding="utf-8")
            summary.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        else:
            ensure(report==json.loads(summary.read_text(encoding="utf-8")), "Compare changed source before reusing")
    elif args.write:
        cli.error("--write needs --live or --samples")
    report=json.loads(summary.read_text(encoding="utf-8"))
    ensure(report["csv_sha256"]==digest(table.read_text(encoding="utf-8")), "Table modified")
    ensure(report["comparison"]==compare(read(table),args.base),"Summary mismatch")
    print(report["comparison"])


if __name__=="__main__":
    main()
