"""Build self-contained itinerary CSVs and Google Earth KMZ maps from verified routes."""
import argparse
import csv
from decimal import Decimal, ROUND_CEILING
import hashlib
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
from typing import NamedTuple
from urllib.parse import urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MODES = {"kfc": "肯德基", "mcd": "麦当劳", "both": "肯德基和麦当劳"}
CHAPTER = 500
FIELDS = ("seq brand name address city region country lat lon leg_km total_km "
          "id sources evidence ref flags chapter").split()
RECORD_FIELDS = FIELDS + "precision film_seq supplement_seq control_seq atlas_url visited_on notes".split()
EXTRA_FIELDS = "seq id name city country lat lon source source_id basis url".split()
REVIEW_FIELDS = EXTRA_FIELDS + "precision radius_m review_id note atlas_url".split()
REVISED_FIELDS = RECORD_FIELDS + ["record_seq", "action"]
REVISED_EXTRA = REVIEW_FIELDS + "brand action reason second_url record_seq review_file address flags".split()
REMOVED_FIELDS = ("record_seq id brand name country city address lat lon sources ref "
                  "action revised_seq same_as reason url second_url review_file atlas_url").split()
CHANGE_FIELDS = ("id brand lat lon country city address name source source_id url "
                 "precision reason basis action flags").split()
ACTIONS = {"add": "新增", "move": "移位", "edit": "修订"}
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


def change_rows(path, fields):
    if not path.exists():
        return
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames or []
        if len(set(columns)) != len(columns) or not set(fields) <= set(columns):
            raise ValueError(f"Missing or duplicate headers in {path}")
        for row in reader:
            if None in row or None in row.values() or not re.fullmatch(r"[A-Za-z0-9_.-]+", row["id"]):
                raise ValueError(f"Invalid change in {path} at {reader.line_num}")
            for k in ("url", "second_url"):
                link = row.get(k)
                if not link:
                    continue
                url = urlsplit(link)
                if url.scheme != "https" or not url.hostname or url.username or any(c.isspace() for c in link):
                    raise ValueError(f"Invalid reference URL for {row['id']}")
            yield row


def revised_outlines(changes):
    """Use only the survey's own OSM areas. Address and node references remain points."""
    batches = {}
    for s in changes:
        if (s["source"] == "osm" and s["precision"] in ("building", "block")
                and not s["source_id"].startswith("node/")):
            batches.setdefault(s["review_file"], []).append(s)
    if not batches:
        return
    from shapely import Point, Polygon, from_wkt

    columns = {
        "sources/cnroad/review.csv": "osm", "sources/cnmalls/review.csv": "osm",
        "sources/field/cnextra/review.csv": "osm", "sources/field/cnrail/add.csv": "osm",
        **{f"sources/field/{name}/review.csv": "source_id"
           for name in ("harbour", "pkextra", "highway", "eurasia", "trfood")},
    }
    for survey, batch in batches.items():
        if survey == "sources/field/westafrica/review.csv":
            data = json.loads((ROOT/"sources/field/westafrica/osm.json").read_bytes())
            shapes = {k: Polygon(r["xy"]) for k, r in data.items()
                      if len(r["xy"]) >= 4 and r["xy"][0] == r["xy"][-1]}
        else:
            # Older change sheets without review_file referenced these three tables.
            tables = [survey] if survey else ["sources/cnroad/review.csv", "sources/cnmalls/review.csv",
                                              "sources/field/harbour/review.csv"]
            shapes = {}
            for table in tables:
                if table not in columns:
                    raise ValueError(f"Unknown polygon survey {table}")
                path = (ROOT/table).with_name("geometry.csv")
                if survey or path.exists():
                    shapes.update({r[columns[table]]: from_wkt(r["wkt"]) for r in rows(path)})
        sections = {}
        if survey == "sources/field/highway/review.csv":
            # The two licences at Puli cover opposite sides of one shared building.
            sections = {r["site_id"]: r["building_id"] for r in rows(ROOT/survey) if r["licence"]}
        for s in batch:
            key = s["source_id"]
            if key not in shapes or (key in sections and sections[key] not in shapes):
                raise ValueError(f"Missing reference polygon for {s['id']}")
            shape = shapes[key]
            if key in sections:
                shape = shape.intersection(shapes[sections[key]])
            point = Point(float(s["lon"]), float(s["lat"]))
            if shape.geom_type != "Polygon" or not shape.is_valid or not shape.contains(point):
                raise ValueError(f"Invalid reference polygon for {s['id']}")
            center = shape.centroid
            if survey == "sources/field/eurasia/review.csv" and not shape.contains(center):
                center = shape.representative_point()
            if point.distance(center) >= 8e-8:
                raise ValueError(f"Wrong polygon reference point for {s['id']}")
            s["outline"] = shape.wkt


