"""Prepare the South American shell and the meanders of the Amazon. Run with the studio venv."""

import csv
import json
import sys
import urllib.request
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
import pyogrio
import shapely
from PIL import Image
from pyproj import Geod, Transformer
from scipy.fft import fftfreq, irfft2, rfft2, rfftfreq
from scipy.interpolate import CubicSpline

cv2.setNumThreads(1)
work = Path(sys.argv[1]).resolve()
work.mkdir(exist_ok=True, parents=True)
sources = {
    "SR_HR": (
        "raster",
        "b2619fff2fc73c17152983c066adfaa25c4b626916b822bad2fae8bcd9be41a5",
    ),
    "units": (
        "cultural",
        "45bebe2aaf8bf42b9daf4428594925bcb11eabd32fe9dc6e0acf681438053eb5",
    ),
    "ne_10m_lakes": (
        "physical",
        "0803a06f9c3cb4671d89b68c48b142aad9366ba40f665245e12a913fbc61722a",
    ),
    "admin_1_states_provinces_lines": (
        "cultural",
        "86acd56ce6c0e47f5fa79725591533b5766f26d6ed1437b086f2b8d4028fe456",
    ),
    "rivers_lake_centerlines": (
        "physical",
        "ded71b01870855ccfe19b51f2ec14c9bb48fae23c0e9f3c11974d426433b5c38",
    ),
}
files = {}
for key, (folder, digest) in sources.items():
    name = key + ".zip"
    paths = (
        work / name,
        work.parent / "globe" / name,
        work.parent / "brazilmap" / name,
        work.parent.parent / "geo" / name,
    )
    path = next((p for p in paths if p.is_file()), None)
    if path is None:
        path = work / name
        source = {"units": "admin_0_map_units", "ne_10m_lakes": "lakes"}.get(key, key)
        url = (
            "https://naturalearth.s3.amazonaws.com/10m_"
            + folder
            + "/ne_10m_"
            + source
            + ".zip"
        )
        if key == "SR_HR":
            url = "https://naturalearth.s3.amazonaws.com/10m_raster/SR_HR.zip"
        with urllib.request.urlopen(url, timeout=120) as stream:
            raw = stream.read(60000000)
        assert sha256(raw).hexdigest() == digest, key
        path.write_bytes(raw)
    assert sha256(path.read_bytes()).hexdigest() == digest, key
    files[key] = path


def row(path, key, value):
    with path.open(encoding="utf-8-sig") as f:
        return next(x for x in csv.DictReader(f) if x[key] == value)


source = (
    Path(sys.argv[2]) if len(sys.argv) > 2 else Path("sources/field/andes/review.csv")
)
if not source.is_file():
    source = work.parent.parent / "fields/andes/release/review.csv"
candidate = row(source, "review_id", "k-5be4f7b9443a0")
assert (
    candidate["decision"] == "propose" and candidate["nearest_id"] == "k-b326764310be4"
)
old = row(Path("data/stores.csv"), "id", candidate["nearest_id"])


def ll(key):
    v = old if key == "Pucallpa" else candidate
    return (float(v["lon"]), float(v["lat"]))


geod = Geod(a=6371008.8, b=6371008.8)
km = geod.inv(*ll("Pucallpa"), *ll("Iquitos"))[2] / 1000
assert abs(float(candidate["nearest_km"]) - km) < 1e-06 and round(km, 3) == 533.136
plan = {
    "km": km,
    "pair": ["Pucallpa", "Iquitos"],
    "ids": [old["id"], candidate["review_id"]],
}
Image.MAX_IMAGE_PIXELS = 234000000
with ZipFile(files["SR_HR"]) as z, z.open("SR_HR.tif") as f:
    shade = np.asarray(Image.open(f).crop((30 * 60, 30 * 60, 180 * 60, 165 * 60)), "f")
print("SR", shade.shape, np.percentile(shade, [1, 10, 50, 90, 99]), flush=True)


