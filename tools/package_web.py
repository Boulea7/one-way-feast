"""Export the verified route orders and store fields for an offline-capable browser."""
import argparse
import base64
import csv
import gzip
import hashlib
import json
from urllib.parse import urlsplit

if __package__:
    from .places import aliases
    from .directory_web import directory
else:
    from places import aliases
    from directory_web import directory
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def csv_rows(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def disclosures():
    root=ROOT/"sources/cn"
    total=json.loads((root/"disclosures.json").read_text())
    entries=csv_rows(root/"disclosures.csv")
    keys=["rows","pages","ambiguous","no_code"]
    if (len({row["city"] for row in entries})!=total["cities"] or
        any(sum(int(row[k]) for row in entries)!=total[k] for k in keys)):
        raise ValueError("City index totals have changed")
    for row in entries:
        url=urlsplit(row["url"])
        if url.scheme!="https" or url.netloc!="www.mcdonalds.com.cn" or not row["url"].startswith(total["source"]+"?"):
            raise ValueError("Unexpected restaurant notice URL")
    return [[r["city"],int(r["rows"]),int(r["pages"]),int(r["ambiguous"]),r["url"]]
            for r in sorted(entries,key=lambda s:-int(s["rows"]))]


def supplements(folder, stores):
    root = folder / "records"
    first = csv_rows(folder/"updates/extra.csv")
    stage = json.loads((folder/"updates/plan.json").read_text())
    if first != stage["extra"]:
        raise ValueError("The former supplement is out of date")
    checks = {r["id"]:r for r in csv_rows(root/"review.csv")}
    extra = csv_rows(root/"extra.csv")
    for r in extra:
        url = urlsplit(r["url"])
        if url.scheme != "https" or not url.hostname or url.username:
            raise ValueError("Unexpected source URL")
        r.update({k:checks[r["id"]][k] for k in ("precision","radius_m","review_id","directory")})
    stats = json.loads((root/"summary.json").read_text())
    plans = {}
    for name, base in (("control",root/"control"),("record",root)):
        items = stores + first + (extra if name=="record" else [])
        index = {r["id"]:i for i, r in enumerate(items)}
        if len(index)!=len(items):
            raise ValueError("Reused point ID")
        plans[name] = {}
        for key, series in stats[name]["routes"].items():
            path = base/f"{key}.csv"
            if hashlib.sha256(path.read_bytes()).hexdigest() != series["route_sha256"]:
                raise ValueError("Recompute the edition summary")
            order = [index[r["id"]] for r in csv_rows(path)]
            expect = {i for i,r in enumerate(items) if key=="both" or r["brand"]==key}
            if set(order)!=expect or len(order)!=len(expect):
                raise ValueError("Broken route")
            plans[name][key]=order
    return dict(stats=stats, extra=extra, plans=plans)


def package(folder, dest):
    stores = csv_rows(folder/"stores.csv")
    keys = ["id","lat","lon","country","city","address","name","sources","flags","region","ref"]
    nodes = [[float(s[k]) if k in ("lat","lon") else s[k] for k in keys] for s in stores]
    cities=aliases(stores,csv_rows(folder/"places.csv"))
    print(sum(r is not None for r in cities),"nearby place labels")
    links={}
    for b in ("mcd","kfc"):
        for row in csv_rows(ROOT/f"sources/locators/{b}/locators.csv"):
            if row["type"] in ("locator","brand") and row["url"]:
                link=urlsplit(row["url"])
                if link.scheme not in ("http","https") or not link.hostname or link.username:
                    raise ValueError("Unexpected locator link")
                links[b+"/"+row["country"]]=[row["type"],row["url"],row["note"]]
    index = {s["id"]:i for i,s in enumerate(stores)}
    summary = json.loads((folder/"summary.json").read_text())
    routes = {}
    for b in ("both","mcd","kfc"):
        order = [index[r["id"]] for r in csv_rows(folder/f"routes/{b}.csv")]
        expect = {i for i,r in enumerate(stores) if b=="both" or r["brand"]==b}
        if len(order)!=len(expect) or set(order)!=expect:
            raise ValueError("Incomplete route")
        routes[b]=order
    markets = [[r["country"],r["brand"],int(r["snapshot"]),int(r["benchmark"]),r["as_of"],int(r["single_source"])]
               for r in csv_rows(folder/"markets.csv")]
    totals = {r["brand"]:int(r["stores"]) for r in csv_rows(ROOT/"sources/brand/global.csv")
              if r["as_of"]=="2026-09-30"}
    totals["both"] = totals["mcd"]+totals["kfc"]
    data = dict(nodes=nodes,cities=cities,links=links,orders=routes,markets=markets,summary=summary,notices=disclosures(),directory=directory(),
                editions=supplements(folder, stores),
                selection=json.loads((folder/"selection.json").read_text()),official=totals,
                ice=json.loads((folder/"iceland.json").read_text()),unlocated=len(csv_rows(folder/"unlocated.csv")))
    blob = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    compressed = gzip.compress(blob,compresslevel=9,mtime=0)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text('/* Modified extracts, ODbL 1.0 https://opendatacommons.org/licenses/odbl/1-0/ | © OpenStreetMap contributors | Overture Maps | Foursquare | All The Places. See NOTICE.txt */\n'
                    'window.FEAST="'+base64.b64encode(compressed).decode()+'";\n')
    print(len(stores),len(blob),"bytes;",dest.stat().st_size,"packaged")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--folder",type=Path,default=ROOT/"data")
    p.add_argument("--output",type=Path,default=ROOT/"docs/tour.js")
    args=p.parse_args()
    package(args.folder,args.output)
