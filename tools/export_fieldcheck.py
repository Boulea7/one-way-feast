"""Export only the fieldcheck edition as three independent, portable itineraries.

Generate with --output DIR or add --check to replay the source join and verify
each archived file without writing. No source queries or route solving.
"""
import argparse
from hashlib import sha256
from html import escape
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.parsers import expat
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import export_trips as trips, fieldcheck
from tools.verify import expect

NAME = "feast-routes.zip"
FIELDS = ("seq id brand name address city region country lat lon leg_km total_km "
          "precision radius_m sources ref flags action revised_seq revised_action "
          "basis url second_url reason review_id review_file chapter atlas_url visited_on notes").split()
WARNING = "球面短弧示意，不能用于导航。Spherical model only. Do not use for navigation."
PROJECT = "https://github.com/Boulea7/one-way-feast"
CREDIT = (f"{WARNING} Modified data · {trips.CREDIT} · https://www.openstreetmap.org/copyright "
          f"· {PROJECT} · see NOTICE.txt")
XML = '<?xml version="1.0" encoding="UTF-8"?>'


def readme(summary):
    lines = ["单程食旅  /  One Way Feast     补漏版  ·  FIELD CHECK", ""]
    for mode, name in trips.MODES.items():
        r = summary["routes"][mode]
        lines.append(f"{mode:<5}  {name}   {r['stops']:,} 站   {r['distance_km']:,.3f} km   "
                     f"比理论最短至多长 {r['gap_ceiling_pct']:.2f}%")
    lines += [
        "", "请将整个 ZIP 解压到新目录，保留各级 dot.png。三条路线分别求解。跨路线请用 id 查找。",
        "1. 用 Google Earth 或 GIS 打开 overview.kml 看全程、起终点。图标随包提供，底图可能需要网络。",
        f"2. 在 itinerary.csv 按 seq 查站，按 chapter 打开每 {trips.CHAPTER} 站一册的 KML。",
        "   分册保留上一站至本册首站的连线，上一站的点只显示在前册。",
        "3. route.gpx 含全部站点和一条示意轨迹。设备点数上限不一，建议先用桌面软件查看。",
        "4. 表格以 UTF-8 编码，id、ref 和 review_id 请按文本导入。公式前缀已用单引号保护。",
        "   leg_km 是上一站至本站的里程，total_km 是累计里程。visited_on 和 notes 留作个人记录。",
        "   sources、ref、flags 为来源、参考号和提示。precision 分为 reference 原参考点、poi 餐厅点、",
        "   building 楼宇和 block 街区。radius_m 为有记录的参考半径，不能据此确定门口或柜台。",
        "   action 是本批处理（carry 沿用、add 新增、move 移位、edit 修订）。revised_seq 和",
        "   revised_action 记录三分钟影片所用复核版中的站次与处理方式。本批新增的旧站次留空。",
        "   extra.csv 和 remove.csv 分别记录本次写入和撤下的记录。move 和 edit 在两表中成对出现。",
        "   omit 仅表示撤下记录。same_as 为保留的同品牌编号。atlas_url、资料链接需联网。",
        "   url、second_url、review_file 同一格内的多条来源用 | 分隔。",
        "   review_file 中的路径以同版 feast-data.zip 解压后的根目录或仓库根目录为准。",
        "", "毛里求斯的 mu-mcd- 前缀是本项目按官网店名生成的索引，不能当作品牌店号。",
        "Goodlands 的 k-5e4b044c7cb19、k-0cf4fc1ec51b5 对应关系未定，两处暂留。",
        "Highlands 附近的 m-4f7fe58172703 未找到相符的麦当劳官网标记，营业状态待查。",
        "https://github.com/Boulea7/one-way-feast/tree/main/sources/field/dec_mu",
        "", "每个入表编号访问一次。同址不同编号可连续出现，零里程不等于实际步行距离。",
        "轨迹按球面短弧加密，在日期变更线附近按 ±180° 经线分段。绘图点不计入站数。",
        "门店清单仍有缺漏和位置误差。未证明全局最优。跨海、跨境连线不代表公路或班次。",
        WARNING, "",
        "Extract everything. In kfc, mcd or both, open overview.kml for the path and endpoints.",
        "Look up the chapter in itinerary.csv for all numbered points and their incoming legs.",
        "route.gpx contains every waypoint and one track split at the antimeridian.",
        "Join by id, not by rank. The routes use a partial public snapshot and free endpoints.",
        "They visit each selected ID once. Real access and global optimality are not guaranteed.",
        "", "summary.json 和 audit.jsonl 为汇总与几何核验结果。bounds.json 为界限摘要。",
        "摘要指纹对应仓库中的原始路线 CSV。复算证书与程序见仓库。SHA256SUMS 可供离线核对。",
        f"{PROJECT}/tree/main/data/fieldcheck", trips.CREDIT,
        "合并数据库按 ODbL 1.0 提供。再分发请保留 NOTICE.txt 及来源许可。", "",
    ]
    return "\n".join(lines).encode()


