"""Build both sides of the v1.9.1 tickets from atlas exports and the stop table.

Run from the repository root. See studio/tickets/README.md for dependencies.
"""

import csv
import hashlib
import json
import math
from argparse import ArgumentParser
from pathlib import Path
from urllib.request import urlopen

import geopandas as gpd
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from pypdf import PdfReader
from pyproj import Geod
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont as Face
from reportlab.pdfgen.canvas import Canvas
from shapely.geometry import box

parser = ArgumentParser(description=__doc__)
parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/one-way-feast")
parser.add_argument("--output", type=Path, default=Path(".local/tickets"))
args = parser.parse_args()
tmp = args.output / "tmp" / "pdfs"
tmp.mkdir(parents=True, exist_ok=True)
out = args.output / "output/pdf/one-way-feast-tickets.pdf"
out.parent.mkdir(parents=True, exist_ok=True)


def verified(rel, url, digest):
    file = args.cache / rel
    if not file.is_file():
        with urlopen(url, timeout=90) as response:
            body = response.read()
        if hashlib.sha256(body).hexdigest() != digest:
            raise ValueError(f"Upstream source has changed. Check release for {rel}.")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
    if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected version of {file}")
    return file


noto = verified(
    "book/NotoSansSC.ttf",
    "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf",
    "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
)
coastline = verified(
    "art/globe/ne_10m_land.zip",
    "https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip",
    "e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc",
)

src = Path("data/fieldcheck")
summary = json.loads((src / "summary.json").read_text())
stats = summary["routes"]
assert [stats[key]["stops"] for key in ("both", "mcd", "kfc")] == [67458, 42317, 25141]
separate = stats["mcd"]["distance_km"] + stats["kfc"]["distance_km"]
together = stats["both"]["distance_km"]
saving = separate - together
longest_key = max(stats, key=lambda key: stats[key]["top_legs"][0]["km"])
longest = stats[longest_key]["top_legs"][0]
wfont = Path("web/node_modules")
chars = "".join(
    sorted(set(Path(__file__).read_text() + "".join(chr(i) for i in range(32, 128)) + "āĀʻ©"))
)


def font(name, path, weight=None):
    p = tmp / (
        name
        + hashlib.sha256(chars.encode() + str(weight).encode() + path.read_bytes()).hexdigest()[:10]
        + ".ttf"
    )
    if not p.exists():
        f = TTFont(path)
        f.flavor = None
        opts = subset.Options()
        opts.layout_features = []
        opts.hinting = False
        s = subset.Subsetter(options=opts)
        s.populate(text=chars)
        s.subset(f)
        if weight:
            instantiateVariableFont(f, {"wght": weight}, inplace=True)
            for record in f["name"].names:
                if record.nameID in (2, 4, 6, 17):
                    family = "NotoSansSC" if name.startswith("cn") else "DMSans"
                    subfamily = {
                        450: "Medium",
                        500: "Medium",
                        750: "Bold",
                        850: "ExtraBold",
                        900: "Black",
                    }[weight]
                    alias = family + "-" + subfamily
                    record.string = (subfamily if record.nameID in [2, 17] else alias).encode(
                        record.getEncoding()
                    )
        f.recalcTimestamp = False
        f.save(p)
    pm.registerFont(Face(name, str(p)))


font("cn", noto, 450)
font("cnb", noto, 850)
font("mono", wfont / "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2")
font("bold", wfont / "@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2", 850)
font("tall", wfont / "@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2")
print("fonts ready", flush=True)
# One card per itinerary, centred for short-edge duplex printing.
W, H = landscape(A4)
left = 31.5
gutter = 16
w = (W - 2 * left - 2 * gutter) / 3
h = w * 1.25
top = (H - h) / 2
xpos = [left + k * (w + gutter) for k in range(3)]
keys = ["both", "mcd", "kfc"]
ink = "#101111"
muted = "#535553"
white = "#ffffff"
gold = "#ffbc0d"
red = "#e4002b"
linegrey = "#b5b6b4"
meta = {
    "both": ("两家一起", ink, white, "太平洋", "夏威夷", "塔希提岛", -151, 1, 47),
    "mcd": ("麦当劳", gold, ink, "南大西洋", "巴西", "南非", -10.5, -26, 36),
    "kfc": ("肯德基", red, white, "北太平洋", "夏威夷", "加利福尼亚", -141, 32.5, 37),
}
c = Canvas(str(out), pagesize=(W, H), invariant=1, pageCompression=1, lang="zh-Hans")
c.setTitle("单程食旅 · 三张环球路线票 / One Way Feast")
c.setAuthor("One Way Feast · Boulea7")
c.setSubject("麦当劳与肯德基的三条单程路线。A4 横向，双面短边翻转。")
c.setCreator("One Way Feast · Field Check 1.7.0")


