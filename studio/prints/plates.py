# /// script
# requires-python = ">=3.13"
# dependencies = [
#   "aggdraw==1.5.0", "geopandas==1.2.1", "img2pdf==0.6.3", "numpy==2.5.5",
#   "pillow==13.0.0", "pyogrio==0.13.0", "pyproj==3.8.0", "scipy==1.18.1",
#   "shapely==2.2.0",
# ]
# ///

"""Draw the one-way route atlas from local Natural Earth and route files."""

import argparse
import csv
import itertools
from functools import lru_cache
from hashlib import sha256
from math import cos, hypot, pi, sin
from pathlib import Path
from zipfile import ZipFile

import aggdraw
import geopandas as gpd
import img2pdf
import numpy as np
import pyproj
import shapely
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, map_coordinates

ROOT = Path(__file__).resolve().parents[2]
ART = Path.home() / ".cache/one-way-feast/art"
GLOBE = pyproj.Geod(a=6371008.8, f=0)
MODES = ("kfc", "mcd", "both")
CHECKSUMS = {
    "SR_HR": "b2619fff2fc73c17152983c066adfaa25c4b626916b822bad2fae8bcd9be41a5",
    "ne_10m_land": "e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc",
    "ne_10m_lakes": "0803a06f9c3cb4671d89b68c48b142aad9366ba40f665245e12a913fbc61722a",
}

W, H = 6000, 3600
CX, CY, RX = W // 2, 1750, 2760
RY = RX // 2
PROJ = pyproj.Proj("+proj=moll +R=6371008.8")
SCALE = RX / PROJ(180, 0)[0]
PAPER, INK, FAINT = "#FCF6E8", "#173940", "#577070"
BRICK, OCHRE = "#BD412A", "#AB6414"
GOLD, RED = "#FFBA20", "#E13A26"
BRANDS = {"mcd": ("麦当劳", "McDonald’s"), "kfc": ("肯德基", "KFC")}


def project(lon, lat):
    x, y = PROJ(lon, lat)
    return CX + x * SCALE, CY - y * SCALE


@lru_cache
def polygons(layer):
    data = gpd.read_file(f"zip://{ART}/globe/ne_10m_{layer}.zip")
    return data.geometry.explode(index_parts=False)


def land_mask():
    mask = Image.new("L", (RX * 2, RY * 2))
    canvas = ImageDraw.Draw(mask)

    def draw(ring, color):
        lon, lat = np.asarray(ring.coords)[:, :2].T
        x, y = project(lon.clip(-180, 180), lat)
        xy = np.column_stack((x - CX + RX, y - CY + RY))
        canvas.polygon(xy.round().astype(int).ravel().tolist(), fill=color)

    for layer, color in [("land", 255), ("lakes", 0)]:
        for shape in polygons(layer):
            shape = shapely.segmentize(shape, 0.25)
            draw(shape.exterior, color)
            for hole in shape.interiors:
                draw(hole, 255 - color)
    return mask


def geography(out):
    # Cache a common plate. Project the hillshade by inverse pixel lookup in strips.
    path = out / ".earth-v2.png"
    if path.exists():
        return Image.open(path).convert("RGB")
    page = Image.new("RGB", (W, H), PAPER)
    mask = land_mask()
    Image.MAX_IMAGE_PIXELS = 250_000_000
    with ZipFile(ART / "globe/SR_HR.zip") as z, z.open("SR_HR.tif") as f:
        shade = np.asarray(Image.open(f).resize((10800, 5400), Image.Resampling.LANCZOS))
    coast = distance_transform_edt(np.asarray(mask) == 0).astype("f")
    edge = mask.filter(ImageFilter.GaussianBlur(1.2))
    for start in range(0, RY * 2, 100):
        stop = min(RY * 2, start + 100)
        ys, xs = np.mgrid[start:stop, 0 : RX * 2]
        lon, lat = PROJ((xs - RX) / SCALE, (RY - ys) / SCALE, inverse=True)
        valid = np.isfinite(lon)
        hill = map_coordinates(
            shade, [(90 - np.where(valid, lat, 0)) * 30, (180 + np.where(valid, lon, 0)) * 30], order=1
        ).astype("f")
        offset = np.clip(hill - 206, -110, 45)[..., None]
        land = np.array([239, 225, 192]) + offset * [0.90, 0.88, 0.64]
        boundary = (255 - np.asarray(edge)[start:stop])[..., None] / 255
        land -= boundary * [110, 106, 80]
        depth = coast[start:stop]
        waves = np.clip(1 - abs((depth - 3) % 7 - 3.5) / 1.35, 0, 1)
        shelf = np.exp(-depth / 24) * (1 + 0.65 * waves)
        sea = np.array([26, 66, 78]) + shelf[..., None] * [28, 49, 43]
        rgb = np.where(np.asarray(mask)[start:stop, :, None] > 0, land, sea)
        rgb[~valid] = (252, 246, 232)
        page.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (CX - RX, CY - RY + start))
    page.save(path)
    return page


