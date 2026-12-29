"""North-up, locally projected Mexico diagrams. Reuse the address atlas's vector layers."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from shapely import Point, box
from shapely.affinity import affine_transform
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from sources.field.dec_mexico.audit import indexed, point
from sources.field.dec_recheck.audit import meters, rows
from sources.field.dec_recheck.map.atlas import CREDIT, EXTENT, LAYERS, LIMIT, dpath, streets
from sources.field.dec_stores.map.island import check_path
from tools.extra import deliver
from tools.verify import expect

# DENUE ID, comparison target, labels and distance description. A pin in
# the directory, a restaurant, and a landmark must remain distinguishable.
PAIRS = {
    "9469356": ("k-9e349e20ce418", "65 街", "67 街", "不同门牌", "新旧两家店", "476 号", "65 街 · 临街点"),
    "12296890": ("11786131", "有铺号", "无铺号", "只计一站", "同街区两条记录", "A15、A16", "名录 · 临街点"),
    "12297210": ("k-661440d949eca", "汽车站", "旧店", "不同门牌", "汽车站与既有店", "汽车站", "车站楼体"),
    "9407491": ("old", "校正后", "校正前", "同一编号", "坐标更正", "610 号", "名录 · 临街点"),
    "9438205": ("MX400", "名录点", "官网点", "图钉偏差", "官网与名录", "24022 号", "名录 · 临街点"),
    "9472120": ("9472120", "餐厅", "名录点", "同一门店", "餐厅与名录点", "437 店", "餐厅建筑"),
    "8696234": ("8696234", "地块", "名录点", "同一商场", "地块中心与名录点", "905 店", "商场地块"),
    "12297262": ("12297262", "楼体", "共用点", "两家共点", "商场与名录共用点", "6000 号", "商场楼体"),
    "6814013": ("6814013", "楼体", "共用点", "两家共点", "商场与名录共用点", "1401 号", "商场楼体"),
    "11749157": ("11749157", "商场", "名录点", "同一商场", "商场与名录点", "1100 号", "商场地标"),
    "8833818": ("w183910706", "名录点", "沃尔玛", "邻近地标", "名录点与超市中心", "203 号", "名录 · 临街点"),
    "9307697": ("w915927361", "名录点", "邻楼", "邻近地标", "邻楼名称待核", "3380 号", "名录 · 临街点"),
    "9687565": ("w868854301", "名录点", "路口侧", "邻街参照", "与马德罗街最近点", "11 号地", "名录 · 临街点"),
    "11729584": ("w765781371", "4707 号", "路口侧", "邻街参照", "与 San Carlos 街", "1 号铺", "名录 · 临街点"),
    "6864035": ("old", "705 号", "旧坐标", "同一编号", "705 号坐标更正", "30 号铺", "名录 · 临街点"),
    "6864167": ("6864035", "700 号", "705 号", "分属两店", "1100 与 1123 店", "1100 店", "餐厅建筑"),
    "6202306": ("6202306", "沃尔玛", "名录点", "名录偏移", "楼体与名录点", "189 店", "沃尔玛楼体"),
    "6742354": ("6742354", "商场", "名录点", "同一商场", "楼体与名录点", "DD-215", "商场楼体"),
    "": ("6303724", "397 店 · 移出", "另址", "两家闭店", "两处历史位置", "397 店", "旧点 · 已移出"),
}
GROUPS = (("9469356", "12296890", "12297210", "9687565"),
          ("9472120", "8696234", "12297262", "6814013", "11749157"),
          ("9407491", "9438205"), ("8833818", "9307697", ""),
          ("11729584", "6864035", "6864167", "6202306", "6742354"))
# Keep metropolitan-scale road requests small. The first group has the largest extent.
MERGES = indexed("duplicates", "drop")
ALIASES = tuple(MERGES)
DISPLACED = "m-da1edbf320eba"
GROUPS += (ALIASES[:3], ALIASES[3:6], ALIASES[6:10], ALIASES[10:14], ALIASES[14:], (DISPLACED,))
UNIT = math.radians(6371008.8)
OUT = HERE/"atlas.json"
PIN = "79588c57397e6786a9040e93fa64e4af5cc4de3f285676382fce45f563c9167c"


def region(center, scale):
    x, y = center.x, center.y
    dx, dy = 190/(scale*UNIT*math.cos(math.radians(y))), 129/(scale*UNIT)
    return box(x-dx, y-dy, x+dx, y+dy)


def request(views):
    code = ["[out:json][timeout:90];("]
    for street, inset in views:
        road = "trunk|primary|secondary|tertiary|motorway"
        if street.bounds[2]-street.bounds[0] < .021:
            road += "|residential|unclassified|pedestrian|living_street"
        for plan, tags in [(street, [f'["highway"~"^({road})(_link)?$"]',
                                      '["waterway"~"river|canal"]', '["natural"="water"]']),
                           (inset, ['["building"]', '["highway"]', '["leisure"~"^(park|garden)$"]', '["natural"="water"]'])]:
            left, bottom, right, top = plan.bounds
            code.extend(f"  way({bottom:.6f},{left:.6f},{top:.6f},{right:.6f}){tag};" for tag in tags)
    return "\n".join(code+[');out geom;', ''])


def viewport(site, other):
    center = Point((site.x+other.x)/2, (site.y+other.y)/2)
    parallel = UNIT*math.cos(math.radians(site.y))
    scale = min(101/max(.1, abs(center.x-site.x)*parallel), 49/max(.1, abs(center.y-site.y)*UNIT), 1.54)
    return center, parallel, scale


def frames():
    from shapely.ops import nearest_points
    review = indexed("review", "denue")
    observed = {k: point(p) for k, p in indexed("signals").items()}
    added = {r["review_id"].split("-")[-1]: r for r in rows(HERE.parent/"extra.csv")}
    wanted = {"k-17f6a3085a1f7", "k-cb45644c169f3", "m-51f9b63209785", "k-9e349e20ce418", "k-661440d949eca"}
    wanted.update(("m-39468b253349b", "m-86ed3e1a95e47"))
    wanted.update(MERGES)
    wanted.update(r["keep"] for r in MERGES.values())
    old = {r["id"]: point(r) for r in rows(ROOT/"data/revised/stops.csv") if r["id"] in wanted}
    markers = {r["key"]: point(r) for r in rows(HERE.parents[1]/"dec_stores/markers.csv")
               if r["market"] == "MX"}
    geo = {f["id"]: shape(f["geometry"])
           for f in json.loads((HERE.parent/"places.geojson").read_text())["features"]}
    expect(review.keys() == PAIRS.keys(), "Missing diagram")
    for k, (target, *labels) in PAIRS.items():
        row = added.get(k, review[k])
        site = point(row) if k else old[row["id"]]
        if target == "old":
            other = old[row["id"]]
        elif target in old:
            other = old[target]
        elif target.startswith("w"):
            ref = geo[target]
            other = ref.centroid if ref.geom_type == "Polygon" else nearest_points(site, ref)[1]
        elif target.startswith("MX"):
            other = markers[target]
        else:
            other = observed[target]
        center, parallel, scale = viewport(site, other)
        outline = geo.get("w"+row.get("source_id", "").removeprefix("way/")) if row.get("source") == "osm" else None
        # Town Square's reference is inside a large pedestrian block. Include its two streets.
        detail = .78 if k == '11749157' else 1.5
        if outline:
            west, south, east, north = outline.bounds
            detail = min(1.8, 137/max(1., parallel*max(site.x-west, east-site.x)),
                         80/max(1., UNIT*max(site.y-south, north-site.y)))
        yield k, (row["id"], labels, site, other, outline, center, scale, detail)


    for k, row in MERGES.items():
        site, other = old[row["keep"]], old[k]
        center, _, scale = viewport(site, other)
        labels = ["保留点", "重号", "同一门店", "保留点与移出点", row["house"]+" 号", "保留点 · 附近街道"]
        yield k, (k, labels, site, other, None, center, scale, 1.08)


    # 7027 has no confirmed successor. These are the two *existing* points at
    # the address. The much longer regional comparison is drawn in coast.py.
    site, other = old["m-39468b253349b"], old["m-86ed3e1a95e47"]
    center, _, scale = viewport(site, other)
    labels = ["KAP", "027", "已收两站", "商场附近的两站", "KAP", "已收录门店"]
    yield DISPLACED, (DISPLACED, labels, site, other, None, center, scale, 1.18)


def requests():
    cases = dict(frames())
    for index, keys in enumerate(GROUPS):
        plans = []
        for k in keys:
            _, _, site, _, _, center, scale, detail = cases[k]
            plans.append((region(center, scale), region(site, min(detail, scale) if scale>.24 else detail)))
        yield HERE/f"{index}.ql", request(plans).encode()


def frame(site, other, outline, center, scale, background):
    dx = scale*UNIT*math.cos(math.radians(center.y))
    dy = -scale*UNIT
    t = [dx, 0, 0, dy, 176-center.x*dx, 112-center.y*dy]

    def xy(p):
        return [round(v, 2) for v in affine_transform(p, t).coords[0]]

    step = 10**math.floor(math.log10(64/scale))
    unit = next(step*i for i in (5, 2, 1) if step*i*scale <= 64)
    path = dpath(affine_transform(outline, t).intersection(LIMIT)) if outline is not None else ""
    result = dict(stop=xy(site), old=[xy(other)] if other is not None else [],
                  bar=unit, width=round(unit*scale, 2), outline=path, adjacent="")
    if background is None:
        return result
    frame_box = region(center, scale)
    parts = defaultdict(list)
    for layer, g, _ in background:
        if not frame_box.intersects(g) or (layer in ("alley", "block") and scale < .24):
            continue
        cut = affine_transform(g, t).intersection(LIMIT)
        if cut.is_empty or (layer == "block" and cut.area < 9):
            continue
        piece = dpath(cut.simplify(.45))
        if piece:
            parts[layer].append(piece)
    return dict(result, layers={k: "".join(sorted(set(v))) for k, v in sorted(parts.items())})


def build(archive=None):
    cases = dict(frames())
    review = indexed("review", "denue")
    audits = indexed("distances", "drop")
    observed = indexed("signals")
    maps, files = {}, []
    for number, group in enumerate(GROUPS):
        background = None
        if archive:
            blob = (archive/f"{number}.json").read_bytes()
            data = json.loads(blob)
            expect(data["elements"] and "remark" not in data, "Overpass response incomplete")
            files.append(dict(date=data["osm3s"]["timestamp_osm_base"], sha256=sha256(blob).hexdigest()))
            background = list(streets(data))
        for key in group:
            sid, labels, site, other, shape_, center, scale, detail = cases[key]
            # Plaza Cristal contrasts the two source rows. Keep the precise
            # survey positions in this view and the route pin in the inset.
            compare = point(observed[key]) if key == "12296890" else site
            maps[sid] = dict(case=key, labels=labels, distance=round(meters(compare, other), 2),
                             compare=frame(compare, other, shape_, center, scale, background),
                             detail=frame(site, None, shape_, site, detail, background))
            maps[sid]["branch"] = review[key]["branch"] if key in review else "7027" if key == DISPLACED else ""
            if key in MERGES:
                row = MERGES[key]
                maps[sid]["match"] = {k: row[k] for k in ("denue", "marker", "keep", "street", "house")}
                maps[sid]["match"].update({k: float(audits[key][k]) for k in
                    ("keep_brand_m", "drop_brand_m", "keep_denue_m", "drop_denue_m")})
    expect(len(maps) == len(cases) == 37, "Missing diagrams")
    return dict(credit=CREDIT, source="INEGI · DENUE 05/2026", size=EXTENT, files=files, maps=maps)


def verify(data, fresh):
    expect(data["size"] == list(EXTENT) and data["credit"] == CREDIT and data["source"] == fresh["source"]
           and len(data["files"]) == len(GROUPS), "Atlas metadata")
    expect(data["maps"].keys() == fresh["maps"].keys(), "Atlas keys")
    for sid, item in data["maps"].items():
        expected = fresh["maps"][sid]
        expect(item.get("match") == expected.get("match"), sid+" comparison")
        for key in ("labels", "case", "distance", "branch"):
            expect(item[key] == expected[key], sid)
        for mode in ("compare", "detail"):
            plan = dict(item[mode])
            layers = plan.pop("layers")
            expect(plan == expected[mode], sid+" "+mode)
            expect(layers and set(layers) <= LAYERS and ("street" in layers or "main" in layers), sid+" roads")
            for layer, path in layers.items():
                check_path(layer, path, (704, 464), 6)
            if plan["outline"]:
                check_path("shape", plan["outline"], (704, 464), 6)
            for x, y in [plan["stop"], *plan["old"]]:
                expect(63 <= x <= 289 and 60 <= y <= 165, sid+" pin bounds")
            if mode == "compare":
                px = math.dist(plan["stop"], plan["old"][0])
                expect(abs(px-plan["width"]*item["distance"]/plan["bar"]) < .3, sid+" map scale")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Saved responses to 0.ql through 10.ql")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write and not args.archive:
        parser.error("Supply --archive to rebuild")
    for path, content in requests():
        deliver(path, content, args.write)
    encoded = OUT.read_bytes() if not args.archive else (
        json.dumps(build(args.archive), ensure_ascii=False, separators=(",", ":"))+"\n").encode()
    if not args.write:
        expect(sha256(encoded).hexdigest() == PIN, "Changed Mexico street atlas")
    verify(json.loads(encoded), build())
    deliver(OUT, encoded, args.write)
    print("Mexico · 37 comparison sheets, map scales checked")