def tx(x, y, s, font="cn", size=10, color=ink, align="left", maxw=None):
    a = pm.stringWidth(s, font, size)
    if maxw and a > maxw:
        size *= maxw / a
        a = maxw
    x = x - ({"left": 0, "right": a, "center": a / 2}[align])
    assert x > 0 and x + a <= W + 0.02, (x, y, s)
    missing = [v for v in s if not pm.getFont(font).face.charToGlyph.get(ord(v))]
    assert not missing, (font, missing, s)
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    c.drawString(x, H - y, s)
    return a


def line(x, y, a, b, col=ink, width=0.5):
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(width)
    c.line(x, H - y, a, H - b)


def rect(x, y, a, b, col):
    c.setFillColor(HexColor(col))
    c.rect(x, H - y - b, a, b, stroke=0, fill=1)


def disk(x, y, r, col):
    c.setFillColor(HexColor(col))
    c.circle(x, H - y, r, stroke=0, fill=1)


def frame(x):
    c.setStrokeColor(HexColor("#a7a7a2"))
    c.setLineWidth(0.32)
    c.rect(x, H - top - h, w, h, stroke=1, fill=0)
    for a, dx in [(x, -1), (x + w, 1)]:
        for b, dy in [(top, -1), (top + h, 1)]:
            line(a, b + dy * 2, a, b + dy * 6, ink, 0.4)
            line(a + dx * 2, b, a + dx * 6, b, ink, 0.4)


def link(x, y, width, height, dest, label):
    from reportlab.pdfbase.pdfdoc import PDFString

    c.linkURL(
        dest, (x, H - y - height, x + width, H - y), relative=0, thickness=0, Contents=PDFString(label)
    )


web = "https://boulea7.github.io/one-way-feast/?edition=fieldcheck"
repo = "https://github.com/Boulea7/one-way-feast/"


def head(front):
    for i, col in enumerate((gold, ink, red)):
        rect(left + 7 * i, 27, 4.5, 13, col)
    tx(left + 26, 38, "单程食旅", "cnb", 12)
    tx(left + 85, 37.6, "ONE WAY FEAST", "bold", 10.3)
    tx(
        W - left,
        37.5,
        "V1.9.1    /    2026.12.31     +     " + ("01   FRONT" if front else "02   REVERSE"),
        "mono",
        9,
        ink,
        "right",
    )
    line(left, 49, W - left, 49, ink, 0.85)
    if front:
        tx(left, 88, "吃遍全球，要走多远？", "cnb", 32)
        tx(left, 112, "从夏威夷出发，每个收录编号只去一次，走到终点就停。", "cn", 10.8, muted)
        saved = tx(W - left, 88, f"{saving:,.0f} km", "bold", 36, ink, "right")
        tx(W - left - saved - 9, 86, "少走", "cnb", 18, ink, "right")
        tx(
            W - left,
            112,
            f"两家一起走约 {together:,.0f} 公里，比分开走短 {saving / separate:.2%}。",
            "cn",
            10.8,
            muted,
            "right",
        )
    else:
        tx(left, 88, "三条路线，最远一段都跨海。", "cnb", 31)
        tx(
            left,
            112,
            "从 A 到 B 是每条路线中相距最远的相邻两站。点地图，在地球上看这一段。",
            "cn",
            10.5,
            muted,
        )
        tx(W - left, 88, f"{longest['km']:,.0f} km", "bold", 36, ink, "right")
        label, _, _, _, origin, destination, *_ = meta[longest_key]
        tx(
            W - left,
            112,
            f"{label}第 {longest['seq'] - 1:,} 站到下一站，从{origin}到{destination}。",
            "cn",
            10.8,
            muted,
            "right",
        )


def footer(front):
    line(left, 510, W - left, 510, ink, 0.85)
    if front:
        tx(left, 532, "沿角标裁切，扫码或点票面打开路线。", "cnb", 11)
        tx(W - left, 532, "A4 横向    /    实际大小    /    双面短边翻转", "cn", 10, ink, "right")
        tx(
            left,
            552,
            "里程按球面短弧估算。门店仍有缺漏，实际营业和交通情况请另行核实。",
            "cn",
            9.2,
            muted,
        )
    else:
        tx(left, 532, "里程按半径 6,371.0088 公里的球面计算。跨海连线只表示地理距离。", "cnb", 10.4)
        tx(W - left, 532, "北方在上    /    墨卡托投影    /    经纬网间隔 10°", "cn", 9.6, ink, "right")
        tx(left, 552, "差距上限只适用于收录的坐标和预设路线，尚未证明全局最短。", "cn", 9.2, muted)
    tx(
        W - left,
        552,
        "© OpenStreetMap contributors  /  ODbL 1.0  /  Natural Earth",
        "mono",
        8,
        muted,
        "right",
    )
    link(W - left - 302, 541, 302, 14, repo + "blob/v1.9.1/NOTICE.txt", "数据与署名")
    link(left, 538, 384, 20, repo + "tree/v1.9.1/data/fieldcheck", "公开数据与里程证明")