def route(mode):
    with (ROOT / "data/stores.csv").open(encoding="utf8") as f:
        stores = {s["id"]: s for s in csv.DictReader(f) if mode in ("both", s["brand"])}
    with (ROOT / f"data/routes/{mode}.csv").open(encoding="utf8") as f:
        rows = [dict(r, **stores[r["id"]]) for r in csv.DictReader(f)]
    if len({row["id"] for row in rows}) != len(rows) or len(rows) != len(stores):
        raise ValueError(f"{mode}: route and stores do not match")
    lon, lat, legs, totals, seq = np.array(
        [[float(row[k]) for k in ("lon", "lat", "leg_km", "total_km", "seq")] for row in rows]
    ).T
    measured = np.r_[0.0, GLOBE.inv(lon[:-1], lat[:-1], lon[1:], lat[1:])[2] / 1000]
    np.testing.assert_array_equal(seq, np.arange(1, len(rows) + 1))
    np.testing.assert_allclose(measured, legs, rtol=0, atol=1e-6)
    np.testing.assert_allclose(np.cumsum(measured), totals, rtol=0, atol=1e-6)
    return rows


def split_legs(rows):
    # Add geodesic waypoints, then cut at the seam before projection.
    points = [(float(s["lon"]), float(s["lat"])) for s in rows]
    for i, (a, b) in enumerate(itertools.pairwise(points)):
        n = int(float(rows[i + 1]["leg_km"]) / 22)
        arc = [a] + (GLOBE.npts(*a, *b, n) if n else []) + [b]
        segment = [a]
        for (lon, lat), (lon2, lat2) in itertools.pairwise(arc):
            if abs(lon - lon2) > 180:
                seam = 180 if lon > 0 else -180
                cross = lat + (lat2 - lat) * (seam - lon) / (lon2 + 2 * seam - lon)
                yield i + 1, segment + [(seam, cross)]
                segment = [(-seam, cross)]
            segment.append((lon2, lat2))
        yield i + 1, segment


def line(page, pts, color, width):
    brush = aggdraw.Draw(page)
    brush.line(np.asarray(pts).flatten().tolist(), aggdraw.Pen(color, width))
    brush.flush()


def circle(page, x, y, radius, fill, stroke=None, width=1, y_radius=None):
    r2 = y_radius or radius
    brush = aggdraw.Draw(page)
    brush.ellipse(
        (x - radius, y - r2, x + radius, y + r2),
        aggdraw.Pen(stroke, width) if stroke else None,
        aggdraw.Brush(fill) if fill else None,
    )
    brush.flush()


@lru_cache(maxsize=80)
def font(face, size):
    base = Path("/System/Library/Fonts")
    name, index = {
        "body": ("PingFang", 7),
        "bold": ("PingFang", 11),
        "song": ("SimSong", 1),
        "display": ("Supplemental/Baskerville", 0),
        "italic": ("Supplemental/Baskerville", 2),
        "caps": ("Avenir Next", 2),
        "sans": ("Avenir Next", 5),
        "number": ("Supplemental/Didot", 0),
    }[face]
    file = base / (name + ".ttc")
    if not file.exists():
        file = next(
            Path("/System/Library/AssetsV2").glob(f"com_apple_MobileAsset_Font*/*/AssetData/{name}.ttc"),
            None,
        )
    if not file:
        raise FileNotFoundError(f"Missing {name}.ttc in the local macOS font library")
    return ImageFont.truetype(str(file), size, index=index)


