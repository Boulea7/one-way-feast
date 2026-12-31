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
if __package__:
    from sources.cn.lookup import index_data
else:
    import sys
    sys.path.insert(0, str(ROOT))
    from sources.cn.lookup import index_data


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


def apply_changes(folder, before):
    changes = csv_rows(folder / "extra.csv")
    removed = csv_rows(folder / "remove.csv")
    ids = {r["id"] for r in removed}
    if len(ids) != len(removed) or not ids <= {r["id"] for r in before}:
        raise ValueError(f"Unknown or repeated removal in {folder}")
    for row in changes + removed:
        links = row["url"].split("|")
        if row.get("second_url"):
            links.extend(row["second_url"].split("|"))
        for link in links:
            url = urlsplit(link)
            if (url.scheme != "https" or not url.hostname or url.username is not None
                    or any(c.isspace() for c in link)):
                raise ValueError("Unexpected evidence URL")
    # Same address space as routeFor(): retained rows followed by replacements.
    return [p for p in before if p["id"] not in ids] + changes, dict(changes=changes, removed=removed)


def rank_deltas(order, reference, retained):
    """Encode indices in a previous order's rank space. New indices follow its last rank."""
    ranks = {retained[v]: i for i, v in enumerate(reference) if v in retained}
    prev, result = 0, []
    for index in order:
        rank = ranks.get(index, len(reference) + index)
        result.append(rank - prev)
        prev = rank
    return result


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
    reviewed = folder / "revised"
    field = folder / "fieldcheck"
    old = stores + first + extra
    updated, revision = apply_changes(reviewed, old)
    latest, fieldcheck = apply_changes(field, updated)
    groups = csv_rows(ROOT / "sources/field/dec_address/groups.csv")
    fieldcheck["addresses"] = [[float(r["min_m"]), float(r["max_m"]), r["ids"].split("|")]
                                for r in groups]
    affected = [key for _, _, group in fieldcheck["addresses"] for key in group]
    active = {p["id"] for p in latest}
    prior = {p["id"] for p in updated}
    paired = {r["id"] for r in fieldcheck["removed"] if r["same_as"] in active}
    if len(set(affected)) != len(affected) or len(set(affected) - active) != 6 \
            or not set(affected) - active <= prior & paired:
        raise ValueError("Address screen does not match the field-check register")
    nearby = csv_rows(ROOT / "sources/field/dec_locator/nearby.csv")
    rows = [r for r in nearby if r["decision"] == "add"]
    if any(r["id"] not in active - prior or r["nearest_id"] not in prior for r in rows):
        raise ValueError("An outlet comparison belongs to a different register")
    fieldcheck["comparisons"] = [[r["id"], r["nearest_id"], float(r["nearest_km"])] for r in rows]
    mainland = [p for p in latest if p["country"] == "CN"]
    fieldcheck["mainlandSites"] = len({(float(p["lat"]), float(p["lon"])) for p in mainland})
    # Geographic inferences and map labels must not replace the export fields.
    keys = {s["id"] for s in mainland}
    areas = csv_rows(ROOT / "sources/field/dec_labels/areas.csv")
    members = csv_rows(ROOT / "sources/field/dec_labels/membership.csv")
    indices = {a["osm_version"]: i for i,a in enumerate(areas)}
    branches = csv_rows(ROOT / "sources/field/dec_labels/branches.csv")
    if (len(areas) != len(indices) or len(members) != len(keys) or {r["id"] for r in members} != keys
            or len(branches) != len({r["id"] for r in branches})
            or not {r["id"] for r in branches} <= keys):
        raise ValueError("District or branch labels disagree with the register")
    fieldcheck["areas"] = [[a["zh"], a["en"]] for a in areas]
    levels = ("region", "county", "localadmin", "locality")
    fieldcheck["areaLabels"] = [[r["id"], *[indices[r[l]] if r[l] else -1 for l in levels]]
                               for r in members]
    fieldcheck["branchLabels"] = [[r["id"], r["branch"], int(r["source"].split("/")[1]),
                                   int(r["version"])] for r in branches]
    # Keep the old rank of every retained point, even across a removal.
    # A moved point gets a new slot, like every other replacement.
    removed_ids = {r["id"] for r in fieldcheck["removed"]}
    retained = {}
    fieldcheck["retiredSlots"] = []
    for i, row in enumerate(updated):
        if row["id"] in removed_ids:
            fieldcheck["retiredSlots"].append(i)
        else:
            retained[i] = len(retained)
    stats["revised"] = json.loads((reviewed / "summary.json").read_text())
    stats["fieldcheck"] = json.loads((field / "summary.json").read_text())
    plans = {}
    for name, base, items in (("control", root/"control", stores + first),
                              ("record", root, old), ("revised", reviewed, updated),
                              ("fieldcheck", field, latest)):
        index = {r["id"]:i for i, r in enumerate(items)}
        if len(index)!=len(items):
            raise ValueError("Reused point ID")
        plans[name] = {}
        if set(stats[name]["routes"]) != {"both", "kfc", "mcd"}:
            raise ValueError(f"Missing routes in {name}")
        for key, series in stats[name]["routes"].items():
            path = base/f"{key}.csv"
            if hashlib.sha256(path.read_bytes()).hexdigest() != series["route_sha256"]:
                raise ValueError("Recompute the edition summary")
            order = [index[r["id"]] for r in csv_rows(path)]
            expect = {i for i,r in enumerate(items) if key=="both" or r["brand"]==key}
            if set(order)!=expect or len(order)!=len(expect) or series["stops"] != len(order):
                raise ValueError("Broken route")
            plans[name][key] = rank_deltas(order, plans["revised"][key], retained) if name == "fieldcheck" else order
    return dict(stats=stats, extra=extra, plans=plans, fieldcheck=fieldcheck, **revision)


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
    mainland = csv_rows(ROOT/"sources/brand/mainland.csv")
    if (sorted(r["brand"] for r in mainland)!=["kfc","mcd"] or
            any(r["country"]!="CN" or r["as_of"]!="2026-09-30" for r in mainland)):
        raise ValueError("Expected one mainland China Q3 count for each chain")
    data = dict(nodes=nodes,cities=cities,links=links,orders=routes,markets=markets,summary=summary,notices=disclosures(),noticeLookup=index_data(),directory=directory(),
                editions=supplements(folder, stores),
                selection=json.loads((folder/"selection.json").read_text()),official=totals,
                mainlandOfficial=sum(int(r['stores']) for r in mainland),
                mainlandByBrand={r["brand"]:int(r["stores"]) for r in mainland},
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