def revised_stores(folder, stores):
    """Apply removals before upserts. Return the active set and the old rows separately."""
    current, removed = stores.copy(), {}
    disputed = questions()
    for r in change_rows(folder/"remove.csv", ["id"]):
        key = r["id"]
        old = current.pop(key, None)
        if old is None:
            raise ValueError(f"Repeated or unknown removal {key}")
        q = disputed.get(key, {})
        link = r.get("url") or q.get("url", "")
        history = q.get("history", "")
        removed[key] = dict(old, reason=r.get("reason") or q.get("info", ""), action=r.get("action", ""),
                            review_file=r.get("review_file") or ("sources/questions/points.json" if q else ""),
                            same_as=r.get("same_as", ""), url=link,
                            second_url=r.get("second_url") or (history if history != link else ""))
    changes = []
    for r in change_rows(folder/"extra.csv", CHANGE_FIELDS):
        key = r["id"]
        old = removed.get(key)
        if (key in current or r["brand"] not in ("mcd", "kfc") or r["precision"] not in PRECISION
                or r["action"] not in ACTIONS or (r["action"] == "add") != (old is None)
                or old and old["brand"] != r["brand"]
                or not all(r[k].strip() for k in ("source", "source_id", "url", "reason", "basis"))):
            raise ValueError(f"Invalid or repeated revision for {key}")
        radius = r.get("radius_m")
        if radius and (not math.isfinite(float(radius)) or float(radius) <= 0):
            raise ValueError(f"Invalid radius_m for {key}")
        if old:
            moved = any(float(old[k]) != float(r[k]) for k in ("lat", "lon"))
            if moved != (r["action"] == "move"):
                raise ValueError(f"Correction action disagrees with coordinates for {key}")
        item = dict({k: r[k] for k in CHANGE_FIELDS}, sources=r["source"], ref=r["source_id"],
                    region=r.get("region", ""), review_file=r.get("review_file", ""),
                    evidence="1", note=r.get("note", ""), second_url=r.get("second_url", ""),
                    review_id=r.get("review_id", ""), radius_m=r.get("radius_m", ""))
        changes.append(item)
        current[key] = item
    if not removed and len(current) == len(stores):
        raise ValueError(f"No changes in {folder}")
    for key, old in removed.items():
        after = current.get(key)
        action = after["action"] if after else "omit"
        if old["action"] and old["action"] != action:
            raise ValueError(f"Unpaired correction for {key}")
        old["action"] = action
        peer = old["same_as"]
        if peer and (peer == key or peer not in current or old["brand"] != current[peer]["brand"]):
            raise ValueError(f"Invalid same_as for {key}")
    revised_outlines(changes)
    return current, removed