def text(page, x, y, title, face, size, color=INK, track=0, align="l"):
    f = font(face, size)
    draw = ImageDraw.Draw(page)
    length = sum(f.getlength(c) for c in title) + (len(title) - 1) * track if track else f.getlength(title)
    at = x - length * {"l": 0, "c": 0.5, "r": 1}[align]
    box = f.getbbox(title)
    top = y - (box[1] + box[3]) / 2
    if track:
        for ch in title:
            draw.text((at, top), ch, color, font=f)
            at += f.getlength(ch) + track
    else:
        draw.text((at, top), title, color, font=f)
    return length


def graticule(page):
    canvas = aggdraw.Draw(page)
    for i in range(-165, 180, 15):
        lat = np.linspace(-90, 90, 450)
        pt = np.column_stack(project(np.full_like(lat, i), lat))
        canvas.line(pt.ravel().tolist(), aggdraw.Pen("#8FA196", 2 if i == 0 else 1.5, 121))
    for lat in range(-75, 90, 15):
        canvas.line(
            (*project(-180, lat), *project(180, lat)), aggdraw.Pen("#92AA9A", 3 if lat == 0 else 1.5, 142)
        )
    labels = []
    for side in (-1, 1):
        for lat in range(-86, 87):
            x, y = project(180 * side, lat)
            dx, dy = x - CX, (y - CY) * 4
            k = hypot(dx, dy)
            u, v = dx / k, dy / k
            tick = 35 if lat % 15 == 0 else 26 if lat % 5 == 0 else 18
            canvas.line(
                (x + 8 * u, y + 8 * v, x + tick * u, y + tick * v),
                aggdraw.Pen(INK, 3 if lat % 5 == 0 else 1.7),
            )
            if lat % 15 == 0:
                deg = f"{abs(lat)}°" + ("N" if lat > 0 else "S" if lat < 0 else "")
                labels.append((x + 47 * u, y + 68 * v, deg, "caps", 28, FAINT, 1, "r" if side < 0 else "l"))
    canvas.flush()
    for label in labels:
        text(page, *label)
    for add, width in ((1, 4), (8, 2)):
        circle(page, CX, CY, RX + add, None, INK, width, RY + add)
    for lon in [-150, -120, -90, -30, 0, 60, 90, 150]:
        x, y = project(lon, 0)
        deg = f"{abs(lon)}°" + ("E" if lon > 0 else "W" if lon < 0 else "")
        color = "#A2BEBE"
        text(page, x + 12, y + 26, deg, "sans", 25, color)


def trace(page, rows, segments):
    canvas = aggdraw.Draw(page)
    widths = (2.25, 3.15, 4.15)
    paths = {(k, w): aggdraw.Path() for k in BRANDS for w in widths}
    caps = []
    coords = np.array([p for _, arc in segments for p in arc])
    xy = np.column_stack(project(*coords.T))
    offset = 0
    for i, arc in segments:
        brand = rows[i]["brand"]
        km = float(rows[i]["leg_km"])
        width = widths[0] if km < 28 else widths[1] if km < 84 else widths[2]
        path = paths[brand, width]
        caps.append((xy[offset + len(arc) - 1], width / 2, brand))
        path.moveto(*xy[offset])
        for p in xy[offset + 1 : offset + len(arc)]:
            path.lineto(*p)
        offset += len(arc)
    colors = {"kfc": "#F24329", "mcd": GOLD}
    for (brand, width), path in paths.items():
        canvas.path(path, aggdraw.Pen("#663520", width * (1.64 if brand == "mcd" else 1.35), 220))
    for (brand, width), path in paths.items():
        canvas.path(path, aggdraw.Pen(colors[brand], width))
    ink = {k: aggdraw.Brush(color) for k, color in colors.items()}
    for (x, y), r, brand in caps:
        canvas.ellipse((x - r, y - r, x + r, y + r), ink[brand])
    canvas.flush()