def smooth(a, sigma):
    return cv2.GaussianBlur(a, (0, 0), sigma)


def relief(a):
    pad = 100
    b = np.pad(a, pad, mode="reflect")
    dx = rfftfreq(b.shape[1]).astype("f")[None, :] * np.float32(2 * np.pi)
    dy = fftfreq(b.shape[0]).astype("f")[:, None] * np.float32(2 * np.pi)
    d = (dx + dy) * 0.707
    inverse = -1j * d / (d * d + 0.14 * (dx * dx + dy * dy) + 0.0016)
    return irfft2(rfft2(b) * inverse, s=b.shape)[pad:-pad, pad:-pad].copy()


def lerp(rgb, color, weight):
    w = weight[:, :, None]
    rgb *= 1 - w
    rgb += np.asarray(color, "f") * w


def mask(n):
    return np.zeros((n[1], n[0]), "uint8")


def distance(m):
    return cv2.distanceTransform(255 - m, cv2.DIST_L2, 5)


def terrain(name, lon, lat):
    print(name, flush=True)
    keys = plan["pair"]
    w, h = (5376, 4096)
    size = (w, h)
    shape = (h, w)
    u = np.linspace(-1, 1, w)
    v = np.linspace(-1, 1, h)
    east = lon + u * (13 + 56 * u**2)
    north = lat + v * (13 + 46 * v**2)
    extent = (-145, -69, -2, 56)

    def pix(p):
        return np.rint(
            np.stack(
                [
                    np.interp(p[:, 0], east, np.arange(w)),
                    np.interp(p[:, 1], north, np.arange(h)[::-1]),
                ],
                1,
            )
        ).astype("i4")

    def xy(p):
        return p

    def read(key, cols=()):
        frame = pyogrio.read_dataframe(
            files[key], bbox=extent, columns=list(cols)
        ).clip(extent)
        return frame

    def paint(layer, geoms, width=1, tone=255):
        for part in shapely.get_parts(geoms):
            if part.geom_type == "Polygon":
                cv2.fillPoly(layer, [pix(shapely.get_coordinates(part.exterior))], tone)
                for hole in part.interiors:
                    cv2.fillPoly(layer, [pix(shapely.get_coordinates(hole))], 0)
            else:
                cv2.polylines(
                    layer,
                    [pix(shapely.get_coordinates(part))],
                    False,
                    tone,
                    width,
                    cv2.LINE_AA,
                )

    a = np.empty(shape, "f")
    for k in range(0, h, 128):
        rx, ry = np.meshgrid(
            (east + 150) * 60 - 0.5, (60 - north[::-1][k : k + 128]) * 60 - 0.5
        )
        a[k : k + 128] = cv2.remap(
            shade, rx.astype("f"), ry.astype("f"), cv2.INTER_CUBIC
        )
    z = relief(a)
    z = np.tanh(
        z / max(3.0, 2.45 * np.std(z[h // 4 : h * 3 // 4, w // 4 : w * 3 // 4]))
    )
    tone = np.tanh((a - smooth(a, 7)) / 26)
    dz = cv2.Sobel(z, cv2.CV_32F, 1, 0) + cv2.Sobel(z, cv2.CV_32F, 0, 1)
    tone = 0.58 * tone + 0.42 * np.tanh(dz * 0.72)
    del a, dz
    water, streams, states, grid, home = [mask(size) for _ in range(5)]
    nations = read("units", ["ADM0_A3"])
    water[:] = 255
    paint(water, nations.geometry.values, tone=0)
    paint(home, nations[nations.ADM0_A3 == "PER"].geometry.values)
    paint(water, read("ne_10m_lakes").geometry.values)
    rivers = read("rivers_lake_centerlines", ["scalerank"])
    for rank, line in zip(rivers.scalerank, rivers.geometry):
        paint(streams, [line], 3 if rank <= 5 else 1, 255 if rank <= 6 else 140)
    states_g = read("admin_1_states_provinces_lines", ["ADM0_A3"])
    paint(states, states_g[states_g.ADM0_A3 == "PER"].geometry.values, 1)
    inc = 5
    for lng in np.arange(np.ceil(extent[0]), extent[2], inc):
        paint(
            grid,
            [
                shapely.LineString(
                    xy(
                        np.stack(
                            [np.full(250, lng), np.linspace(extent[1], extent[3], 250)],
                            1,
                        )
                    )
                )
            ],
        )
    for phi in np.arange(np.ceil(extent[1]), extent[3], inc):
        paint(
            grid,
            [
                shapely.LineString(
                    xy(
                        np.stack(
                            [np.linspace(extent[0], extent[2], 250), np.full(250, phi)],
                            1,
                        )
                    )
                )
            ],
        )
    z -= 0.13 * smooth(streams.astype("f") / 255, 3)
    rgb = np.zeros((*shape, 3), "f")
    rgb[:] = (22, 84, 65)
    lerp(rgb, (192, 159, 97), np.maximum(0, z - 0.03) * 0.64)
    lerp(rgb, (13, 40, 64), np.maximum(-z, 0) * 0.74)
    rgb *= 1 + 0.65 * tone[:, :, None]
    lerp(rgb, (124, 180, 167), grid.astype("f") / 255 * 0.17)
    lerp(rgb, (239, 185, 104), states.astype("f") / 255 * 0.31)
    lerp(rgb, (68, 162, 190), streams.astype("f") / 255 * 0.91)
    rgb *= np.where(home == 255, 1.0, 0.7).astype("f")[:, :, None]
    outline = cv2.dilate(home, np.ones((7, 7), "uint8")) - cv2.erode(
        home, np.ones((7, 7), "uint8")
    )
    lerp(rgb, (230, 186, 128), outline.astype("f") / 255 * 0.64)
    depth = distance(255 - water)
    shelf = np.exp(-depth / 30)
    water_rgb = np.zeros_like(rgb)
    water_rgb[:] = (6, 21, 40)
    lerp(water_rgb, (15, 88, 117), shelf)
    lerp(water_rgb, (154, 214, 209), np.exp(-depth / 3) * 0.78)
    for distance_px in (10, 23, 41, 66):
        lerp(
            water_rgb,
            (62, 162, 165),
            np.maximum(0, 1 - np.abs(depth - distance_px) * 0.7) * 0.31,
        )
    lerp(water_rgb, (102, 166, 187), grid.astype("f") / 255 * 0.22)
    rgb[water == 255] = water_rgb[water == 255]
    del water_rgb, shelf, depth
    cv2.imwrite(
        str(work / (name + ".png")), np.clip(rgb, 0, 255).astype("uint8")[:, :, ::-1]
    )
    height = np.where(water == 255, 0.0, 0.12 + 0.15 * (home == 255) + 0.26 * z)
    hmap = cv2.resize(height, (w // 4, h // 4), interpolation=cv2.INTER_AREA)[
        ::-1
    ].copy()
    yaw = np.radians(lat)

    def sphere(lng, phi, hgt):
        a = np.radians(lng - lon)
        b = np.radians(phi)
        r = 63.710088 + hgt
        ex = np.cos(b) * np.sin(a)
        sy = np.cos(b) * np.cos(a)
        nz = np.sin(b)
        return np.stack(
            [
                r * ex,
                r * (nz * np.cos(yaw) - sy * np.sin(yaw)),
                r * (nz * np.sin(yaw) + sy * np.cos(yaw)) - 63.710088,
            ],
            -1,
        )

    vertices = sphere(*np.meshgrid(east[2::4], north[2::4]), hmap).astype("f")

    def xyz(p):
        return sphere(p[:, 0], p[:, 1], 0.59)

    np.save(work / (name + ".npy"), vertices)

    def path(i, j, count):
        start, end = (ll(i), ll(j))
        return xyz(
            np.asarray([start, *geod.npts(*start, *end, count - 2), end])
        ).tolist()

    layout = {"points": {k: xyz(np.array([ll(k)]))[0].tolist() for k in keys}}
    layout["measure"] = path(*plan["pair"], 401)
    plan[name] = layout


terrain("Peru", -73.91, -6.08)


# Local model. Preserve the Natural Earth centreline, spline between the
# supplied points and sculpt shorelines, islands and subsidiary channels.
def valley():
    extent = (-73.52, -3.88, -73.12, -3.61)
    rivers = pyogrio.read_dataframe(files["rivers_lake_centerlines"], bbox=extent)
    amazon = rivers[rivers.name == "Amazonas"].clip(extent)
    tr = Transformer.from_crs(
        "EPSG:4326",
        "+proj=aeqd +lon_0=-73.248 +lat_0=-3.75 +datum=WGS84 +units=km",
        always_xy=True,
    )
    xy = -10 * np.stack(tr.transform(*shapely.get_coordinates(amazon.geometry).T), 1)
    xy = xy[(xy[:, 0] > -80) & (xy[:, 0] < 60) & (xy[:, 1] < 115)]
    xy = xy[xy[:, 1].argsort()]
    print("river", xy, flush=True)
    plan["town"] = list(-10 * np.array(tr.transform(*ll("Iquitos"))))
    plan["river"] = xy.tolist()
    y, x = np.mgrid[-98:92:0.20, -105:85:0.20].astype("f")
    centre = CubicSpline(xy[:, 1], xy[:, 0], bc_type="natural")(y[:, 0]).astype("f")
    path = np.column_stack([centre, y[:, 0]])
    near = mask(x.shape[::-1])

    def px(line):
        return np.round((np.asarray(line) + [105, 98]) * 5).astype("i4")

    def stroke(line, r):
        near[:] = 0
        cv2.polylines(near, [px(line)], False, 255)
        return distance(near) * 0.2 - r

    shape = stroke(path, 9.1 + 1.28 * np.sin(y * 0.139) + 0.52 * np.sin(y * 0.37))
    rng = np.random.default_rng(296)
    for coords, width in [
        ([(-80, -55), (-28, -31), (-19, -18), (-28, -7), (-26, 8), (-13, 19)], 1.8),
        ([(0, -44), (10, -37), (17, -29), (30, -34), (51, -4), (80, 0)], 1.25),
        ([(52, 90), (49, 57), (34, 42), (15, 38), (-3, 34), (-17, 23)], 1.53),
        ([(-96, -15), (-45, -1), (-42, 10), (-54, 23), (-60, 43)], 1.8),
        ([(-43, -87), (-41, -38), (-22, -17), (-23, -7)], 1.01),
    ]:
        t = np.arange(len(coords))
        channel = CubicSpline(t, coords, bc_type="natural")(np.linspace(0, t[-1], 200))
        shape = np.minimum(shape, stroke(channel, width))
    for cx, cy, sx, sy in [
        (-4, -34, 2.9, 8.7),
        (-5, 1.5, 1.51, 5.3),
        (-43, 28, 7.2, 2.3),
    ]:
        shape = np.maximum(
            shape,
            (1 - np.sqrt(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2)) * min(sx, sy),
        )
    for step, gain in [(21, 0.35), (6, 0.155), (3, 0.062)]:
        rough = rng.normal(size=(950 // step, 950 // step)).astype("f")
        shape += gain * cv2.resize(rough, (950, 950), interpolation=cv2.INTER_CUBIC)
    h = 0.36 * np.tanh(shape * 0.94) + 0.09
    h += np.minimum(1, np.maximum(0, shape * 0.1)) * (
        0.23 + 0.12 * np.sin(0.26 * y) + 0.085 * np.cos(0.31 * x)
    )
    np.save(work / "river.npy", np.stack([x, y, h, shape], 2).astype("f"))


valley()
(work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2))
