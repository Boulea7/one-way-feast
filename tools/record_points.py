"""Reconcile ten independently reviewed lists and check proximity to every other ID."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from shapely import Point, from_wkt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.extra import BASE, FIELDS, SRC, csv_bytes, deliver
from tools.verify import rows, expect, distance

DEST = BASE/"records"
COUNTRIES = {"cnroad":"CN", "colombia":"CO", "india":"IN", "vietnam":"VN"}
# Only these eight proximity deferrals passed a second address and landmark review.
OVERRIDES = {
    "m-f6344a4596402": ("m-fd4f13fd6091e","Viviana Mall"),
    "m-ff9646f08429d": ("m-2f2378f1fd215","Centurion Mall"),
    "k-b6835eda233dc": ("k-fb3c4d2719d3d","Hòa Bình Tower"),
    "k-eae45110a7c70": ("k-e52eb46d67ed2","Mipec Tower"),
    "k-31530ab9df1e1": ("k-c64e41d3b80d2","Centre Mall Phạm Hùng"),
    "k-e8b8ac3b2762c": ("k-c617d2fcc9647","Vĩnh Trung Plaza"),
    "k-7805a6c22ffca": ("k-27a5de04c0d26","Citimart Rạch Giá"),
    "k-54a9808899f25": ("k-b7842ee3f3143","Quang Trung 1/25"),
}
AUTO = {"cnroad":{"propose","neighbour","service_building","mall_building"},
        "india":{"propose"},"colombia":{"propose"},"vietnam":{"propose"}}
META = "directory decision review_id precision radius_m old_id old_m peer_id peer_m other_id other_m".split()


def extract():
    for directory, cc in COUNTRIES.items():
        for r in rows(SRC/directory/"review.csv"):
            key = r["review_id"]
            if r["decision"] not in AUTO[directory] and key not in OVERRIDES:
                continue
            expect(r["country"] == cc, key)
            o = {k:r[k] for k in "brand lat lon country city address name source source_id url".split()}
            o["basis"] = r.get("basis") or ("越南肯德基招聘" if cc == "VN" else "印度分店与地标")
            o["evidence"] = r["evidence"] if cc == "CN" else r["note"]
            if key in OVERRIDES:
                nearby, label = OVERRIDES[key]
                expect(nearby == r["nearest_id"] and r["decision"] in ("hold","close"), key)
                if cc == "IN":
                    if key == "m-f6344a4596402":
                        o["evidence"] = "品牌点餐页 323 与地下一层铺位相符，原点在 Korum 商场内。"
                    else:
                        o["url"] = r["jobs_url"]
                        o["evidence"] = "招聘列出 Seawoods 商场分店，餐厅原址 S-40，未核到点餐编号。"
                o["evidence"] += f"邻近旧站对应另一处 {label}。"
            if key == "k-fd85d0223ad95":
                o["evidence"] += "另一旧记录地址也写此铺，坐标却在 El Tesoro 商场。"
            expect(o["url"].startswith("https://") and o["evidence"] and o["address"], key)
            token = "/".join(o[k] for k in ("brand","source","source_id"))
            o["id"] = "add-" + hashlib.sha256(token.encode()).hexdigest()[:13]
            yield o, {
                "directory": directory, "decision": r["decision"], "review_id": key,
                "precision": "building" if r["source"]=="osm" else "poi",
                "radius_m": r.get("radius_m","") if r["source"]=="osm" else "",
                "old_id": r["nearest_id"], "old_km": r["nearest_km"],
            }


REGIONS = {"ae":22,"andes":37,"chinak":43,"chinam":29,"levant":33,"southasia":21}


def field(master, core):
    pre = [p for p in master + [p for p,_ in core] if p["brand"]=="mcd"]
    before = cKDTree(coords(pre))
    for directory, expected in REGIONS.items():
        batch = [r for r in rows(SRC/"field"/directory/"review.csv") if r["decision"]=="propose"]
        expect(len(batch)==expected, directory)
        for r in batch:
            p = {k:r[k] for k in FIELDS if k not in ("evidence","id")}
            p["evidence"] = r["note"]
            token = "/".join(p[k] for k in ("brand","source","source_id"))
            p["id"] = "add-" + hashlib.sha256(token.encode()).hexdigest()[:13]
            expect(p["url"].startswith("https://") and all(p.values()), r["review_id"])
            nearest = r["nearest_id"]
            if directory=="chinam":
                j = before.query(coords([p]))[1][0]
                expect(pre[j]["id"] == nearest and abs(distance(pre[j],p)-float(r["nearest_km"])) < .000051,
                       r["review_id"])
                nearest = ""
            yield p, dict(directory=directory, decision="propose", review_id=r["review_id"],
                          precision="poi", radius_m="", old_id=nearest, old_km=r["nearest_km"])


def check_sources(points, master):
    keys = {(p["source"],p["source_id"]):(p,m) for p,m in points}
    expect(len(keys) == len(points), "Two additions cite the same feature")
    old = {p["id"] for p in master}
    expect(len(old | {p["id"] for p,m in points}) == len(master)+len(points), "Repeated ID")
    expect(all((p.get("source"),p.get("source_id")) not in keys for p in master), "Source reused")
    matches = set()
    for row in rows(BASE/"lineage.csv.gz"):
        key = row["source"],row["source_id"]
        if key in keys:
            expect(row["id"] not in old and row["id"] == keys[key][1]["review_id"], row["id"])
            matches.add(key)
    expect(len(matches) == 299, "Check lineage")
    for row in rows(BASE/"inputs/world.csv.gz"):
        key = row["source"],row["source_id"]
        if key in keys:
            p, meta = keys[key]
            expect(all(row[k]==p[k] for k in ("brand","lat","lon")), p["id"])
            matches.remove(key)
    expect(not matches, "Missing candidates")
    expect({m["review_id"] for p,m in points if m["decision"] in ("hold","close")} == set(OVERRIDES),
           "Address review changed")
    expect(len({m['review_id'] for _,m in points if m['review_id']}) == 299, "Duplicate review cluster")
    expect(Counter(p["country"] for p,_ in points)=={"CN":146,"IN":18,"CO":17,"VN":31,
           "AE":22,"PE":12,"EC":25,"PK":8,"LK":13,"EG":18,"JO":9,"MA":6}, "Country mix")
    expect(Counter(p["brand"] for p,_ in points)=={"mcd":109,"kfc":216}, "Brand mix")
    expect(Counter(p["source"] for p,_ in points)=={"overture":98,"fsq":201,"osm":26}, "Source mix")


def coords(points):
    phi, lam = np.radians([(float(x["lat"]), float(x["lon"])) for x in points]).T
    return np.column_stack((np.cos(phi)*np.cos(lam),np.cos(phi)*np.sin(lam),np.sin(phi)))


def neighbours(master, points):
    for brand in ("kfc","mcd"):
        group = [(a,d) for a,d in points if a["brand"]==brand]
        new = [a for a,d in group]
        old = [p for p in master if p["brand"]==brand]
        other = [p for p in master if p["brand"]!=brand]+[p for p,d in points if p["brand"]!=brand]
        for category,records in (("old",old),("peer",new),("other",other)):
            tree = cKDTree(coords(records))
            _, indexes = tree.query(coords(new), k=[2 if category=="peer" else 1])
            for (p,m),(i,) in zip(group,indexes):
                near = records[i]
                gap = distance(p, near)
                if category=="old":
                    prior = float(m.pop("old_km"))
                    if m["old_id"]:
                        expect(near["id"]==m["old_id"] and abs(gap-prior) < .00051,p["id"])
                expect(gap>.001, "Unresolved colocation "+p["id"])
                m[category+"_id"] = near["id"]
                m[category+"_m"] = f"{gap*1000:.3f}"
    expect(sum(float(m["old_m"])<1000 for _,m in points)==26, "Review dense sites")
    # Opposing rest areas, separate addresses or distinct malls. Recheck if the
    # set of close pairs changes, even when the absolute count stays constant.
    nearby = {frozenset((p["id"],m["peer_id"])) for p,m in points if float(m["peer_m"])<1000}
    expected = [("b29c649e7f170","4b2dc9da1080b"),("3d73818e8f8df","c6ce7f0f9418c"),
                ("a2a779f37af6f","6c3a3ac050579"),("5e5832a248603","db29d060b73b6"),
                ("d51978c3d86c2","19ba7e781b33b"),("046dd5420fbb7","5d818fc9315ab"),
                ("e6272762eb543","7e9f69cb8a621")]
    expect(nearby == {frozenset(("add-"+a,"add-"+b)) for a,b in expected}, "Review pairs")


def landmarks(master, points):
    shapes = {int(r["osm_url"].split("/")[-1]):from_wkt(r["wkt"])
              for file in ("india","landmark","vn")
              for r in rows(SRC/"districts"/(file+".csv"))}
    def position(p):
        return Point(float(p["lon"]), float(p["lat"]))
    fixed = {p["id"]: position(p) for p in master}
    new = {m["review_id"]: position(p) for p,m in points if m["review_id"]}
    for key, own, nearby in (("m-f6344a4596402",194579567,384551648),
                             ("m-ff9646f08429d",510511580,353760926)):
        other = fixed[OVERRIDES[key][0]]
        assert_pair = (shapes[own].contains(new[key]) and shapes[nearby].contains(other)
                       and not shapes[own].intersects(shapes[nearby]))
        expect(assert_pair, "Check adjacent mall evidence "+key)
    expect(shapes[153413633].contains(new["k-fd85d0223ad95"]), "Premium Plaza")
    expect(shapes[35584086].contains(fixed["k-c8efa75dbfb72"]), "El Tesoro")
    for key in ("k-ac1d7fca82ca3","k-5d3dc7e4f9805"):
        expect(shapes[28551320].contains(fixed[key]), "Santafé")
    expect(shapes[686792754].contains(fixed["k-c64e41d3b80d2"]), "Centre Mall")
    expect(not shapes[686792754].covers(new["k-31530ab9df1e1"]), "Parc Mall")


def materialize(write=False):
    master = list(rows(BASE/"stores.csv")) + list(rows(BASE/"updates/extra.csv"))
    core = list(extract())
    points = core + list(field(master,core))
    check_sources(points, master)
    neighbours(master, points)
    landmarks(master, points)
    deliver(DEST/"extra.csv", csv_bytes(FIELDS, [p for p,_ in points]), write)
    audits = (dict(id=p["id"],**m) for p,m in points)
    deliver(DEST/"review.csv", csv_bytes(["id",*META], audits), write)
    print(f"{len(master)} + {len(points)} = {len(master)+len(points)} IDs, including 26 building references.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    materialize(cli.parse_args().write)
