"""Build the landscape One Way Feast atlas from the final artwork and frozen public tables."""

import hashlib
import json
import math
import urllib.request
from argparse import ArgumentParser
from pathlib import Path

import qrcode
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as Face
from reportlab.pdfgen.canvas import Canvas

cli = ArgumentParser(description=__doc__)
root = Path(__file__).resolve().parents[2]
deliverables = root / ".local/deliverables"
cli.add_argument("--art", type=Path, required=True)
cli.add_argument("--poster", type=Path, default=deliverables / "one-way-feast-poster-4k.png")
cli.add_argument("--work", type=Path, default=root / ".local/book")
cli.add_argument("--output", type=Path, default=deliverables / "one-way-feast-atlas.pdf")
args = cli.parse_args()
art, tmp = args.art, args.work
tmp.mkdir(parents=True, exist_ok=True)
args.output.parent.mkdir(exist_ok=True, parents=True)
data = json.loads((root / "data/summary.json").read_text(encoding="utf-8"))
routes = data["routes"]
brands = ["kfc", "mcd", "both"]
names = ["只吃肯德基", "只吃麦当劳", "两家一起吃"]
numbers = [
    (routes[b]["stops"], round(routes[b]["distance_km"]), routes[b]["gap_ceiling_pct"]) for b in brands
]
if data["snapshot"] != "2026-12-19" or numbers != [
    (24126, 486205, 1.28),
    (41717, 547114, 1.72),
    (65843, 665807, 1.73),
]:
    raise ValueError("Review text, data, time stamps, plates and illustrations against the new edition.")
site = "https://boulea7.github.io/one-way-feast/"
repo = "https://github.com/Boulea7/one-way-feast"
report = repo + "/blob/main/report/"
notice = repo + "/blob/main/NOTICE.txt"
osm = "https://www.openstreetmap.org/copyright"
rel = repo + "/releases/latest/download/"
W, H = 1200, 675
paper = "#FCF6E8"
ink = "#123639"
faint = "#446669"
brick = "#AE3B29"
brass = "#945511"
forest = "#16685E"
white = "#FFF9ED"
navy = "#061321"
muted = "#BCD1DA"
gold = "#FFD08A"
coral = "#FF9074"
source = Path(__file__).read_text(encoding="utf-8")
glyphs = "".join(sorted(set(source + "0123456789 $,./%()+-")))
hashes = {
    "NotoSerifSC": "050080d9255a86808f2945bffac582b31ef32bc36411ce29563b4961670c66f9",
    "NotoSansSC": "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
}
space_hash = "0640890476fc1198ab4de571fb658de443c4d85b66466ec09534a8737ab1ce9d"


def register(alias, name, weight):
    if name in hashes:
        path = tmp / (name + ".ttf")
        if not path.exists():
            url = (
                f"https://raw.githubusercontent.com/google/fonts/main/ofl/{name.lower()}/{name}%5Bwght%5D.ttf"
            )
            with urllib.request.urlopen(url, timeout=90) as response:
                content = response.read()
            if hashlib.sha256(content).hexdigest() != hashes[name]:
                raise ValueError(f"Unexpected release of {name}. Check the font revision before rebuilding.")
            path.write_bytes(content)
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError("Obtain matching font release, or review the upstream font revision.")
    else:
        path = (
            root
            / "web/node_modules/@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2"
        )
        if hashlib.sha256(path.read_bytes()).hexdigest() != space_hash:
            raise ValueError("Use the version of Space Grotesk in web/package-lock.json.")
    key = hashlib.sha256((glyphs + str(weight)).encode() + path.read_bytes()).hexdigest()[:12]
    dst = tmp / (name + key + ".ttf")
    if not dst.exists():
        font = TTFont(path)
        font.flavor = None
        opts = subset.Options()
        opts.layout_features = []
        opts.hinting = False
        sub = subset.Subsetter(options=opts)
        sub.populate(text=glyphs)
        sub.subset(font)
        instantiateVariableFont(font, {"wght": weight}, inplace=True, updateFontNames=name in hashes)
        if name == "SpaceGrotesk":
            # The Latin webfont lacks the STAT entry for the intermediate 600 instance.
            for record in font["name"].names:
                if record.nameID in (2, 4, 6, 17):
                    record.string = {
                        2: "SemiBold",
                        4: "Space Grotesk SemiBold",
                        6: "SpaceGrotesk-SemiBold",
                        17: "SemiBold",
                    }[record.nameID].encode(record.getEncoding())
        font.recalcTimestamp = False
        font.save(dst)
    pdfmetrics.registerFont(Face(alias, str(dst)))


