"""Sculpt the North American shell and two local survey dials. Run with the studio venv."""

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
from pyproj import CRS, Geod, Transformer
from scipy.fft import fftfreq, irfft2, rfft2, rfftfreq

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
    "roads": (
        "cultural",
        "880b235383a1e1ccf33f4ea6f82b6755a2ffbce07e3974e412b43e88fe954ae9",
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
            raw = stream.read(60_000_000)
        assert sha256(raw).hexdigest() == digest, key
        path.write_bytes(raw)
    assert sha256(path.read_bytes()).hexdigest() == digest, key
    files[key] = path


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from solver.path.two_regions import check

result = check(Path("data"))
points = {str(p["seq"]): p for p in result["stations"]}
changes = result["changes"]
groups = {
    k: sorted({str(p) for leg in x["add"] for p in leg}) for k, x in changes.items()
}
geod = Geod(a=6371008.8, b=6371008.8)


def ll(seq):
    p = points[str(seq)]
    return float(p["lon"]), float(p["lat"])


km, a, b = min(
    (geod.inv(*ll(a), *ll(b))[2] / 1000, a, b)
    for a in groups["OK"]
    for b in groups["WI_MI"]
)
assert round(km, 6) == result["min_between_km"] and (a, b) == ("1963", "1377")
plan = {
    "stations": points,
    "groups": groups,
    "changes": changes,
    "pair": [a, b],
    "km": km,
}
Image.MAX_IMAGE_PIXELS = 234000000
with ZipFile(files["SR_HR"]) as z, z.open("SR_HR.tif") as f:
    shade = np.asarray(Image.open(f).crop((5 * 60, 5 * 60, 170 * 60, 90 * 60)), "f")
print("SR", shade.shape, np.percentile(shade, [1, 10, 50, 90, 99]), flush=True)


def smooth(a, sigma):
    return cv2.GaussianBlur(a, (0, 0), sigma)


def relief(a):
    # Recover a band-limited sculptural height proxy from NW-lit hillshade.
    # Neither its absolute altitude nor its vertical scale is measured elevation.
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


def terrain(name, lon, lat, half):
    print(name, flush=True)
    local = name != "USA"
    keys = groups[name] if local else sorted(points)
    w, h = (1920, 1920) if local else (5760, 3840)
    size = w, h
    shape = (h, w)
    proj = CRS.from_proj4(
        f"+proj=laea +lon_0={lon} +lat_0={lat} +datum=WGS84 +units=km"
    )
    tr = Transformer.from_crs("EPSG:4326", proj, always_xy=True)
    if local:
        extent = (lon - 3, lat - 3, lon + 3, lat + 3)

        def pix(p):
            return np.rint((p / [half, -half] + 1) * 0.5 * w).astype("i4")

        def xy(p):
            return np.stack(tr.transform(*p.T), 1)
    else:
        # The centre of the shell has the highest sampling density.
        u = np.linspace(-1, 1, w)
        v = np.linspace(-1, 1, h)
        east = lon + u * (28 + 51 * u**2)
        north = lat + v * (16 + 23 * v**2)
        extent = (-174, 0, -12, 83)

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
        return frame.to_crs(proj) if local else frame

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

    if local:
        gx, gy = np.meshgrid(
            np.linspace(-half, half, w // 8 + 1), np.linspace(half, -half, h // 8 + 1)
        )
        x, y = tr.transform(gx, gy, direction="INVERSE")
        uv = np.stack([(x + 175) * 60 - 0.5, (85 - y) * 60 - 0.5], 2).astype("f")
        uv = cv2.resize(uv, (w + 8, h + 8), interpolation=cv2.INTER_LINEAR)[4:-4, 4:-4]
        a = cv2.remap(shade, uv, None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        del uv
    else:
        # Strip interpolation keeps temporary arrays modest on the render host.
        a = np.empty(shape, "f")
        for k in range(0, h, 128):
            rx, ry = np.meshgrid(
                (east + 175) * 60 - 0.5, (85 - north[::-1][k : k + 128]) * 60 - 0.5
            )
            a[k : k + 128] = cv2.remap(
                shade, rx.astype("f"), ry.astype("f"), cv2.INTER_CUBIC
            )
    z = relief(a)
    z = np.tanh(
        z / max(3.0, 2.45 * np.std(z[h // 4 : h * 3 // 4, w // 4 : w * 3 // 4]))
    )
    if local:
        rng = np.random.default_rng(1377)
        for step, gain in [(38, 0.050), (15, 0.022), (5, 0.009)]:
            noise = rng.normal(size=(h // step, w // step)).astype("f")
            z += gain * cv2.resize(noise, size, interpolation=cv2.INTER_CUBIC)
    tone = np.tanh((a - smooth(a, 7)) / 26)
    dz = cv2.Sobel(z, cv2.CV_32F, 1, 0) + cv2.Sobel(z, cv2.CV_32F, 0, 1)
    tone = 0.58 * tone + 0.42 * np.tanh(dz * (3 if local else 0.72))
    del a, dz
    water, streams, states, grid, home = [mask(size) for _ in range(5)]
    if local:
        home[:] = 255
    else:
        nations = read("units", ["ADM0_A3"])
        water[:] = 255
        paint(water, nations.geometry.values, tone=0)
        paint(home, nations[nations.ADM0_A3 == "USA"].geometry.values)
    paint(water, read("ne_10m_lakes").geometry.values)
    rivers = read("rivers_lake_centerlines", ["scalerank"])
    for rank, line in zip(rivers.scalerank, rivers.geometry):
        paint(
            streams,
            [line],
            (5 if local else 3) if rank <= 5 else (2 if local else 1),
            255 if rank <= 6 else 140,
        )
    states_g = read("admin_1_states_provinces_lines", ["ADM0_A3"])
    paint(
        states, states_g[states_g.ADM0_A3 == "USA"].geometry.values, 3 if local else 2
    )
    inc = 0.5 if local else 5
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
    rgb[:] = (26, 69, 66) if local else (28, 83, 79)
    lerp(rgb, (192, 159, 97), np.maximum(0, z - 0.03) * (0.43 if local else 0.64))
    lerp(rgb, (13, 40, 64), np.maximum(-z, 0) * 0.74)
    rgb *= 1 + (0.43 if local else 0.65) * tone[:, :, None]
    if local:
        roads = read("roads", ["type"])
        lines = mask(size)
        for kind, line in zip(roads.type, roads.geometry):
            main = kind == "Major Highway"
            paint(lines, [line], 2 if main else 1, 255 if main else 136)
        lerp(rgb, (209, 183, 129), lines.astype("f") / 255 * 0.38)
        contour = np.abs((z * 5 + 0.5) % 1 - 0.5)
        lerp(rgb, (147, 169, 132), np.maximum(1 - contour * 7, 0) * 0.24)
    lerp(rgb, (124, 180, 167), grid.astype("f") / 255 * 0.17)
    lerp(rgb, (239, 185, 104), states.astype("f") / 255 * (0.58 if local else 0.53))
    lerp(rgb, (68, 162, 190), streams.astype("f") / 255 * 0.91)
    if not local:
        rgb *= np.where(home == 255, 1.0, 0.60).astype("f")[:, :, None]
        outline = cv2.dilate(home, np.ones((7, 7), "uint8")) - cv2.erode(
            home, np.ones((7, 7), "uint8")
        )
        lerp(rgb, (230, 186, 128), outline.astype("f") / 255 * 0.64)
    depth = distance(255 - water)
    shelf = np.exp(-depth / (27 if local else 30))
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
    if local:
        height = np.where(water == 255, -0.16, 0.12 + 0.22 * z)
        # x, y and z in Blender units. The cut surface is a 9-unit radius disc.
        axis = np.linspace(-9, 9, 513)
        hmap = cv2.resize(height, (513, 513), interpolation=cv2.INTER_AREA)[::-1].copy()
        u, v = np.meshgrid(axis, axis)
        vertices = np.stack([u, v, hmap], 2).astype("f")

        def xyz(p):
            xy_proj = xy(p)
            uv = pix(xy_proj)
            h = height[uv[:, 1], uv[:, 0]]
            return np.column_stack([xy_proj * 9 / half, 0.5 + h * 0.37])
    else:
        height = np.where(water == 255, 0.0, 0.12 + 0.15 * (home == 255) + 0.22 * z)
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
        start, end = ll(i), ll(j)
        return xyz(
            np.asarray([start, *geod.npts(*start, *end, count - 2), end])
        ).tolist()

    layout = {"points": {k: xyz(np.array([ll(k)]))[0].tolist() for k in keys}}
    if local:
        for op in ("remove", "add"):
            layout[op] = [path(i, j, 101) for i, j in changes[name][op]]
    else:
        layout["measure"] = path(*plan["pair"], 401)
    plan[name] = layout


for spec in [
    ("OK", -96.20, 36.05, 127),
    ("WI_MI", -89.06, 44.5, 159),
    ("USA", -93, 40.32, None),
]:
    terrain(*spec)
(work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2))
