"""Build self-contained itinerary CSVs and Google Earth KMZ maps from verified routes."""
import argparse
import csv
import io
import json
import math
import re
import struct
import unicodedata
import zipfile
import zlib
from html import escape
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
MODES = {"kfc": "肯德基", "mcd": "麦当劳", "both": "肯德基和麦当劳"}
CHAPTER = 500
FIELDS = ("seq brand name address city region country lat lon leg_km total_km "
          "id sources evidence ref flags chapter").split()
RECORD_FIELDS = FIELDS + "precision film_seq supplement_seq control_seq atlas_url visited_on notes".split()
EXTRA_FIELDS = "seq id name city country lat lon source source_id basis url".split()
REVIEW_FIELDS = EXTRA_FIELDS + "precision radius_m review_id note atlas_url".split()
QUESTION_FIELDS = "seq id brand city country lat lon chapter tag history info url".split()
WARNING = "品牌或位置待复核，未判定为已关闭。保留原站序、坐标和里程。"
INDEX_FIELDS = ("chapter start_seq end_seq kfc mcd added buildings country_codes "
                "km total_km first_id last_id atlas_url").split()
ATLAS = "https://boulea7.github.io/one-way-feast/"
PRECISION = {"building": "楼宇参考点，非入口", "block": "街区参考点，非入口", "poi": "餐厅参考点"}
COLUMNS = ("seq", "id", "leg_km", "total_km")
CREDIT = ("© OpenStreetMap contributors · ODbL 1.0 · All The Places · Overture Maps · "
          "Foursquare OS Places · Natural Earth")
LICENSES = (
    "NOTICE.txt",
    "sources/fsq/NOTICE.txt", "sources/fsq/LICENSE-2.0.txt",
    "sources/overture/NOTICE.txt", "sources/overture/Apache-2.0.txt",
    "sources/overture/CC0-1.0.txt", "sources/overture/CDLA-Permissive-2.0.md",
)


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def load_route(folder, mode, stores, edition="routes"):
    remaining = {s["id"]: s for s in stores if mode == "both" or s["brand"] == mode}
    route = []
    for n, leg in enumerate(rows(folder / edition / f"{mode}.csv"), 1):
        if tuple(leg) != COLUMNS or leg["seq"] != str(n) or leg["id"] not in remaining:
            raise ValueError(f"{mode} stop {n}: sequence, brand or ID mismatch")
        stop = remaining.pop(leg["id"]) | leg
        for key, limit in (("lat", 90), ("lon", 180), ("leg_km", math.inf), ("total_km", math.inf)):
            value = stop[key]
            low = 0 if key.endswith("_km") else -limit
            if (not value or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value)
                    or not math.isfinite(float(value)) or not low <= float(value) <= limit):
                raise ValueError(f"{mode} stop {n}: invalid {key}")
        route.append(stop)
    if remaining or not route:
        raise ValueError(f"{mode}: incomplete route")
    return route


def additions(folder):
    for s in rows(folder / "updates/extra.csv"):
        yield dict(s, sources=s["source"], ref=s["source_id"], region="",
                   flags="added|check", evidence="1", note=s["evidence"],
                   precision="block" if s["source"]=="mlit" else "poi", review_id="", radius_m="")


def record_additions(folder):
    reviews = {}
    for r in rows(folder/"records/review.csv"):
        if r["id"] in reviews or r["precision"] not in PRECISION:
            raise ValueError(f"Invalid review for {r['id']}")
        reviews[r["id"]] = r
    shapes = {r["osm"]: r["wkt"] for r in rows(ROOT/"sources/cnroad/geometry.csv")}
    for s in rows(folder/"records/extra.csv"):
        r = reviews.pop(s["id"], None)
        if not r or not s["id"].startswith("add-"):
            raise ValueError(f"Missing or repeated review for {s['id']}")
        kind = r["precision"]
        flags = "added|check" + ("|building" if kind=="building" else "")
        item = dict(s, sources=s["source"], ref=s["source_id"], region="", flags=flags,
                    evidence="1", note=s["evidence"], precision=kind,
                    review_id=r["review_id"], radius_m=r["radius_m"])
        if kind == "building":
            if s["source"]!="osm" or s["source_id"] not in shapes:
                raise ValueError(f"Missing reference polygon for {s['id']}")
            item["outline"] = shapes[s["source_id"]]
        yield item
    if reviews:
        raise ValueError("Review without a matching record")