def label(i, n):
    return f"chapters/{i+1:05d}-{min(n, i+trips.CHAPTER):05d}.kml"


def annotate(mode, route, previous, extra):
    rank = "both_seq" if mode == "both" else "single_seq"
    for i, p in enumerate(route):
        key = p["id"]
        old = previous.get(key, {})
        change = extra.get(key, {})
        p.update(action=change.get("action", "carry"), revised_action=old.get("action", ""),
                 revised_seq=old.get(rank, ""), chapter=label(i-i%trips.CHAPTER, len(route)),
                 reason=change.get("reason", ""), review_id=change.get("review_id", ""),
                 review_file=change.get("review_file", ""), atlas_url=trips.atlas(mode, key, "fieldcheck"),
                 visited_on="", notes="")
        expect((p["action"] == "add") == (not old), f"Unmatched previous ID {key}")


def marker(p, endpoint=""):
    # The shared renderer expects verbatim evidence on changed records only.
    stop = dict(p, action="" if p["action"] == "carry" else p["action"],
                source=p["sources"], source_id=p["ref"])
    if p["precision"] == "reference":
        stop.update(precision="", note="公开资料参考点，实际入口未知")
    links = []
    for key, caption in (("url", "复核资料"), ("second_url", "补充资料")):
        for url in filter(None, stop[key].split("|")):
            links.append(f'<br/><a href="{escape(url)}">{caption}</a>')
        stop[key] = ""
    return trips.marker(stop, endpoint).replace("]]></description>", "".join(links) + "]]></description>")


def kml(title, body):
    return (f'{XML}<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            f'<name>{title}</name><description>{escape(CREDIT)}</description>'
            f'{"".join(trips.styles())}{body}</Document></kml>').encode()


def gpx(title, route):
    # GPX 1.1 distinguishes waypoints from track vertices. Keep co-located
    # restaurants separate even where split_line collapses a zero-length leg.
    out = io.StringIO()
    out.write(f'{XML}<gpx version="1.1" creator="One Way Feast" xmlns="http://www.topografix.com/GPX/1/1">'
              f'<metadata><name>{title}</name><desc>{escape(CREDIT)}</desc></metadata>')
    for p in route:
        lon = "-180" if float(p["lon"]) == 180 else p["lon"]
        out.write(f'<wpt lat="{p["lat"]}" lon="{lon}"><name>{p["seq"]} · {p["id"]}</name>'
                  f'<desc>{escape(p["name"])} · {p["precision"]} · {p["action"]}</desc>'
                  f'<type>{p["brand"]}</type></wpt>')
    out.write(f'<trk><name>{title}</name><desc>{WARNING}</desc>')
    for part in trips.split_line([(float(p["lon"]), float(p["lat"])) for p in route]):
        out.write("<trkseg>")
        for lon, lat in part:
            # GPX excludes +180; round its positive seam endpoint inwards.
            out.write(f'<trkpt lat="{lat:.9f}" lon="{min(lon, 179.999999999):.9f}"/>')
        out.write("</trkseg>")
    out.write("</trk></gpx>")
    return out.getvalue().encode()