register("Headline", "NotoSerifSC", 800)
register("Text", "NotoSansSC", 400)
register("Bold", "NotoSansSC", 700)
register("Num", "SpaceGrotesk", 600)
c = Canvas(
    str(args.output),
    pagesize=(900, 506.25),
    pageCompression=1,
    invariant=1,
    initialFontName="Text",
    lang="zh-CN",
)
c.setTitle("单程食旅 · 吃遍全球，要走多远？")
c.setCreator("One Way Feast · Atlas Studio")
c.setAuthor("One Way Feast · Boulea7")
c.setDateFormatter(lambda *date: "D:20261219000000Z")
c.setSubject("三条球面路线与全球餐厅数据核查  |  2026.12")


def rect(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def circle(x, y, r, col):
    c.setFillColor(HexColor(col))
    c.circle(x, H - y, r, fill=1, stroke=0)


def line(x, y, X, Y, col, width=1):
    c.setLineWidth(width)
    c.setStrokeColor(HexColor(col))
    c.line(x, H - y, X, H - Y)


def draw(s, x, y, z=18, col=None, f="Text", align="l", limit=None):
    s = str(s)
    face = pdfmetrics.getFont(f)
    for ch in s:
        if ord(ch) not in face.face.charToGlyph:
            raise ValueError((f, ch, s))
    w = c.stringWidth(s, f, z)
    if limit and w > limit + 0.2:
        raise ValueError((page, round(w), limit, s))
    if align == "r":
        x -= w
    if align == "c":
        x -= w / 2
    assert x >= -1 and x + w < W + 1, (s, x, w)
    c.setFont(f, z)
    c.setFillColor(HexColor(col or fg))
    c.drawString(x, H - y, s)
    return w


def para(lines, x, y, size=18, step=30, col=None, limit=420, font="Text"):
    for i, t in enumerate(lines):
        draw(t, x, y + i * step, size, col, font, limit=limit)


def link(dest, x, y, w, h):
    box = tuple(0.75 * k for k in (x, H - y - h, x + w, H - y))
    if type(dest) == int:
        c.linkAbsolute("", f"p{dest}", Rect=box, thickness=0)
    else:
        c.linkURL(dest, box, thickness=0)


def action(s, dest, x, y, col=None, z=15):
    col = col or accent
    w = draw(s, x, y, z, col, "Bold")
    tx = x + w + 13
    line(tx, y - 1, tx + 10, y - 11, col, 1.7)
    line(tx + 1, y - 11, tx + 10, y - 11, col, 1.7)
    line(tx + 10, y - 11, tx + 10, y - 2, col, 1.7)
    link(dest, x - 5, y - z - 5, w + 34, z + 16)


def qr(url, x, y, w):
    qr = qrcode.QRCode(border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    bits = qr.get_matrix()
    pix = w / len(bits)
    rect(x, y, w, w, white)
    for j, row in enumerate(bits):
        for i, val in enumerate(row):
            if val:
                rect(x + i * pix, y + j * pix, pix + 0.08, pix + 0.08, navy)
    link(url, x, y, w, w)


def frame(folder, n):
    return art / folder / "frames" / f"shot_{n:04d}.png"


def img(src, x=0, y=0, w=W, h=H, shade=None, density=2.15, pos=(0.5, 0.5)):
    key = hashlib.sha256(str((src, src.stat().st_mtime_ns, w, h, shade, density, pos)).encode()).hexdigest()[
        :16
    ]
    dst = tmp / f"scene-{key}.jpg"
    if not dst.exists():
        im = ImageOps.fit(
            Image.open(src).convert("RGB"),
            (round(w * density), round(h * density)),
            method=Image.Resampling.LANCZOS,
            centering=pos,
        )
        if shade:
            # Falloff is confined to the type area.
            l, t, b = shade

            def mask(d, start, end):
                k = Image.new("L", (d, 1))
                k.putdata(
                    [
                        round(255 * (1 - min(1, max(0, (v / d - start) / (end - start)))) ** 1.5)
                        for v in range(d)
                    ]
                )
                return k

            from PIL.ImageChops import lighter

            edge = Image.new("L", im.size, 0)
            if l:
                edge = lighter(edge, mask(im.width, l * 0.35, l).resize(im.size))
            if t:
                edge = lighter(
                    edge, mask(im.height, 0.005, t).transpose(Image.Transpose.ROTATE_270).resize(im.size)
                )
            if b:
                edge = lighter(
                    edge, mask(im.height, 0.06, b).transpose(Image.Transpose.ROTATE_90).resize(im.size)
                )
            im = Image.composite(Image.new("RGB", im.size, "#04111D"), im, edge)
        im.save(dst, quality=94, subsampling=0, optimize=True)
    c.drawImage(str(dst), x, H - y - h, w, h)


def mini(name, x, y, w):
    src = root / "studio/food" / (name + ".png")
    im = Image.open(src)
    im = im.crop(im.getbbox())
    im.thumbnail((round(w * 3), round(w * 3)))
    dst = tmp / f"{name}-{w}.png"
    im.save(dst)
    h = w * im.height / im.width
    c.drawImage(str(dst), x, H - y, w, h, mask="auto")


def start(n, title, night=False):
    global fg, mute, accent, page, rule, bg
    page = n
    if n != 1:
        c.showPage()
    c.scale(0.75, 0.75)
    c.bookmarkPage(f"p{n}")
    c.addOutlineEntry(f"{n:02d}  {title}", f"p{n}")
    fg, mute, accent, rule, bg = (
        (white, muted, gold, "#466071", navy) if night else (ink, faint, brick, "#BDC2B3", paper)
    )
    rect(0, 0, W, H, bg)


def header(label, info):
    circle(62, 37, 4.5, accent)
    draw("单程食旅", 77, 42, 15, fg, "Bold")
    draw("  /  " + label, 150, 42, 14, accent, "Bold")
    draw(info, 1142, 42, 14, mute, "Num", "r")
    line(58, 62, 1142, 62, rule, 0.85)


def footer(label, dest, credit=None):
    line(58, 614, 1142, 614, rule, 0.85)
    action(label, dest, 58, 648)
    if credit:
        width = draw(credit, 607, 646, 12, mute, "Text", "c", limit=695)
        link(notice, 607 - width / 2, 628, width, 26)
    else:
        parts = [
            ("© OpenStreetMap contributors", osm),
            ("  ·  ODbL 1.0   /   ", notice),
            ("github.com/Boulea7/one-way-feast", repo),
        ]
        cursor = 607 - sum(c.stringWidth(s, "Text", 12) for s, _ in parts) / 2
        for caption, url in parts:
            width = draw(caption, cursor, 646, 12, mute)
            link(url, cursor, 628, width, 26)
            cursor += width
    if page != 2:
        draw("目录", 986, 648, 14, accent, "Bold")
        link(2, 974, 625, 59, 36)
    draw(f"{page:02d}   /   12", 1142, 648, 16, fg, "Num", "r")
    if page < 12:
        link(page + 1, 1052, 625, 99, 34)


start(1, "单程食旅", True)
img(args.poster, density=2.6)
link(2, 0, 0, 1200, 620)
link(notice, 40, 624, 348, 43)


start(2, "三条路线")
header("读图指南", "FIELD ATLAS    /    2026.12.19")
draw("三种吃法，各要走多远？", 57, 143, 51, ink, "Headline")
para(
    [
        "只走公路，三种吃法都无法走遍全球。于是我们改用球面最短弧连接相邻两站，每个门店编号只访问一次。",
        "起点和终点自由选择，末站不用返回起点。三份行程来自同一批样本，都还没有证明是最短路线。",
    ],
    60,
    191,
    19,
    32,
    faint,
    1076,
)
for x, s in [(60, "翻到地图"), (214, "站数"), (339, "路程对比  /  从零起算"), (1002, "球面公里")]:
    draw(s, x, 284, 15, faint, "Bold")
line(58, 297, 1142, 297, faint)
for j, (count, length, _) in enumerate(numbers):
    y = 344 + j * 72
    col = [brick, brass, forest][j]
    draw(names[j], 59, y, 23, col, "Bold")
    draw(f"{count:,}", 215, y, 24, ink, "Num")
    rect(339, y - 18, 575, 14, "#E7E3D4")
    extent = length / 665807 * 575
    rect(339, y - 18, extent, 14, col)
    draw(f"{length:,}", 1074, y + 1, 32, ink, "Num", "r")
    draw(f"{5 + j:02d}", 1141, y - 1, 17, col, "Num", "r")
    line(58, y + 23, 1142, y + 23, rule, 0.72)
    link(j + 5, 57, y - 46, 1086, 69)
for j, (s, i) in enumerate(
    [
        ("三条支路", 3),
        ("空白地区", 4),
        ("跨越大洋", 8),
        ("穿插吃法", 9),
        ("冰岛八站", 10),
        ("距离下界", 11),
        ("六十年", 12),
    ]
):
    x = 60 + j * 159
    draw(f"{i:02d}", x, 574, 17, brick, "Num")
    draw(s, x + 29, 574, 17, ink, "Bold")
    link(i, x - 4, 548, 130, 38)
footer("打开互动地球", site)

start(3, "三条支路", True)
img(frame("bridges", 226), shade=(0, 0.30, 0.34))
header("路网限制", "CANADA    /    ROAD NETWORK")
draw("三条支路，只有两个端点", 58, 134, 46, white, "Headline")
draw(
    "夏威夷和美国本土之间，没有一条公路相连。",
    60,
    176,
    18,
    muted,
    limit=444,
)
xy = json.loads((art / "bridges/labels.json").read_text(encoding="utf-8"))["xy"][225]
for j, (s, (px, py)) in enumerate(zip(["起点", "必须折返", "终点"], xy)):
    px *= W / 3840
    py *= H / 2160
    tx, ty = [(190, 266), (443, 236), (1010, 299)][j]
    co = coral if j == 1 else gold
    draw(s, tx, ty, 23, co, "Bold", "c")
    xx, yy = (tx + 62, ty - 8) if j == 1 else (tx, ty + 12)
    circle(xx, yy, 2.8, co)
    line(xx, yy, px * 0.7 + xx * 0.3, py * 0.7 + yy * 0.3, co, 1.1)
para(
    [
        "即使在连通的公路网上也可能无解。加拿大的爱德华王子岛、布雷顿角岛和黄刀镇各有一条全年公路通往外界。",
        "起点和终点最多安排在其中两地。剩下那一处，去过之后就得沿原路折返。",
    ],
    60,
    551,
    18,
    30,
    white,
    1077,
)
footer(
    "查看门店与交通依据",
    report + "roads.md",
    "简化路网示意  ·  非地理比例  /  同一公路反向也算重复，未计船舶和航空",
)

start(4, "还有多少店没上图")
header("数据核查", "COVERAGE    /    2026.09   +   2026.12")
draw("空白最明显的地方", 57, 145, 50, ink, "Headline")
para(
    [
        "四个来源共提供 265,246 条带坐标的记录。去重和筛选后，",
        "留下 65,843 个门店编号，分布在 164 个国家和地区。",
    ],
    60,
    198,
    19,
    33,
    faint,
    550,
)
numw = draw("81,975", 57, 332, 79, brick, "Num")
draw("家", 57 + numw + 18, 325, 26, brick, "Headline")
para(
    [
        "两家品牌在 2026 年 9 月底披露的全球门店总数。",
        "12 月地图中的编号数相当于这一数字的 80.32%。",
        "两次统计相隔近三个月，数量比无法证明每家店都能",
        "一一对应。旧址、重复和漏店可能同时存在。",
    ],
    60,
    376,
    18,
    31,
    ink,
    470,
)
action(
    "麦当劳季报", "https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm", 60, 552
)
action(
    "百胜集团季报",
    "https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm",
    208,
    552,
)
action("内地数据来源", report + "coverage.md", 368, 552)
line(602, 104, 602, 566, rule)
draw("中国内地收录的门店尤其少", 651, 142, 25, ink, "Bold")
draw("每个方格代表披露数的 1%，末格按比例填色。", 652, 179, 16, faint)
for x, label, n, m, col in [(652, "全球", 65843, 81975, forest), (919, "中国内地", 6043, 22702, brick)]:
    draw(label, x, 230, 18, ink, "Bold")
    for idx in range(100):
        xp = x + (idx % 10) * 20
        yp = 251 + (idx // 10) * 20
        rect(xp, yp, 16, 16, "#E0DDCC")
        f = max(0, min(1, n / m * 100 - idx))
        if f:
            rect(xp, yp, 16 * f, 16, col)
    draw(f"{n / m * 100:.2f}%", x, 509, 47, col, "Num")
    draw(f"{n:,} 点   /   {m:,} 家", x, 548, 17, ink, "Bold")
footer("逐市场对照门店数", site + "?view=coverage")

legs = [
    (
        "夏威夷 · Lihue",
        "新西兰 · Kaitaia",
        "夏威夷到加利福尼亚",
        "前 15 站都在夏威夷。",
        "第 16 站到达美国西海岸。",
    ),
    (
        "夏威夷 · 考艾岛",
        "毛里求斯 · Grand Port",
        "巴西到南非",
        "第 41,255 站后横跨南大西洋。",
        "这是三条路线中最长的一段。",
    ),
    (
        "夏威夷 · 考艾岛",
        "毛里求斯 · Rose Belle",
        "夏威夷到塔希提岛",
        "起点与麦当劳路线相同。",
        "最后一站换成了肯德基。",
    ),
]
for idx, (b, (start_name, end_name, ocean, line1, line2)) in enumerate(zip(brands, legs)):
    start(5 + idx, names[idx])
    accent = [brick, brass, forest][idx]
    header("环球路线图", f"PLATE   0{idx + 1}    /    03")
    r = routes[b]
    leg = r["top_legs"][0]
    img(art / "prints" / (b + ".png"), 312, 83, 854, 512.4, density=4.25)
    link(rel + "feast-plates.zip", 312, 83, 854, 512)
    draw(names[idx], 57, 149, 31, ink, "Headline")
    if idx == 0:
        mini("bucket", 230, 158, 62)
    if idx == 1:
        mini("burger", 226, 156, 68)
    if idx == 2:
        mini("bucket", 258, 143, 37)
        mini("burger", 222, 158, 53)
    draw(f"{r['stops']:,} 站   /   {r['areas']} 个国家和地区", 60, 190, 15, accent, "Bold")
    line(65, 232, 65, 287, accent, 1.4)
    circle(65, 232, 5.1, accent)
    circle(65, 287, 5.1, accent)
    circle(65, 287, 3, paper)
    for k, lbl in enumerate([start_name, end_name]):
        draw(lbl, 83, 238 + k * 55, 16, ink, "Bold", limit=219)
        link(site + "?route=" + b + "&view=stop&stop=" + r[["first", "last"][k]], 56, 211 + k * 55, 241, 36)
    line(59, 328, 292, 328, rule)
    draw("最长一段", 59, 362, 16, faint, "Bold")
    numw = draw(f"{leg['km']:,.0f}", 57, 418, 50, accent, "Num")
    draw("公里", 57 + numw + 13, 416, 17, accent, "Bold")
    draw(ocean, 60, 452, 18, ink, "Bold")
    para([line1, line2], 60, 495, 16, 27, faint, 236)
    action("看最长段", site + f"?view=leg&route={b}", 60, 574, accent)
    action("飞行长镜头", site + f"?view=flight&cut={b}", 177, 574, accent)
    footer("下载这条路线的行程表", rel + f"feast-{b}.zip")


start(8, "跨一次太平洋", True)
img(frame("pacific", 108), shade=(0.46, 0.18, 0.30))
header("合并路线的最长一段", "PACIFIC    /    087    +    088")
draw("跨一次太平洋", 58, 165, 47, white, "Headline")
draw("4,159.88", 53, 293, 95, gold, "Num")
draw("公里", 60, 340, 26, gold, "Headline")
para(["从夏威夷的麦当劳出发，下一家", "麦当劳远在塔希提岛。"], 60, 399, 20, 34, white, 344)
para(["把最短的 15,391 段加起来，", "仍比这次跨洋少约 423 米。"], 60, 502, 20, 34, muted, 366)
xy = json.loads((art / "pacific/labels.json").read_text(encoding="utf-8"))["xy"][107]
for j, (name, code) in enumerate([("夏威夷", "087    /    PAHOA"), ("塔希提岛", "088    /    ARUE")]):
    x, y = [v * W / 3840 for v in xy[j]]
    draw(name, x, y + 60, 23, white, "Bold", "c")
    draw(code, x, y + 86, 14, gold, "Num", "c")
    link(
        site + "?view=stop&stop=" + routes["both"]["top_legs"][0][["origin", "destination"][j]],
        x - 73,
        y - 12,
        146,
        104,
    )
draw("三维示意将短弧抬高。门店坐标和当前营业状态仍需核实。", 1142, 586, 14, muted, "Text", "r")
footer("转动这颗地球", site + "?view=leg")

start(9, "穿插吃，少走多少路")
header("重排行程", "COMPARE    /    01   +   02   vs   03")
draw("穿插着吃，少走了多少？", 57, 145, 49, ink, "Headline")
draw(
    "把两条单品牌行程放在一起，可以逐段检查合并时换掉了哪些连接。只要两端的门店编号分别对应，就算同一段，方向不限。",
    60,
    192,
    18,
    faint,
    limit=1080,
)
u = routes["kfc"]["distance_km"] + routes["mcd"]["distance_km"]
v = routes["both"]["distance_km"]
common = 357462.839185
for i, (length, title, n, col) in enumerate([(u, "分两趟吃", 35743, brick), (v, "合成一趟", 35744, forest)]):
    y = 252 + 114 * i
    draw(title, 59, y + 34, 20, ink, "Bold")
    extent = 747 * length / u
    same = 747 * common / u
    rect(181, y, extent, 54, col)
    rect(181, y, same, 54, "#27494D")
    line(181 + same, y, 181 + same, y + 54, paper, 2)
    draw("保留 30,098 段", 181 + same * 0.5, y + 34, 17, white, "Bold", "c")
    draw(
        ("换掉 " if not i else "新接 ") + f"{n:,} 段",
        181 + (same + extent) * 0.5,
        y + 34,
        17,
        white,
        "Bold",
        "c",
    )
    draw(f"{length:,.0f} 公里", 181 + extent + 13, y + 35, 21, ink, "Bold")
    draw(
        f"保留约 357,463 公里，{'换掉的' if not i else '新接的'}部分合计约 {length - common:,.0f} 公里。",
        181,
        y + 81,
        15,
        faint,
    )
line(57, 477, 1142, 477, rule)
draw("35.57%", 55, 565, 73, brick, "Num")
draw("多接一段，反而少走约 36.75 万公里。", 351, 525, 24, ink, "Bold")
para(
    ["这里只比较三份已算出的行程。分开走时没计两趟之间的转场，", "也没有把路程差换算成真实的交通费或时间。"],
    353,
    558,
    17,
    25,
    faint,
    750,
)
footer("查看逐段复算过程", report + "journey.md")

start(10, "冰岛八站", True)
img(frame("iceland", 233), 430, 105, 720, 405, density=3.3)
header("冰岛八站", "ICELAND    /    8!   =   40,320")
draw("先去远一点的店", 58, 150, 42, white, "Headline")
para(
    [
        "冰岛样本里有八家肯德基。试遍所有",
        "40,320 种走法，发现最短的路线在",
        "第三站 B 做了个看似吃亏的选择。",
    ],
    60,
    199,
    18,
    30,
    muted,
    399,
)
for j, (order, first, total, col) in enumerate(
    [("B    G    H    E", "5.19", "95.72", muted), ("B    H    G    E", "5.78", "94.23", gold)]
):
    y = 349 + j * 67
    if j == 0:
        for x, s in [(60, "中间四站"), (229, "B 后一段"), (336, "全程公里")]:
            draw(s, x, 310, 14, white, "Bold")
    for i, name in enumerate(order.split()):
        if i < 3:
            line(81 + i * 41, y - 8, 93 + i * 41, y - 8, col, 1.2)
        draw(name, 60 + i * 41, y, 21, col, "Num")
    draw(first, 230, y, 23, col, "Num")
    draw(total, 336, y, 23, col, "Num")
    if not j:
        line(60, y + 23, 416, y + 23, rule)
para(
    ["先到 H 比先到 G 多走约 590 米，", "从 G 去 E 却比从 H 去 E 少约 2,080 米，", "整趟省了 1.49 公里。"],
    60,
    492,
    18,
    30,
    white,
    400,
)
xy = json.loads((art / "iceland/labels.json").read_text(encoding="utf-8"))["xy"][232]

delta = [(21, 31), (17, -32), (11, 43), (-24, -30), (-46, 1), (-74, 0), (19, 30), (-23, 34)]
for letter, (xx, yy), (dx, dy) in zip("ADBHGECF", xy, delta, strict=True):
    x, y = 430 + xx * 720 / 3840, 105 + yy * 405 / 2160
    tx, ty = x + dx, y + dy
    line(x, y, tx, ty, white, 1.1)
    circle(x, y, 4, white)
    circle(x, y, 3, brick)
    circle(tx, ty, 12, navy)
    draw(letter, tx, ty + 5, 15, gold, "Num", "c")
draw("A  从 Selfoss 出发", 430, 549, 17, gold, "Bold")
draw("F  抵达 Keflavík 店", 1149, 549, 17, gold, "Bold", "r")
draw("地形高度放大 5.8 倍，里程按球面计算。", 1149, 587, 14, muted, "Text", "r")
action("核对八站与最短走法", report + "iceland.md", 430, 587)
footer(
    "自己排一次站序",
    site + "?view=game",
    "© OpenStreetMap contributors · ODbL 1.0    /    ÍslandsDEM v1.0 + IS 50V · Náttúrufræðistofnun · CC BY 4.0",
)

start(11, "离最短还有多远")
header("最优性核查", "LOWER BOUND    /    OPEN PATH")
draw("离最短还有多远？", 57, 144, 48, ink, "Headline")
draw(
    "冰岛的八站可以穷举，六万多站则需要另找办法。把答案夹在两个可以复查的数字之间，就能知道最多还能省多少。",
    60,
    191,
    18,
    faint,
    limit=1078,
)
for i, (x, label) in enumerate(
    [(60, "路线"), (391, "最短长度下界"), (644, "可行路线长度"), (905, "最多还能省"), (1142, "差距上限")]
):
    draw(label, x, 257, 17, ink, "Bold", "r" if i else "l")
line(58, 272, 1142, 272, ink)
for j, b in enumerate(brands):
    r = routes[b]
    y = 319 + j * 62
    col = [brick, brass, forest][j]
    draw(names[j], 60, y, 21, col, "Bold")
    for k, (x, entry) in enumerate(
        [(391, math.floor(100 * r["lower_km"]) / 100), (644, r["distance_km"]), (905, r["max_saving_km"])]
    ):
        draw(f"{entry:,.2f}", x, y, 27, ink, "Num", "r")
    draw(f"{r['gap_ceiling_pct']:.2f}%", 1142, y, 27, col, "Num", "r")
    line(58, y + 17, 1142, y + 17, rule)
draw(
    "公里数保留两位小数。下界向下取，路线长度四舍五入，可省里程向上取。百分比用原数值计算后向上保留两位小数。",
    60,
    489,
    15,
    faint,
    limit=1080,
)
para(
    [
        "下界由独立程序放宽访问约束求得。差距上限等于可行长度除以下界再减一。以合并路线为例，",
        "它比理论最短路线至多长 1.73%。三条路线均已核对编号唯一，且没有重复的相邻站对。",
    ],
    60,
    541,
    18,
    32,
    ink,
    1078,
)
footer("查看证明与核验程序", repo + "/tree/main/solver/bound")

start(12, "每天吃三家", True)
img(frame("finale", 115), shade=(0.42, 0.18, 0.54))
header("尾声", "ONE WAY FEAST    /    2026")
draw("每天吃三家", 57, 153, 49, white, "Headline")
draw("60", 53, 307, 155, gold, "Num")
draw("年", 269, 300, 60, gold, "Headline")
para(
    ["一天也不歇，吃完 65,843 站约需六十年。", "这还没算旅途时间。到那时，店也会变。"],
    60,
    357,
    19,
    32,
    white,
    448,
)
qr(site + "?view=film", 60, 418, 113)
action("观看 84 秒短片", site + "?view=film", 195, 461, gold, 18)
action("下载数据、模型与原声", repo + "/releases/latest", 195, 504, gold, 16)
draw(
    "门店数据经筛选与归并，来自 OpenStreetMap、Overture Maps Foundation、Foursquare 和 All The Places。底图来自 Natural Earth。",
    60,
    570,
    14,
    muted,
    limit=1080,
)
draw(
    "冰岛地形经裁剪、着色和三维改编。门店总数依据麦当劳、百胜集团和百胜中国的公开披露。路线仅作研究，不供导航。",
    60,
    597,
    14,
    muted,
    limit=1080,
)
footer("来源及许可", notice)
c.save()
print(args.output, args.output.stat().st_size)