def questions():
    raw = json.loads((ROOT/"sources/questions/points.json").read_text(encoding="utf-8"))
    by_id = {}
    for q in raw:
        brand = {"k": "kfc", "m": "mcd"}.get(q["id"].partition("-")[0])
        if (not brand or q["id"] in by_id or ("osm" in q and not re.fullmatch("[0-9]+", q["osm"]))
                or not q["url"].startswith("https://")):
            raise ValueError(f"Invalid question for {q['id']}")
        history = f'https://www.openstreetmap.org/node/{q["osm"]}/history' if "osm" in q else ""
        by_id[q["id"]] = dict(q, brand=brand, history=history)
    if sorted(q["brand"] for q in by_id.values()) != ["kfc", "kfc", "kfc", "mcd"]:
        raise ValueError("Expected three disputed KFC records and one McDonald's record")
    return by_id


def safe_text(value):
    # Spreadsheet importers can ignore leading whitespace and invisible characters.
    for ch in unicodedata.normalize("NFKC", value):
        if ch.isspace() or unicodedata.category(ch) in ("Cc", "Cf"):
            continue
        if ch in "=+-@":
            return "'" + value
        break
    return value


def itinerary(route, fields=FIELDS):
    out = io.StringIO(newline="")
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)
    writer.writerow(fields)
    for stop in route:
        writer.writerow(stop[k] if k in ("lat", "lon", "leg_km", "total_km", "seq")
                        else safe_text(stop[k]) for k in fields)
    return out.getvalue().encode("utf-8-sig")


def xyz(p):
    lon, lat = map(math.radians, p)
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def arc(a, b):
    """Interior points of the minor great-circle arc, spacing at most 0.25 degrees."""
    u, v = xyz(a), xyz(b)
    angle = 2 * math.asin(min(1, math.dist(u, v) / 2))
    if math.pi - angle < 1e-9:
        raise ValueError("Antipodal stops have no unique minor arc")
    steps = math.ceil(angle / math.radians(0.25))
    for i in range(1, steps):
        t = angle * i / steps
        x, y, z = (a1 * math.sin(angle - t) + b1 * math.sin(t) for a1, b1 in zip(u, v))
        yield math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y)))


def split_line(points):
    """Keep each LineString within one copy of the world, including seam endpoints."""
    part = [points[0]]
    for a, b in zip(points, points[1:]):
        for q in (*arc(a, b), b):
            p = part[-1]
            if abs(p[0] - q[0]) > 180:
                edge = math.copysign(180, p[0])
                if abs(p[0]) == 180:
                    lat = p[1]
                elif abs(q[0]) == 180:
                    lat = q[1]
                else:
                    # Intersect the chord with y = 0, x < 0 and project to the sphere.
                    x, y, z = xyz(p)
                    X, Y, Z = xyz(q)
                    lat = math.degrees(math.atan2(z * abs(Y) + Z * abs(y),
                                                  -x * abs(Y) - X * abs(y)))
                if p != (edge, lat):
                    part.append((edge, lat))
                if len(part) > 1:
                    yield part
                part = [(-edge, lat)]
            if part[-1] != q:
                part.append(q)
    if len(part) > 1:
        yield part


def path_mark(name, stops):
    pieces = []
    for part in split_line([(float(s["lon"]), float(s["lat"])) for s in stops]):
        coords = " ".join(f"{lon:.7f},{lat:.7f}" for lon, lat in part)
        pieces.append(f"<LineString><tessellate>1</tessellate><coordinates>{coords}</coordinates></LineString>")
    if not pieces:
        return ""
    return (f"<Placemark><name>{name}</name><styleUrl>#route</styleUrl>"
            f"<MultiGeometry>{''.join(pieces)}</MultiGeometry></Placemark>")