def maps(mode, route):
    title = "单程食旅 · 补漏版 · " + trips.MODES[mode]
    dot = trips.marker_png()
    yield "dot.png", dot
    yield "chapters/dot.png", dot
    overview = []
    for i in range(0, len(route), trips.CHAPTER):
        batch = route[i:i+trips.CHAPTER]
        name = f'{batch[0]["seq"]}–{batch[-1]["seq"]}'
        path = trips.path_mark(name, route[max(0, i-1):i+len(batch)])
        overview.append(path)
        yield batch[0]["chapter"], kml(f"{title} · {name}", path + "".join(map(marker, batch)))
    overview.extend([marker(route[0], "start"), marker(route[-1], "end")])
    yield "overview.kml", kml(title, "".join(overview))
    yield "route.gpx", gpx(title, route)


def files(folder, previous):
    summary = fieldcheck.build(folder, previous=previous)
    yield "README.txt", readme(summary)
    for name in trips.LICENSES:
        yield name, (ROOT / name).read_bytes()
    for name in ("summary.json", "bounds.json", "audit.jsonl"):
        yield name, (folder / name).read_bytes()
    extra = {p["id"]: p for p in fieldcheck.read(folder / "extra.csv", fieldcheck.EXTRA)}
    yield "extra.csv", trips.itinerary(extra.values(), fieldcheck.EXTRA)
    yield "remove.csv", trips.itinerary(fieldcheck.read(folder / "remove.csv", fieldcheck.REMOVE),
                                        fieldcheck.REMOVE)
    old = {p["id"]: {k: p[k] for k in ("action", "single_seq", "both_seq")}
           for p in fieldcheck.read(previous / "stops.csv", fieldcheck.COLUMNS)}
    for mode in trips.MODES:
        stops = fieldcheck.read(folder / "stops.csv", fieldcheck.COLUMNS)
        route = trips.load_route(folder.parent, mode, stops, folder.name)
        annotate(mode, route, old, extra)
        yield f"{mode}/itinerary.csv", trips.itinerary(route, FIELDS)
        for name, data in maps(mode, route):
            yield f"{mode}/{name}", data
        del route


def package(archive, folder, previous, check):
    sums = {}
    for name, data in files(folder, previous):
        expect(name not in sums, f"Duplicate member {name}")
        if name.endswith((".kml", ".gpx")):
            expat.ParserCreate().Parse(data, True)
        if check:
            expect(archive.read(name) == data, f"Stale member {name}")
        else:
            trips.put(archive, name, data)
        sums[name] = sha256(data).hexdigest()
    hashes = "".join(f"{sums[n]}  {n}\n" for n in sorted(sums)).encode()
    if check:
        expect(sorted(archive.namelist()) == sorted([*sums, "SHA256SUMS"]), "Unexpected archive members")
        expect(archive.read("SHA256SUMS") == hashes, "Stale SHA256SUMS")
    else:
        trips.put(archive, "SHA256SUMS", hashes)


def build(output, folder=fieldcheck.DEST, previous=fieldcheck.REV, check=False):
    target = output / NAME
    if check:
        with ZipFile(target) as archive:
            package(archive, folder, previous, True)
    else:
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output) as tmp:
            staged = Path(tmp) / NAME
            with ZipFile(staged, "w") as archive:
                package(archive, folder, previous, False)
            with ZipFile(staged) as archive:
                expect(archive.testzip() is None, "Corrupt ZIP")
            staged.replace(target)
    return target


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder", type=Path, default=fieldcheck.DEST)
    cli.add_argument("--previous", type=Path, default=fieldcheck.REV)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = build(args.output, args.folder.resolve(), args.previous, args.check)
    print(result, f"{result.stat().st_size:,} bytes")