def revised_bounds(folder, mode, route):
    """Check that the supplied certificate summary belongs to this route file."""
    b = json.loads((folder/"bounds.json").read_bytes())[mode]
    digest = hashlib.sha256((folder/f"{mode}.csv").read_bytes()).hexdigest()
    low, high = Decimal(b["lower_km"]), Decimal(b["route_ceiling_km"])
    if (b["n"] != len(route) or digest != b["route_sha256"]
            or not 0 < low <= high or abs(high - Decimal(route[-1]["total_km"])) > Decimal("0.00001")
            or (100*(high-low)/low).quantize(Decimal(".01"), rounding=ROUND_CEILING)
            != Decimal(b["gap_ceiling_pct"])):
        raise ValueError(f"Incorrect bounds for {mode}")
    return b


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
    if s.get("action"):
        label = ACTIONS[s["action"]]
        title = f"{label} · {title}"
        text.extend([f'{label} · {s["reason"]}', s["basis"], f'{s["source"]} · {s["source_id"]}',
                     s["review_file"]])
        if s["review_id"]:
            text.append(f'复核编号 · {s["review_id"]}')
        if s["radius_m"]:
            text.append(f'轮廓最远顶点约 {s["radius_m"]} 米')
    q = s.get("question")
    if q:
        title = "待复核 · " + escape(q["city"]) + " · " + title
        label = "OSM name:en" if q["history"] else "原始地址"
        text[:0] = [WARNING, label + " · " + q["tag"], q["info"]]
    body = "<br/>".join(escape(line) for line in text if line)
    if "atlas_url" in s:
        body += f'<br/><a href="{escape(s["atlas_url"])}">在线查看本版第 {s["seq"]} 站</a>'
    if s.get("action"):
        for k, caption in (("url", "复核资料"), ("second_url", "补充资料")):
            if s[k]:
                body += f'<br/><a href="{escape(s[k])}">{caption}</a>'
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
    return (f'<Placemark><name>第 {s["seq"]} 站 · {PRECISION[s["precision"]]}</name>'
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
            kind = "楼宇与街区轮廓" if prefix == "revised/" else "楼宇轮廓"
            content.extend([f"<Folder><name>{kind} · 非入口</name>", *outlines, "</Folder>"])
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
    changes = [s for s in route[1:-1] if s.get("action")]
    if changes:
        overview.extend(["<Folder><name>本次复核变动</name>", *(marker(s) for s in changes), "</Folder>"])
    put(archive, prefix+"overview.kmz", kmz(title, overview))


def atlas(mode, stop=None, edition="record"):
    params = {"edition": edition, "route": mode}
    if stop:
        params.update(view="stop", stop=stop)
    return ATLAS + "?" + urlencode(params)


def annotate(mode, route, extended, record, control, edition, previous=None):
    """Attach the original and fixed-insertion ranks, even if the free order changes both ends."""
    film = {s["id"]:s["seq"] for s in route}
    plus = {s["id"]:s["seq"] for s in extended}
    free = {s["id"]:s["seq"] for s in control}
    ids = {s["id"] for s in record}
    prior = {s["id"]:s["seq"] for s in previous} if previous is not None else None
    retained = prior.keys() if prior is not None else ids
    if not film.keys() <= plus.keys() == free.keys() <= retained or len(ids)!=len(record):
        raise ValueError("Incomplete or repeated reordered stops")
    for s in record:
        key = s["id"]
        if mode!="both" and s["brand"]!=mode:
            raise ValueError(f"Wrong brand for {key}")
        s.update(film_seq=film.get(key,""), supplement_seq=plus.get(key,""),
                 control_seq=free.get(key,""), atlas_url=atlas(mode,key,edition), visited_on="", notes="")
        if prior is not None:
            s.update(record_seq=prior.get(key, ""), action=s.get("action", ""))
            if not s["film_seq"]:
                s.setdefault("second_url", "")
                s.setdefault("reason", "")
                s.setdefault("review_file", "")
        s.setdefault("precision", "")
        if s["precision"]=="building" and "outline" not in s and not s.get("action"):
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


class Revision(NamedTuple):
    route: list
    removed: list
    bounds: dict


def load_revised(folder, mode, stores, removed, record):
    active = load_route(folder, mode, stores.values(), ".")
    old = []
    for s in record:
        key = s["id"]
        if key in removed:
            old.append(dict(removed[key], record_seq=s["seq"], atlas_url=atlas(mode, key)))
    return Revision(active, old, revised_bounds(folder, mode, active))


def readme(title, route, extended=None, record=None, mode=None, control=None, revised=None):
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

record/ 扩展版{"" if revised else "（默认）"} · 在线查看 {atlas(mode)}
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
{"含待复核站的版本中，" if revised else "各版 "}questions.csv 按本版站次列出品牌、原始英文名或地址、复核意见和资料链接。
history 仅用于 OSM 节点历史，地址与坐标冲突的记录请查 url。
总览和分卷都能点开查看。出发前请向品牌方确认门店身份、地址与营业状态。
"""
    default = "默认查看扩展版，请先打开 record/overview.kmz。包内共四版，以下为影片版基准。\n" if record else ""
    if revised:
        active, removed, bounds = revised
        default = "默认查看复核版，请先打开 revised/overview.kmz。包内共五版，以下为影片版基准。\n"
        update += f"""
revised/ 复核版（默认） · 在线查看 {atlas(mode, edition="revised")}
复核版 {len(active):,} 站 · {float(active[-1]['total_km']):,.2f} km · 共 {math.ceil(len(active)/CHAPTER)} 卷。
起点 {endpoint(active[0])}
终点 {endpoint(active[-1])}
相对扩展版，撤下 {sum(s['action']=='omit' for s in removed)} 站，新增 {sum(s['action']=='add' for s in active)} 站，
同编号移位 {sum(s['action']=='move' for s in active)} 站，修订 {sum(s['action']=='edit' for s in active)} 站。全程重新排序。
revised/itinerary.csv 的 record_seq 为扩展版站次，空白表示该版未收录。action 仅记录本次变动。
add 为新增，move 为移位，edit 为修订。总览标出变动站。分卷和逐站表使用本版站次。
revised/extra.csv 收录仍保留的历次补站与本次变动站。reason 为复核理由，basis 和链接可供核查。
revised/remove.csv 按扩展版站次列出撤下或替换的旧坐标。omit 表示撤下，未判定为已关闭。
same_as 为对应保留编号，revised_seq 为同编号替换后的站次。此表 atlas_url 指向扩展版旧站。
两张变动表中的 review_file 为仓库内复核资料路径。
revised/chapters.csv 的 added 统计本卷中影片版未收录的站数。
buildings 统计楼宇参考点，含仅有门牌坐标的站。分卷只绘制有面数据的轮廓，街区范围另标为街区参考点。
复核版共 {sum(s['precision']=='building' for s in active)} 个楼宇参考点，其中 {sum(s['precision']=='building' and 'outline' in s for s in active)} 个有楼宇轮廓。
revised/bounds.json 给出本版球面模型下的最短距离下界 {bounds['lower_km']} km，
以及本路线相对最短距离的差距上限 {bounds['gap_ceiling_pct']}%。界限仅适用于本版点集。
"""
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
影片版的 id 可查项目 data/lineage.csv.gz，sources 为数据来源，evidence 为合并记录数，ref 为上游参考号。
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


def write_revised(archive, mode, revised):
    active, removed, bounds = revised
    maps(archive, active, MODES[mode]+" · 复核版", "revised/")
    put(archive, "revised/itinerary.csv", itinerary(active, REVISED_FIELDS))
    put(archive, "revised/chapters.csv", itinerary(chapter_index(active), INDEX_FIELDS))
    added = (s for s in active if s["action"] or not s["film_seq"])
    put(archive, "revised/extra.csv", itinerary(added, REVISED_EXTRA))
    ranks = {s["id"]:s["seq"] for s in active if s["action"]}
    old = (dict(s, revised_seq=ranks.get(s["id"], "")) for s in removed)
    put(archive, "revised/remove.csv", itinerary(old, REMOVED_FIELDS))
    put(archive, "revised/bounds.json", json.dumps({mode: bounds}, indent=2)+"\n")


def build(target, mode, route, extended=None, record=None, control=None, revised=None):
    title = MODES[mode]
    if extended and [s["id"] for s in extended if not s["id"].startswith("add-")] != [s["id"] for s in route]:
        raise ValueError("Supplement changes base stop order")
    if record:
        if not extended or not control:
            raise ValueError("Need supplement and control for the rank comparison")
        annotate(mode, route, extended, control, control, "control")
        annotate(mode, route, extended, record, control, "record")
    if revised:
        if not record:
            raise ValueError("Need record edition for the revised rank comparison")
        annotate(mode, route, extended, revised.route, control, "revised", record)
    disputed = questions()
    for stops in (route, extended, control, record, revised.route if revised else None):
        for s in stops or ():
            q = disputed.get(s["id"])
            if q and not s.get("action"):
                if (s["brand"] != q["brand"] or s["country"] != q["cc"]
                        or (not q["history"] and s["address"] != q["tag"])):
                    raise ValueError(f"Question mismatch for {s['id']}")
                s["question"] = q
                if "question" not in s["flags"].split("|"):
                    s["flags"] = (s["flags"] + "|question").strip("|")
    with zipfile.ZipFile(target, "w") as archive:
        put(archive, "README.txt", readme(title, route, extended, record, mode, control, revised))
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
        if revised:
            write_revised(archive, mode, revised)


def trip_args(description):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("--folder", type=Path, default=ROOT / "data")
    cli.add_argument("--output", type=Path, default=Path.home() / ".cache/one-way-feast/trips")
    version = cli.add_mutually_exclusive_group()
    version.add_argument("--legacy", action="store_true", help="Only film and fixed-insertion editions")
    version.add_argument("--revised", nargs="?", type=Path, const=True, metavar="DIR",
                         help="Include the revised edition, default DIR is <folder>/revised")
    args = cli.parse_args()
    if args.revised is True:
        args.revised = args.folder/"revised"
    return args


def main():
    args = trip_args(__doc__)
    stores = list(rows(args.folder / "stores.csv"))
    latest = stores + list(additions(args.folder))
    full = latest if args.legacy else latest + list(record_additions(args.folder))
    if len({s["id"] for s in full}) != len(full):
        raise ValueError("Duplicate store ID")
    if not questions().keys() <= {s["id"] for s in stores}:
        raise ValueError("Missing disputed record")
    if args.revised:
        current, removed = revised_stores(args.revised, {s["id"]:s for s in full})
    args.output.mkdir(parents=True, exist_ok=True)
    for mode in MODES:
        path = args.output / f"feast-{mode}.zip"
        route = load_route(args.folder, mode, stores)
        extended = load_route(args.folder, mode, latest, "updates")
        control = None if args.legacy else load_route(args.folder, mode, latest, "records/control")
        record = None if args.legacy else load_route(args.folder, mode, full, "records")
        revised = load_revised(args.revised, mode, current, removed, record) if args.revised else None
        temp = path.with_suffix(".building.zip")
        build(temp, mode, route, extended, record, control, revised)
        temp.replace(path)
        sizes = " → ".join(f"{len(q):,}" for q in (route, extended, control, record) if q)
        if revised:
            sizes += f" → {len(revised.route):,}"
        print(mode, sizes, "stops", path.stat().st_size, "bytes", path, flush=True)
        del route, extended, control, record, revised


if __name__ == "__main__":
    main()