def marker_png():
    """White disk with dark border, tinted by KML styles. No network icon requests."""
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload)))

    pixels = bytearray()
    for y in range(32):
        pixels.append(0)
        for x in range(32):
            r = math.hypot(x - 15.5, y - 15.5)
            pixels.extend((255 if r < 12 else 35, round(255 * min(1, max(0, 15.5 - r)))))
    header = struct.pack(">2I5B", 32, 32, 8, 4, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


def styles(references=False):
    yield '<Style id="route"><LineStyle><color>ffffd741</color><width>3</width></LineStyle></Style>'
    if references:
        yield ('<Style id="reference"><LineStyle><color>ffffeb75</color><width>1.5</width></LineStyle>'
               '<PolyStyle><color>48ffeb75</color></PolyStyle></Style>')
    for key, color in (("kfc", "ff4444f7"), ("mcd", "ff00ceff"), ("question", "ff0080ff"), ("start", "ff66df47"), ("end", "fffd66d6")):
        endpoint = key in ("start", "end", "question")
        yield (f'<Style id="{key}"><IconStyle><color>{color}</color><scale>{0.8 if endpoint else 0.45}</scale>'
               '<Icon><href>dot.png</href></Icon><hotSpot x="0.5" y="0.5" xunits="fraction" yunits="fraction"/>'
               f'</IconStyle><LabelStyle><scale>{int(endpoint)}</scale></LabelStyle></Style>')


def marker(s, endpoint=""):
    title = {"start": "起点 ", "end": "终点 ", "": ""}[endpoint] + s["seq"] + " · " + MODES[s["brand"]]
    place = " · ".join(filter(None, (s["country"], s["region"], s["city"], s["address"])))
    text = [s["name"], place, f'{s["lat"]}, {s["lon"]}',
            f'上段 {float(s["leg_km"]):,.3f} km · 累计 {float(s["total_km"]):,.3f} km',
            f'{s["id"]} · {s["sources"]}', s["flags"], s["chapter"]]
    if "atlas_url" in s:
        if s.get("precision"):
            text.append(PRECISION[s["precision"]])
        if s.get("note"):
            text.append(s["note"])
    q = s.get("question")
    if q:
        title = "待复核 · " + escape(q["city"]) + " · " + title
        label = "OSM name:en" if q["history"] else "原始地址"
        text[:0] = [WARNING, label + " · " + q["tag"], q["info"]]
    body = "<br/>".join(escape(line) for line in text if line)
    if "atlas_url" in s:
        body += f'<br/><a href="{escape(s["atlas_url"])}">在线查看本版第 {s["seq"]} 站</a>'
    if q:
        if q["history"]:
            body += f'<br/><a href="{escape(q["history"])}">OSM 节点历史</a>'
        if q["url"] != q["history"]:
            body += f'<br/><a href="{escape(q["url"])}">复核资料</a>'
    style = endpoint or ("question" if q else s["brand"])
    return (f'<Placemark><name>{title}</name><description><![CDATA[{body}]]></description>'
            f'<styleUrl>#{style}</styleUrl>'
            f'<Point><coordinates>{s["lon"]},{s["lat"]}</coordinates></Point></Placemark>')


def footprint(s):
    """Convert a local POLYGON feature to KML, retaining courtyards and ring orientation."""
    shape = re.fullmatch(r"POLYGON\s*\(\s*\((.+)\)\s*\)", s["outline"])
    if not shape:
        raise ValueError(f"Expected a polygon for {s['id']}")
    rings = []
    for i, ring in enumerate(re.split(r"\)\s*,\s*\(", shape[1])):
        points = [tuple(map(float, pair.split())) for pair in ring.split(",")]
        if (len(points) < 4 or points[0] != points[-1]
                or not all(abs(x)<=180 and abs(y)<=90 for x,y in points)):
            raise ValueError(f"Invalid reference ring for {s['id']}")
        area2 = math.fsum(x*Y - y*X for (x,y),(X,Y) in zip(points, points[1:]))
        if not area2:
            raise ValueError(f"Empty reference ring for {s['id']}")
        if (area2 > 0) != (i == 0):
            points.reverse()
        tag = "innerBoundaryIs" if i else "outerBoundaryIs"
        coords = " ".join(f"{x:.7f},{y:.7f}" for x,y in points)
        rings.append(f"<{tag}><LinearRing><coordinates>{coords}</coordinates></LinearRing></{tag}>")
    return (f'<Placemark><name>第 {s["seq"]} 站 · {PRECISION["building"]}</name>'
            f'<description>© OpenStreetMap contributors · ODbL 1.0 · {escape(s["ref"])}</description>'
            f'<styleUrl>#reference</styleUrl><Polygon>{"".join(rings)}</Polygon></Placemark>')


def put(archive, name, data):
    # ZipInfo defaults to a fixed timestamp instead of the build machine's clock.
    method = zipfile.ZIP_STORED if name.endswith(".kmz") else zipfile.ZIP_DEFLATED
    archive.writestr(zipfile.ZipInfo(name), data, compress_type=method)


def kmz(title, features):
    body = "".join(features)
    palette = "".join(styles("<Polygon>" in body))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           f'<name>{title}</name><description>球面示意路线，仅供参考。Modified data · {CREDIT} · '
           'https://www.openstreetmap.org/copyright · https://github.com/Boulea7/one-way-feast · see NOTICE.txt</description>'
           f'{palette}{body}</Document></kml>')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as inner:
        put(inner, "doc.kml", xml)
        put(inner, "dot.png", marker_png())
    return out.getvalue()


