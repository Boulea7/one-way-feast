"""Build self-contained itinerary CSVs and Google Earth KMZ maps from verified routes."""
import argparse
import csv
import io
import math
import re
import struct
import unicodedata
import zipfile
import zlib
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODES = {"kfc": "肯德基", "mcd": "麦当劳", "both": "肯德基和麦当劳"}
CHAPTER = 500
FIELDS = ("seq brand name address city region country lat lon leg_km total_km "
          "id sources evidence ref flags chapter").split()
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
        if leg["seq"] != str(n) or leg["id"] not in remaining:
            raise ValueError(f"{mode} stop {n}: sequence, brand or ID mismatch")
        stop = remaining.pop(leg["id"]) | leg
        for key, limit in (("lat", 90), ("lon", 180), ("leg_km", math.inf), ("total_km", math.inf)):
            value = stop[key]
            low = 0 if key.endswith("_km") else -limit
            if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value) or not low <= float(value) <= limit:
                raise ValueError(f"{mode} stop {n}: invalid {key}")
        route.append(stop)
    if remaining or not route:
        raise ValueError(f"{mode}: incomplete route")
    return route


def additions(folder):
    for s in rows(folder / "updates/extra.csv"):
        yield dict(s, sources=s["source"], ref=s["source_id"], region="",
                   flags="added|check", evidence="1")


def safe_text(value):
    # Spreadsheet importers can ignore leading whitespace and invisible characters.
    for ch in unicodedata.normalize("NFKC", value):
        if ch.isspace() or unicodedata.category(ch) in ("Cc", "Cf"):
            continue
        if ch in "=+-@":
            return "'" + value
        break
    return value


def itinerary(route):
    out = io.StringIO(newline="")
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)
    writer.writerow(FIELDS)
    for stop in route:
        writer.writerow(stop[k] if k in ("lat", "lon", "leg_km", "total_km", "seq")
                        else safe_text(stop[k]) for k in FIELDS)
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


def styles():
    yield '<Style id="route"><LineStyle><color>ffffd741</color><width>3</width></LineStyle></Style>'
    for key, color in (("kfc", "ff4444f7"), ("mcd", "ff00ceff"), ("start", "ff66df47"), ("end", "fffd66d6")):
        endpoint = key in ("start", "end")
        yield (f'<Style id="{key}"><IconStyle><color>{color}</color><scale>{0.8 if endpoint else 0.45}</scale>'
               '<Icon><href>dot.png</href></Icon><hotSpot x="0.5" y="0.5" xunits="fraction" yunits="fraction"/>'
               f'</IconStyle><LabelStyle><scale>{int(endpoint)}</scale></LabelStyle></Style>')


def marker(s, endpoint=""):
    title = {"start": "起点 ", "end": "终点 ", "": ""}[endpoint] + s["seq"] + " · " + MODES[s["brand"]]
    place = " · ".join(filter(None, (s["country"], s["region"], s["city"], s["address"])))
    text = [s["name"], place, f'{s["lat"]}, {s["lon"]}',
            f'上段 {float(s["leg_km"]):,.3f} km · 累计 {float(s["total_km"]):,.3f} km',
            f'{s["id"]} · {s["sources"]}', s["flags"], s["chapter"]]
    body = "<br/>".join(escape(line) for line in text if line)
    return (f'<Placemark><name>{title}</name><description><![CDATA[{body}]]></description>'
            f'<styleUrl>#{endpoint or s["brand"]}</styleUrl>'
            f'<Point><coordinates>{s["lon"]},{s["lat"]}</coordinates></Point></Placemark>')


def put(archive, name, data):
    # ZipInfo defaults to a fixed timestamp instead of the build machine's clock.
    method = zipfile.ZIP_STORED if name.endswith(".kmz") else zipfile.ZIP_DEFLATED
    archive.writestr(zipfile.ZipInfo(name), data, compress_type=method)


def kmz(title, features):
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           f'<name>{title}</name><description>球面示意路线，仅供参考。Modified data · {CREDIT} · '
           'https://www.openstreetmap.org/copyright · https://github.com/Boulea7/one-way-feast · see NOTICE.txt</description>'
           f'{"".join(styles())}{"".join(features)}</Document></kml>')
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
        for j in range(0, len(chapter), 100):
            group = chapter[j:j + 100]
            content.append(f'<Folder><name>{group[0]["seq"]}–{group[-1]["seq"]}</name>')
            for stop in group:
                stop["chapter"] = f"chapters/{label}.kmz"
                content.append(marker(stop))
            content.append("</Folder>")
        put(archive, f"{prefix}chapters/{label}.kmz", kmz(f"{title} · {label}", content))
    overview.extend([marker(route[0], "start"), marker(route[-1], "end")])
    put(archive, prefix+"overview.kmz", kmz(title, overview))


def readme(title, route, extended=None):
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
    return f"""One Way Feast · {title}
{len(route):,} 站 · 单程 {float(route[-1]["total_km"]):,.2f} km · 2026-12-19 数据快照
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


def build(target, mode, route, extended=None):
    title = MODES[mode]
    with zipfile.ZipFile(target, "w") as archive:
        put(archive, "README.txt", readme(title, route, extended))
        for name in LICENSES:
            put(archive, name, (ROOT / name).read_bytes())
        maps(archive, route, title)
        put(archive, "itinerary.csv", itinerary(route))
        if extended:
            if [r["id"] for r in extended if not r["id"].startswith("add-")] != [r["id"] for r in route]:
                raise ValueError("Supplement changes base stop order")
            maps(archive, extended, title+" · 补站版", "supplement/")
            put(archive, "supplement/itinerary.csv", itinerary(extended))
            table = io.StringIO(newline="")
            fields = "seq id name city country lat lon source source_id basis url".split()
            writer = csv.writer(table, quoting=csv.QUOTE_ALL)
            writer.writerow(fields)
            for s in extended:
                if s["id"].startswith("add-"):
                    writer.writerow(s[k] if k in ("seq","lat","lon") else safe_text(s[k]) for k in fields)
            put(archive, "supplement/extra.csv", table.getvalue().encode("utf-8-sig"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder", type=Path, default=ROOT / "data")
    cli.add_argument("--output", type=Path, default=Path.home() / ".cache/one-way-feast/trips")
    args = cli.parse_args()
    stores = list(rows(args.folder / "stores.csv"))
    latest = stores + list(additions(args.folder))
    if len({s["id"] for s in latest}) != len(latest):
        raise ValueError("Duplicate store ID")
    args.output.mkdir(parents=True, exist_ok=True)
    for mode in MODES:
        path = args.output / f"feast-{mode}.zip"
        route = load_route(args.folder, mode, stores)
        extended = load_route(args.folder, mode, latest, "updates")
        build(path, mode, route, extended)
        print(mode, len(route), "→", len(extended), "stops", path.stat().st_size, "bytes", path)


if __name__ == "__main__":
    main()