def header(page, mode, rows):
    accent = OCHRE if mode == "mcd" else BRICK
    draw = ImageDraw.Draw(page)
    for margin, width in ((74, 4), (88, 2)):
        draw.rectangle((margin, margin, W - margin, H - margin), outline=INK, width=width)
    text(page, 180, 206, "全球门店路线图", "bold", 43, accent, 10)
    line(page, [(607, 206), (788, 206)], accent, 3)
    text(page, 826, 206, f"PLATE  {MODES.index(mode) + 1:02}", "caps", 37, accent, 7)
    text(page, 165, 382, "单程食旅", "song", 244, INK, 16)
    text(page, CX, 220, "ONE WAY FEAST", "display", 79, INK, 19, "c")
    for i, key in enumerate(reversed(BRANDS) if mode == "both" else [mode]):
        zh, en = BRANDS[key]
        x = 205 + 408 * i
        shade = RED if key == "kfc" else GOLD
        solo = mode != "both"
        circle(page, x, 608, 25 if solo else 20, shade, INK, 3)
        text(page, x + 48, 608, zh, "bold", 68 if solo else 56, INK, 3)
        text(page, x + (290 if solo else 248), 608, en, "caps", 52 if solo else 39)
    text(page, W - 175, 206, "球面距离", "bold", 43, accent, 9, "r")
    text(page, W - 432, 206, "GREAT-CIRCLE DISTANCE", "caps", 34, accent, 5, "r")
    text(page, W - 335, 395, f"{float(rows[-1]['total_km']):,.0f}", "number", 251, INK, 0, "r")
    text(page, W - 167, 421, "km", "italic", 118, INK, 0, "r")
    text(page, W - 175, 613, "家门店", "bold", 54, INK, 4, "r")
    text(page, W - 400, 613, f"{len(rows):,}", "display", 96, accent, 2, "r")