def maps(archive, route, title, prefix=""):
    overview = []
    for i in range(0, len(route), CHAPTER):
        chapter = route[i:i + CHAPTER]
        label = f"{i + 1:05d}-{i + len(chapter):05d}"
        # Include the inbound leg at each chapter boundary without repeating the stop.
        line = path_mark(label, route[max(0, i - 1):i + len(chapter)])
        overview.append(line)
        content = [line]
        outlines = [footprint(s) for s in chapter if "outline" in s]
        if outlines:
            content.extend(["<Folder><name>楼宇轮廓 · 非入口</name>", *outlines, "</Folder>"])
        for j in range(0, len(chapter), 100):
            group = chapter[j:j + 100]
            content.append(f'<Folder><name>{group[0]["seq"]}–{group[-1]["seq"]}</name>')
            for stop in group:
                stop["chapter"] = f"chapters/{label}.kmz"
                content.append(marker(stop))
            content.append("</Folder>")
        put(archive, f"{prefix}chapters/{label}.kmz", kmz(f"{title} · {label}", content))
    overview.extend([marker(route[0], "start"), marker(route[-1], "end")])
    disputed = [s for s in route if s.get("question")]
    if disputed:
        overview.extend(["<Folder><name>待复核</name>",
                         *(marker(s) for s in disputed if s is not route[0] and s is not route[-1]),
                         "</Folder>"])
        put(archive, prefix+"questions.csv",
            itinerary((s | s["question"] for s in disputed), QUESTION_FIELDS))
    put(archive, prefix+"overview.kmz", kmz(title, overview))


def atlas(mode, stop=None, edition="record"):
    params = {"edition": edition, "route": mode}
    if stop:
        params.update(view="stop", stop=stop)
    return ATLAS + "?" + urlencode(params)


def annotate(mode, route, extended, record, control, edition):
    """Attach the original and fixed-insertion ranks, even if the free order changes both ends."""
    film = {s["id"]:s["seq"] for s in route}
    plus = {s["id"]:s["seq"] for s in extended}
    free = {s["id"]:s["seq"] for s in control}
    ids = {s["id"] for s in record}
    if not film.keys() <= plus.keys() == free.keys() <= ids or len(ids)!=len(record):
        raise ValueError("Incomplete or repeated reordered stops")
    for s in record:
        key = s["id"]
        if mode!="both" and s["brand"]!=mode:
            raise ValueError(f"Wrong brand for {key}")
        s.update(film_seq=film.get(key,""), supplement_seq=plus.get(key,""),
                 control_seq=free.get(key,""), atlas_url=atlas(mode,key,edition), visited_on="", notes="")
        s.setdefault("precision", "")
        if s["precision"]=="building" and "outline" not in s:
            raise ValueError(f"Missing building outline for {key}")


def chapter_index(record):
    """Include each inbound leg once. Mileage is measured from the preceding last stop."""
    before = 0
    for i in range(0, len(record), CHAPTER):
        stops = record[i:i+CHAPTER]
        first, last = stops[0], stops[-1]
        distance = float(last["total_km"])
        yield dict(chapter=first["chapter"], start_seq=first["seq"], end_seq=last["seq"],
                   kfc=str(sum(s["brand"]=="kfc" for s in stops)),
                   mcd=str(sum(s["brand"]=="mcd" for s in stops)),
                   added=str(sum(not s["film_seq"] for s in stops)),
                   buildings=str(sum(s["precision"]=="building" for s in stops)),
                   country_codes="|".join(dict.fromkeys(s["country"] for s in stops)),
                   km=f"{distance-before:.9f}", total_km=last["total_km"],
                   first_id=first["id"], last_id=last["id"], atlas_url=first["atlas_url"])
        before = distance