head(True)
for key, x in zip(keys, xpos):
    q = stats[key]
    c.drawImage(str(Path("report/cards") / (key + ".png")), x, H - top - h, w, h, mask=None)
    frame(x)
    link(
        x,
        top,
        w,
        h,
        web + ("" if key == "both" else "&route=" + key),
        f"{meta[key][0]} · {q['stops']:,} 站 · {q['distance_km']:,.0f} 公里",
    )
    y = top + h + 31
    tx(x, y, "每天三站", "cn", 10, muted)
    tx(x + w, y, f"约 {q['stops'] / 365.2425 / 3:.1f} 年", "cnb", 13.2, ink, "right")
    line(x + 49, y - 3, x + w - 76, y - 3, linegrey, 0.45)
footer(True)
c.showPage()
print("front ready", flush=True)
R = 6371008.8
g = Geod(a=R, b=R)
targets = {j[k] for b in stats.values() for j in b["top_legs"][:1] for k in ("origin", "destination")}
P = {
    q["id"]: q
    for q in csv.DictReader((src / "stops.csv").open(encoding="utf-8-sig"))
    if q["id"] in targets
}
land = None
mh = 123


def mery(y):
    return math.degrees(math.asinh(math.tan(math.radians(y))))


def inv(y):
    return math.degrees(math.atan(math.sinh(math.radians(y))))


def landmass(centerx, centery, span):
    global land
    if land is None:
        land = gpd.read_file("zip://" + str(coastline)).geometry.explode(index_parts=False)
    rings = []
    for off in [0, -360]:
        west, east = centerx - span * w / mh * 0.52 - off, centerx + span * w / mh * 0.52 - off
        if west > 180:
            continue
        south, north = inv(centery - span * 0.52), inv(centery + span * 0.52)
        clip = box(west, south, east, north)
        roi = land[land.intersects(clip)].intersection(clip)
        for geom in roi.explode(index_parts=False):
            if geom.geom_type != "Polygon" or geom.is_empty or geom.area < 0.002:
                continue
            simp = geom.simplify(0.043, preserve_topology=True)
            rings.append([(x + off, y) for x, y in simp.exterior.coords])
    return rings


def mapbox(key, x, y, origin, dest):
    _, _, _, ocean, _, _, centerx, centery, span = meta[key]
    k = mh / span

    def xy(lon, lat):
        return x + w / 2 + k * (lon - centerx), y + mh / 2 - k * (mery(lat) - centery)

    c.saveState()
    clip = c.beginPath()
    clip.rect(x, H - y - mh, w, mh)
    c.clipPath(clip, stroke=0, fill=0)
    rect(x, y, w, mh, "#151b20")
    for n in range(-220, 61, 10):
        px = xy(n, 0)[0]
        line(px, y, px, y + mh, "#384045", 0.32)
    for n in range(-70, 81, 10):
        py = xy(centerx, n)[1]
        line(x, py, x + w, py, "#384045", 0.32)
    c.setFillColor(HexColor("#59615e"))
    c.setStrokeColor(HexColor("#818884"))
    c.setLineWidth(0.26)
    for ring in landmass(centerx, centery, span):
        poly = c.beginPath()
        for i, pt in enumerate(ring):
            px, py = xy(*pt)
            (poly.moveTo if not i else poly.lineTo)(round(px, 3), round(H - py, 3))
        poly.close()
        c.drawPath(poly, stroke=1, fill=1)
    a, b = [tuple(map(float, (p["lon"], p["lat"]))) for p in (origin, dest)]
    assert abs(g.inv(*a, *b)[2] / 1000 - stats[key]["top_legs"][0]["km"]) < 1e-6
    sk = g.npts(*a, *b, 48)
    seq = [xy(*s) for s in [a, *sk, b]]
    ac = gold if key != "kfc" else "#ff4763"
    track = c.beginPath()
    track.moveTo(seq[0][0], H - seq[0][1])
    for px, py in seq[1:]:
        track.lineTo(px, H - py)
    c.setLineCap(1)
    c.setStrokeColor(HexColor("#101111"))
    c.setLineWidth(3.35)
    c.drawPath(track)
    c.setStrokeColor(HexColor(ac))
    c.setLineWidth(1.4)
    if key == "kfc":
        c.setDash(3.3, 2.3)
    c.drawPath(track)
    c.setDash()
    for z, (px, py) in enumerate([seq[0], seq[-1]]):
        sgn = -1 if z == 0 else 1
        ax = px + sgn * 16
        ay = py - (11 if key == "kfc" and z == 0 else 0)
        line(px, py, ax, ay, white, 0.8)
        if key == "kfc":
            rect(px - 3.4, py - 3.4, 6.8, 6.8, white)
            rect(px - 2.2, py - 2.2, 4.4, 4.4, ac)
        else:
            disk(px, py, 3.5, white)
            disk(px, py, 2.3, ac)
        disk(ax, ay, 6.8, white)
        tx(ax, ay + 2.85, "AB"[z], "bold", 8.6, ink, "center")
    tx(x + 11, y + 15, ocean, "cnb", 8.4, white)
    # Draw a local scale at the latitude of the bar.
    lat = inv(centery - span * (0.5 - 10 / mh))
    width = math.degrees(2 * math.asin(math.sin(1000000 / (2 * R)) / math.cos(math.radians(lat)))) * k
    rect(x + 13 + width, y + mh - 14, 38, 8.4, "#151b20")
    line(x + 11, y + mh - 10, x + 11 + width, y + mh - 10, white, 0.78)
    for xx in (x + 11, x + 11 + width):
        line(xx, y + mh - 10, xx, y + mh - 13, white, 0.78)
    tx(x + 15 + width, y + mh - 8, "1,000 km", "mono", 6.9, white)
    c.restoreState()