def inset(page, rows, segments, center, origin, title, align):
    """Show a 12 km disk at 2x resolution, with matching scale across both cities."""
    radius, scale = 624, 52
    lon, lat = origin
    local = pyproj.Proj(f"+proj=aeqd +lon_0={lon} +lat_0={lat} +R=6371008.8 +units=km")
    box = shapely.box(lon - 0.22, lat - 0.2, lon + 0.22, lat + 0.2)
    panel = Image.new("RGB", (radius * 2,) * 2, "#2B5660")
    draw = ImageDraw.Draw(panel)

    def xy(coords):
        east, north = local(*np.asarray(coords)[:, :2].T)
        return np.column_stack((radius + scale * east, radius - scale * north))

    for layer, ink, reverse in [("land", "#EDE3C9", "#2B5660"), ("lakes", "#2B5660", "#EDE3C9")]:
        geo = polygons(layer)
        for poly in shapely.get_parts(geo[geo.intersects(box)].intersection(box)):
            draw.polygon(xy(poly.exterior.coords).ravel().tolist(), fill=ink)
            for hole in poly.interiors:
                draw.polygon(xy(hole.coords).ravel().tolist(), fill=reverse)

    canvas = aggdraw.Draw(panel)
    for pos in range(0, radius * 2, scale * 2):
        canvas.line((pos, 0, pos, radius * 2), aggdraw.Pen("#9B9E8C", 1.8, 150))
        canvas.line((0, pos, radius * 2, pos), aggdraw.Pen("#9B9E8C", 1.8, 150))
    center_xy = xy([(float(s["lon"]), float(s["lat"])) for s in rows])
    inside = np.linalg.norm(center_xy - radius, axis=1) < radius
    # Every link is at most 22 km. Keep through-routes even if both stores are outside.
    ids = np.array([i for i, arc in segments for _ in arc[1:]])
    links = xy([p for _, arc in segments for pair in itertools.pairwise(arc) for p in pair]).reshape(-1, 4)
    near = np.linalg.norm(links[:, :2] - radius, axis=1) < radius + 22 * scale
    for i, point in zip(ids[near], links[near]):
        color = RED if rows[i]["brand"] == "kfc" else GOLD
        canvas.line(tuple(point), aggdraw.Pen("#723D22", 10))
        canvas.line(tuple(point), aggdraw.Pen(color, 6.2))
    for i in np.flatnonzero(inside):
        x, y = center_xy[i]
        color = RED if rows[i]["brand"] == "kfc" else GOLD
        canvas.ellipse((x - 10, y - 10, x + 10, y + 10), aggdraw.Pen(INK, 3.2), aggdraw.Brush(color))
    canvas.flush()
    mask = Image.new("L", panel.size)
    ImageDraw.Draw(mask).ellipse((0, 0, *panel.size), fill=255)
    x, y = center
    page.paste(
        panel.resize((radius, radius), Image.Resampling.LANCZOS),
        (x - radius // 2, y - radius // 2),
        mask.resize((radius, radius), Image.Resampling.LANCZOS),
    )
    circle(page, x, y, radius / 2, None, INK, 4)
    circle(page, x, y, radius / 2 + 11, None, INK, 2)
    ticks = aggdraw.Draw(page)
    for j in range(48):
        phi = pi * j / 24
        tip = 333 if j % 3 == 0 else 328
        ticks.line(
            (x + 323 * cos(phi), y + 323 * sin(phi), x + tip * cos(phi), y + tip * sin(phi)),
            aggdraw.Pen(INK, 2.5 if j % 3 == 0 else 1.5),
        )
    ticks.flush()
    tx = x + (378 if align == "l" else -378)
    text(page, tx, y - 8, title[0], "song", 78, INK, 5, align)
    text(page, tx, y + 74, title[1], "caps", 36, BRICK, 6, align)
    text(page, tx, y + 159, f"半径 12 公里内 {inside.sum()} 家", "body", 39, INK, 1, align)
    text(
        page,
        tx,
        y + 228,
        f"{lat:.3f}° N   {abs(lon):.3f}° {'W' if lon < 0 else 'E'}",
        "sans",
        33,
        FAINT,
        1,
        align,
    )


def labels(page, rows):
    for x, y, zh, en in [
        (1200, 1990, "太平洋", "PACIFIC OCEAN"),
        (2410, 1346, "大西洋", "ATLANTIC OCEAN"),
        (4130, 2460, "印度洋", "INDIAN OCEAN"),
        (2780, 2840, "南大洋", "SOUTHERN OCEAN"),
    ]:
        text(page, x, y, zh, "body", 46, "#9DBBBE", 28, "c")
        text(page, x, y + 68, en, "display", 32, "#90B1B4", 10, "c")

    for idx, label in ((0, "起点"), (-1, "终点")):
        row = rows[idx]
        x, y = project(float(row["lon"]), float(row["lat"]))
        if row["region"] == "HI":
            place, detail = "夏威夷", f"{row['city']}, Hawaii"
            tx, ty = (712, 1055) if row["brand"] == "kfc" else (846, 1250)
        elif row["country"] == "MU":
            place, detail = "毛里求斯", (row["city"] or row["region"]) + ", Mauritius"
            tx, ty = 3960, 2090
        elif row["country"] == "NZ":
            place, detail = "新西兰", row["city"]
            tx, ty = 5382, 2220
        else:
            raise ValueError("Update endpoint labels for the latest route.")
        align = "c" if row["country"] == "NZ" else "l"
        leader = (
            [(x, y), (x, ty + 111), (tx + tx - x, ty + 111)]
            if align == "c"
            else [(x, y), (tx - 44, ty + 18), (tx - 19, ty + 18)]
        )
        line(page, leader, PAPER, 2.5)
        circle(page, x, y, 23, INK, PAPER, 4)
        if not idx:
            circle(page, x, y, 10, PAPER)
        else:
            ImageDraw.Draw(page).rectangle((x - 9, y - 9, x + 9, y + 9), fill=PAPER)
        text(page, tx, ty, f"{label} · {place}", "bold", 49, PAPER, 3, align)
        text(page, tx, ty + 69, detail, "italic", 41, PAPER, 0, align)
    end_idx = max(range(1, len(rows)), key=lambda i: float(rows[i]["leg_km"]))
    a, b = rows[end_idx - 1], rows[end_idx]
    pair = frozenset((a["country"], b["country"]))
    if pair == {"US", "PF"}:
        tx, ty, fraction = 800, 1552, 0.33
    elif pair == {"US"} and {a["region"], b["region"]} == {"HI", "CA"}:
        tx, ty, fraction = 878, 1340, 0.50
    elif pair == {"BR", "ZA"}:
        tx, ty, fraction = 2490, 2435, 0.50
    else:
        raise ValueError("Check the longest leg before printing.")
    pts = GLOBE.npts(float(a["lon"]), float(a["lat"]), float(b["lon"]), float(b["lat"]), 99)
    if pair == {"US", "PF"} and a["country"] != "US":
        fraction = 1 - fraction
    x, y = project(*pts[round(100 * fraction) - 1])
    if pair in ({"BR", "ZA"}, {"US"}):
        leader = [(x, y), (x, ty - 57), (tx, ty - 57)]
    else:
        leader = [(x, y), (tx - 47, ty + 15), (tx - 20, ty + 15)]
    line(page, leader, PAPER, 2)
    circle(page, x, y, 9, PAPER, INK, 2)
    text(page, tx, ty, "最长单段", "bold", 38, PAPER, 2)
    text(page, tx + 193, ty + 1, f"{float(b['leg_km']):,.0f} km", "caps", 46, PAPER)
    text(page, tx, ty + 68, a["city"] + "  –  " + b["city"], "italic", 40, PAPER)


def embellish(page, mode):
    accent = OCHRE if mode == "mcd" else BRICK
    draw = ImageDraw.Draw(page)
    for side in (-1, 1):
        x, y = CX + side * 557, 220
        line(page, [(x + side * 61, y), (x + side * 303, y)], accent, 2)
        for j in range(8):
            a = pi * j / 4
            h = 42 if j % 2 == 0 else 23
            draw.polygon(
                [
                    (x - 8 * sin(a), y + 8 * cos(a)),
                    (x + h * cos(a), y + h * sin(a)),
                    (x + 8 * sin(a), y - 8 * cos(a)),
                ],
                fill=accent,
            )
        circle(page, x, y, 5, PAPER)
    for x in (81, W - 81):
        for y in (81, H - 81):
            draw.polygon([(x, y - 27), (x + 27, y), (x, y + 27), (x - 27, y)], fill=INK)
            draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=PAPER)