def readme(title, route, extended=None, record=None, mode=None, control=None):
    update = ""
    if extended:
        update = f"""
根目录为影片版。supplement/ 放有 2026-12-26 补站版的全程地图、分卷地图及完整行程表。
补站版 {len(extended):,} 站 · {float(extended[-1]['total_km']):,.2f} km。
新增 {len(extended)-len(route)} 站，保留影片版各站的相对顺序。两版站次会不同，请用 id 对照。
补站的 flags 含 added，ref 为位置来源的编号，evidence 记为 1 个采用的坐标。
核查依据另见 supplement/extra.csv。新增坐标含街区或商场内参考点，不一定在店门。
查看补站版时，chapter 路径从 supplement/ 目录算起。补充署名见随附 NOTICE.txt。
"""
    if record:
        def endpoint(s):
            return " · ".join(x for x in (s["country"], s["city"] or s["region"], s["id"]) if x)
        update += f"""
control/ 同点重排 · {len(control):,} 站 · {float(control[-1]['total_km']):,.2f} km。
与补站版点位完全相同，允许重新排序。在线查看 {atlas(mode, edition="control")}

record/ 扩展版（默认） · 在线查看 {atlas(mode)}
扩展版 {len(record):,} 站 · {float(record[-1]['total_km']):,.2f} km · 共 {math.ceil(len(record)/CHAPTER)} 卷。
起点 {endpoint(record[0])}
终点 {endpoint(record[-1])}
保留影片版与补站版的所有编号，较影片版共新增 {len(record)-len(route)} 站。此版允许所有站点重新排序。

record/chapters.csv 每卷一行。km 含从上一卷接入的距离，末列链接打开本卷首站。
record/itinerary.csv 是逐站打卡表。film_seq、supplement_seq、control_seq 分别是影片版、补站版、同点重排站次，留空表示该版未收录。
control/ 也有同格式的逐站表、分卷索引和补站表。atlas_url 联网打开对应版本当前站。visited_on 和 notes 留给你填日期与备注。请另存副本，以便再次核验原表。
record/extra.csv 汇集影片版之后的所有补站。note 给出证据与限制，url 为外部核查链接。
precision 描述新增点位。poi 是餐厅参考点，block 是街区参考点，building 是楼宇参考点，均未核实入口。
本线路有 {sum(s['precision']=='building' for s in record)} 个楼宇参考点。分卷青色半透明轮廓表示选用的建筑范围。
radius_m 是参考点到所选轮廓最远顶点的近似米数，实际门店不一定在该轮廓内。
"""
    if any(s.get("question") for s in route):
        update += f"""
橙点与 flags 中的 question 标记待复核站。{WARNING}
各版 questions.csv 按本版站次列出品牌、原始英文名或地址、复核意见和资料链接。
history 仅用于 OSM 节点历史，地址与坐标冲突的记录请查 url。
总览和分卷都能点开查看。出发前请向品牌方确认门店身份、地址与营业状态。
"""
    default = "默认查看扩展版，请先打开 record/overview.kmz。包内共四版，以下为影片版基准。\n" if record else ""
    return f"""One Way Feast · {title}
{default}{len(route):,} 站 · 单程 {float(route[-1]["total_km"]):,.2f} km · 2026-12-19 数据快照
{update}
解压 ZIP 后，用 Google Earth Pro 打开 overview.kmz 看全程。绿色为起点，紫色为终点。
按 itinerary.csv 的 chapter 列打开对应的 KMZ。每卷最多 {CHAPTER} 站，每百站一个文件夹。
红点为肯德基，黄点为麦当劳。点击查看地址、里程和来源。每卷包含从上卷末站接来的线。
路线、站点和图标随文件提供，可离线读取。影像底图不在包内，可能需要联网。

表格用 UTF-8 BOM、逗号分隔。导入时可将 ref 列设为文本以保留前导零。
seq 站次，brand 品牌，name 名称，address 地址，city 城市，region 州省，country 国家或地区代码。
lat 纬度，lon 经度，leg_km 从上站到本站的公里数，total_km 累计公里数。
id 可查项目 data/lineage.csv.gz，sources 为数据来源，evidence 为合并记录数，ref 为上游参考号。
flags 用 | 分隔。single 单一来源，near 附近有同品牌点，displaced 来源坐标偏差较大，
inferred 推定地区，coast 近岸匹配，check 建议复核，restricted 可能限制进入。

这是一条基于样本的球面示意路线，不保证全球最短或覆盖所有门店。未考虑道路、交通及通行限制。
门店可能遗漏、重复、定位偏差或已关闭。请另行核实营业状态、准入条件和实际交通，勿用作导航。

{CREDIT}
合并数据库采用 ODbL 1.0 · https://opendatacommons.org/licenses/odbl/1-0/
osm · https://www.openstreetmap.org/copyright
atp · https://www.alltheplaces.xyz/ · CC0 1.0
overture · https://docs.overturemaps.org/attribution/ · CDLA Permissive 2.0 / Apache 2.0 / CC0 1.0
fsq · © 2026 Foursquare Labs, Inc. · https://opensource.foursquare.com/places-notice-txt/ · Apache 2.0
地区推定 · https://www.naturalearthdata.com/
本项目筛选、规范化并合并了公开记录，计算站序和里程。再分发请保留随附许可和声明。
数据、代码及逐条来源记录见 https://github.com/Boulea7/one-way-feast
"""