head(False)
# Mirror the columns on the reverse. The reader turns the paper at its short edge.
for key, x in zip(keys[::-1], xpos):
    itinerary = stats[key]
    num = keys.index(key) + 1
    bg, col = meta[key][1:3]
    leg = itinerary["top_legs"][0]
    a, b = (P[leg[z]] for z in ("origin", "destination"))
    rect(x, top, w, 39, bg)
    tx(x + 11, top + 25, meta[key][0], "cnb", 13.5, col)
    tx(x + w - 12, top + 24, f"0{num}   /   03", "mono", 9.7, col, "right")
    tx(
        x + 11,
        top + 74,
        f"{leg['km']:,.2f} km",
        "tall" if key == "kfc" else "bold",
        31 if key == "kfc" else 25,
        ink,
    )
    tx(x + w - 12, top + 73, "最长一段", "cnb", 10, ink, "right")
    mapbox(key, x, top + 89, a, b)
    for j, p in enumerate([a, b]):
        y = top + 234 + 31 * j
        disk(x + 17, y - 3.3, 6.8, ink)
        tx(x + 17, y - 0.45, "AB"[j], "bold", 8.5, white, "center")
        name = "Pāhoa" if p["city"] == "Pahoa" else p["city"]
        tx(x + 31, y, name, "bold" if name != "Pāhoa" else "cnb", 12.8, ink, "left", 106)
        tx(
            x + w - 11,
            y,
            meta[key][4 + j] + "  /  第 " + format(leg["seq"] - 1 + j, ",") + " 站",
            "cn",
            8.7,
            muted,
            "right",
            102,
        )
    line(x + 11, top + 281, x + w - 11, top + 281, linegrey, 0.5)
    tx(x + 11, top + h - 10, f"单段中位数 {itinerary['median_km']:.2f} 公里", "cn", 8.25, ink)
    tx(
        x + w - 11,
        top + h - 10,
        f"超过 1,000 公里 {itinerary['over_1000_km']} 段",
        "cn",
        8.25,
        ink,
        "right",
    )
    frame(x)
    link(
        x,
        top,
        w,
        h,
        web + "&route=" + key + "&view=leg",
        f"{a['city']} → {b['city']} · {leg['km']:,.2f} 公里",
    )
    y = top + h + 31
    tx(x, y, "全程最优差距上限", "cn", 10, muted)
    tx(x + w, y, f"{itinerary['gap_ceiling_pct']:.2f}%", "bold", 15, ink, "right")
    line(x + 89, y - 3, x + w - 60, y - 3, linegrey, 0.45)
footer(False)
c.showPage()
c.save()
pdf = PdfReader(out)
assert len(pdf.pages) == 2
for j, page in enumerate(pdf.pages):
    text = page.extract_text()
    assert len(page["/Annots"]) == 5
    assert "单程食旅" in text
    print(j + 1, len(text), [s for s in text.splitlines() if "km" in s][:6])
print(out, out.stat().st_size)