def footer(page, mode):
    line(page, [(176, 3317), (W - 176, 3317)], INK, 2)
    statement = "仅含已定位的样本门店，每家经过一次。路线按球面距离估算，不保证最短，不供导航。局部图采用简化海岸线。"
    if mode == "both":
        statement = "每段按到达门店的品牌着色。" + statement
    text(page, 180, 3378, statement, "body", 38, INK)
    text(page, W - 180, 3378, "MOLLWEIDE    /    15°   GRID", "caps", 33, FAINT, 4, "r")
    text(
        page,
        180,
        3457,
        "© OpenStreetMap contributors   ·   https://www.openstreetmap.org/copyright   ·   ODbL 1.0"
        "       /       Overture Maps   ·   Foursquare   ·   All The Places   ·   Natural Earth",
        "sans",
        35,
        FAINT,
    )
    text(page, W - 180, 3457, "github.com/Boulea7/one-way-feast", "caps", 36, INK, 1, "r")


def render(mode, out, proof):
    rows = route(mode)
    segments = list(split_legs(rows))
    page = geography(ART / "prints")
    graticule(page)
    trace(page, rows, segments)
    header(page, mode, rows)
    labels(page, rows)
    inset(page, rows, segments, (510, 2945), (-73.9873, 40.7440), ("纽约", "NEW YORK"), "l")
    inset(page, rows, segments, (5490, 2945), (114.158, 22.282), ("香港", "HONG KONG"), "r")
    embellish(page, mode)
    footer(page, mode)

    print(
        f"{mode}  {len(rows):,} stores  {float(rows[-1]['total_km']):,.3f} km  "
        f"{len(segments) - len(rows) + 1} seam cut(s)",
        flush=True,
    )
    if proof:
        page.resize((2000, 1200), Image.Resampling.LANCZOS).save(out / f"{mode}-proof.jpg", quality=95)
        return
    png = out / f"{mode}.png"
    page.save(png, dpi=(300, 300))
    page.resize((2500, 1500), Image.Resampling.LANCZOS).save(
        out / f"{mode}.jpg", quality=93, subsampling=0, optimize=True, progressive=True
    )
    (out / f"{mode}.pdf").write_bytes(
        img2pdf.convert(
            str(png),
            engine=img2pdf.Engine.internal,
            nodate=True,
            author="Boulea7",
            title=f"One Way Feast / Plate {MODES.index(mode) + 1:02}",
            layout_fun=img2pdf.get_fixed_dpi_layout_fun((300, 300)),
        )
    )


def main():
    global ART
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--art", type=Path, default=ART, help="Art root with a globe/ subdirectory")
    parser.add_argument("--out", type=Path, help="Defaults to prints/ in the art root")
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    parser.add_argument("--proof", action="store_true", help="Write 2000 px JPEG proofs only")
    args = parser.parse_args()
    ART = args.art.expanduser().resolve()
    for name, checksum in CHECKSUMS.items():
        source = ART / "globe" / f"{name}.zip"
        if sha256(source.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Unexpected Natural Earth input: {name}")
    (ART / "prints").mkdir(parents=True, exist_ok=True)
    out = args.out or ART / "prints"
    out.mkdir(parents=True, exist_ok=True)
    for mode in args.modes:
        render(mode, out, args.proof)


if __name__ == "__main__":
    main()