def build(target, mode, route, extended=None, record=None, control=None):
    title = MODES[mode]
    if extended and [s["id"] for s in extended if not s["id"].startswith("add-")] != [s["id"] for s in route]:
        raise ValueError("Supplement changes base stop order")
    if record:
        if not extended or not control:
            raise ValueError("Need supplement and control for the rank comparison")
        annotate(mode, route, extended, control, control, "control")
        annotate(mode, route, extended, record, control, "record")
    disputed = questions()
    for stops in (route, extended, control, record):
        for s in stops or ():
            q = disputed.get(s["id"])
            if q:
                if (s["brand"] != q["brand"] or s["country"] != q["cc"]
                        or (not q["history"] and s["address"] != q["tag"])):
                    raise ValueError(f"Question mismatch for {s['id']}")
                s["question"] = q
                if "question" not in s["flags"].split("|"):
                    s["flags"] = (s["flags"] + "|question").strip("|")
    with zipfile.ZipFile(target, "w") as archive:
        put(archive, "README.txt", readme(title, route, extended, record, mode, control))
        for name in LICENSES:
            put(archive, name, (ROOT / name).read_bytes())
        maps(archive, route, title)
        put(archive, "itinerary.csv", itinerary(route))
        if extended:
            maps(archive, extended, title+" · 补站版", "supplement/")
            put(archive, "supplement/itinerary.csv", itinerary(extended))
            added = (s for s in extended if s["id"].startswith("add-"))
            put(archive, "supplement/extra.csv", itinerary(added, EXTRA_FIELDS))
        for stops, prefix, label in ((control, "control/", "同点重排"), (record, "record/", "扩展版")):
            if stops:
                maps(archive, stops, title+" · "+label, prefix)
                put(archive, prefix+"itinerary.csv", itinerary(stops, RECORD_FIELDS))
                put(archive, prefix+"chapters.csv", itinerary(chapter_index(stops), INDEX_FIELDS))
                added = (s for s in stops if not s["film_seq"])
                put(archive, prefix+"extra.csv", itinerary(added, REVIEW_FIELDS))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder", type=Path, default=ROOT / "data")
    cli.add_argument("--output", type=Path, default=Path.home() / ".cache/one-way-feast/trips")
    cli.add_argument("--legacy", action="store_true", help="Only include film and fixed-insertion editions")
    args = cli.parse_args()
    stores = list(rows(args.folder / "stores.csv"))
    latest = stores + list(additions(args.folder))
    full = latest if args.legacy else latest + list(record_additions(args.folder))
    if len({s["id"] for s in full}) != len(full):
        raise ValueError("Duplicate store ID")
    if not questions().keys() <= {s["id"] for s in stores}:
        raise ValueError("Missing disputed record")
    args.output.mkdir(parents=True, exist_ok=True)
    for mode in MODES:
        path = args.output / f"feast-{mode}.zip"
        route = load_route(args.folder, mode, stores)
        extended = load_route(args.folder, mode, latest, "updates")
        control = None if args.legacy else load_route(args.folder, mode, latest, "records/control")
        record = None if args.legacy else load_route(args.folder, mode, full, "records")
        temp = path.with_suffix(".building.zip")
        build(temp, mode, route, extended, record, control)
        temp.replace(path)
        sizes = " → ".join(f"{len(q):,}" for q in (route, extended, control, record) if q)
        print(mode, sizes, "stops", path.stat().st_size, "bytes", path, flush=True)


if __name__ == "__main__":
    main()
