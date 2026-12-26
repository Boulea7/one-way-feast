"""Prepare projected relief and cartography in kilometres. Run with the studio venv."""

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
from pyproj import CRS, Geod, Transformer
from scipy.fft import fftfreq, irfft2, rfft2, rfftfreq
from scipy.spatial import Delaunay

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


def records(name):
    with Path(name).open(encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f) if r["country"] == "BR"}


stores = records("data/stores.csv")
extra = records("data/updates/extra.csv")
assert len(extra) == 23
trio = {
    "start": stores["k-3cf4c011b23d6"],
    "extra": extra["add-4c420435bb36e"],
    "end": stores["k-65bbf5965f8db"],
}
geod = Geod(a=6371008.8, b=6371008.8)


def ll(row):
    return (float(row["lon"]), float(row["lat"]))


Image.MAX_IMAGE_PIXELS = 234000000
with ZipFile(files["SR_HR"]) as z, z.open("SR_HR.tif") as f:
    shade = np.asarray(Image.open(f).crop((78 * 60, 67 * 60, 161 * 60, 137 * 60)), "f")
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


def terrain(local):
    title = "detail" if local else "brazil"
    print("Processing", title, flush=True)
    lon, lat = (-48.61, -20.05) if local else (-54.0, -14.0)
    proj = CRS.from_proj4(
        f"+proj=laea +lon_0={lon} +lat_0={lat} +datum=WGS84 +units=km"
    )
    tr = Transformer.from_crs("EPSG:4326", proj, always_xy=True)
    bounds = (-790, -790, 790, 790) if local else (-8200, -4700, 4600, 5300)
    left, _bottom, right, top = bounds
    w, h = (4096, 4096) if local else (5120, 4000)
    size = w, h
    scale = w / (right - left)

    def pix(p):
        return np.rint((p - [left, top]) * [scale, -scale]).astype("i4")

    def sample(a, p):
        uv = ((p - [left, top]) * [scale, -scale]).astype("f")
        return np.concatenate(
            [
                cv2.remap(a, q[:, None, :], None, cv2.INTER_LINEAR).ravel()
                for q in np.array_split(uv, 1 + len(p) // 30000)
            ]
        )

    def read(key, cols=()):
        bb = (-60, -31, -37, -10) if local else (-105, -58, -10, 36)
        rows = pyogrio.read_dataframe(files[key], bbox=bb, columns=list(cols)).clip(bb)
        return rows.to_crs(proj)

    def paint(layer, geoms, width=1, tone=255):
        for part in shapely.get_parts(geoms):
            if part.geom_type == "Polygon":
                cv2.fillPoly(layer, [pix(shapely.get_coordinates(part.exterior))], tone)
                for hole in part.interiors:
                    cv2.fillPoly(layer, [pix(shapely.get_coordinates(hole))], 0)
            else:
                pts = pix(shapely.get_coordinates(part))
                cv2.polylines(layer, [pts], False, tone, width, cv2.LINE_AA)

    spacing = 8
    gx, gy = np.meshgrid(
        np.arange(0, w + spacing, spacing), np.arange(0, h + spacing, spacing)
    )
    x, y = tr.transform(gx / scale + left, top - gy / scale, direction="INVERSE")
    uv = np.stack([(x + 102) * 60 - 0.5, (23 - y) * 60 - 0.5], 2).astype("f")
    uv = cv2.resize(uv, (w + spacing, h + spacing), interpolation=cv2.INTER_LINEAR)[
        4:-4, 4:-4
    ]
    a = cv2.remap(shade, uv, None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    del uv
    z = relief(a)
    z /= np.std(z[h // 4 : h * 3 // 4, w * 3 // 8 : w * 7 // 8])
    z = np.tanh(z / 2.0)
    print("relief range", np.percentile(z, [5, 50, 95]), flush=True)
    if local:
        # Fine tooling on the model. Smooth spatially correlated noise is
        # intentionally smaller than either cartographic relief or river valleys.
        rng = np.random.default_rng(256)
        for step, weight in [(42, 0.042), (18, 0.024), (7, 0.011), (3, 0.006)]:
            rough = rng.normal(size=(h // step, w // step)).astype("f")
            z += weight * cv2.resize(rough, size, interpolation=cv2.INTER_CUBIC)
    water, streams, states, grid = [mask(size) for _ in range(4)]
    paint(water, read("ne_10m_lakes").geometry.values)
    rivers = read("rivers_lake_centerlines", ["scalerank"])
    for rank, line in zip(rivers.scalerank, rivers.geometry):
        paint(
            streams,
            [line],
            (4 if local else 2) if rank <= 5 else (2 if local else 1),
            255 if rank <= 6 else 170,
        )
    states_g = read("admin_1_states_provinces_lines", ["ADM0_A3"])
    paint(
        states, states_g[states_g.ADM0_A3 == "BRA"].geometry.values, 2 if local else 1
    )
    major = 1 if local else 5
    for lng in range(-100, -11, major):
        paint(
            grid,
            [
                shapely.LineString(
                    np.stack(
                        tr.transform(np.full(901, lng), np.linspace(-56, 34, 901)), 1
                    )
                )
            ],
        )
    for phi in range(-55, 35, major):
        paint(
            grid,
            [
                shapely.LineString(
                    np.stack(
                        tr.transform(np.linspace(-100, -12, 901), np.full(901, phi)), 1
                    )
                )
            ],
        )
    if local:
        z -= 0.09 * smooth(np.maximum(streams, water).astype("f") / 255, 4)
    tone = np.tanh((a - smooth(a, 8)) / 28)
    dz = cv2.Sobel(z, cv2.CV_32F, 1, 0) + cv2.Sobel(z, cv2.CV_32F, 0, 1)
    tone = 0.58 * tone + 0.42 * np.tanh(dz * (3 if local else 0.65))
    del a, dz
    rgb = np.zeros((h, w, 3), "f")
    rgb[:] = (21, 64, 68) if local else (30, 98, 85)
    lerp(rgb, (200, 170, 108), np.clip(z - 0.05, 0, 1) * (0.56 if local else 0.61))
    lerp(rgb, (5, 40, 56), np.maximum(-z, 0) * 0.63)
    rgb *= 1 + (0.43 if local else 0.62) * tone[:, :, None]
    if local:
        roads = read("roads", ["type"])
        lines = mask(size)
        for kind, line in zip(roads.type, roads.geometry):
            paint(
                lines,
                [line],
                2 if kind == "Major Highway" else 1,
                255 if kind == "Major Highway" else 135,
            )
        lerp(rgb, (198, 181, 142), lines.astype("f") / 255 * 0.52)
        # Engraved isolines, intentionally unlabeled because z is illustrative.
        contour = np.abs((z * 6 + 0.5) % 1 - 0.5)
        lerp(rgb, (142, 190, 162), np.maximum(1 - contour * 7, 0) * 0.31)
    lerp(rgb, (206, 216, 185), grid.astype("f") / 255 * 0.21)
    lerp(rgb, (233, 198, 137), states.astype("f") / 255 * (0.56 if local else 0.39))
    lake = np.maximum(streams, water)
    foam = cv2.dilate(lake, np.ones((5, 5), "uint8")) - lake
    lerp(rgb, (73, 181, 191), foam.astype("f") / 255 * (0.48 if local else 0.20))
    lerp(rgb, (11, 43, 67) if local else (61, 182, 195), lake.astype("f") / 255 * 0.86)

    def save(name, rgb):
        cv2.imwrite(
            str(work / (name + ".png")),
            np.clip(rgb, 0, 255).astype("uint8")[:, :, ::-1],
        )

    def record(row, hmap):
        p = tr.transform(*ll(row))
        return {
            "id": row["id"],
            "city": row["city"],
            "point": [*p, float(sample(hmap, np.array([p]))[0])],
        }

    plan = {"bounds": bounds}
    if local:
        save("detail", rgb)
        height = 8 * z
        plan["trio"] = {k: record(v, height) for k, v in trio.items()}
        plan["routes"] = []
        for i, j in (("start", "end"), ("start", "extra"), ("extra", "end")):
            p, q = ll(trio[i]), ll(trio[j])
            path = np.array([p, *geod.npts(*p, *q, 239), q])
            xy = np.stack(tr.transform(*path.T), 1)
            plan["routes"].append({"km": geod.inv(*p, *q)[2] / 1000, "xy": xy.tolist()})
    else:
        nations = read("units", ["ADM0_A3"])
        br = nations[nations.ADM0_A3 == "BRA"].geometry.iloc[0]
        body = max(shapely.get_parts(br), key=lambda x: x.area)
        land, borders = mask(size), mask(size)
        paint(land, nations.geometry.values)
        paint(borders, nations.boundary.values)
        inland = mask(size)
        paint(inland, [br])
        rim = distance(255 - inland)
        shore = distance(land)
        ledge = np.exp(-shore / 32)
        sea = np.zeros_like(rgb)
        sea[:] = (5, 20, 37)
        lerp(sea, (9, 92, 114), ledge)
        lerp(sea, (109, 190, 184), np.exp(-shore / 3) * 0.83)
        for width in (9, 18, 33, 54, 83):
            lerp(sea, (81, 161, 166), np.maximum(0, 1 - np.abs(shore - width)) * 0.19)
        lerp(sea, (78, 150, 171), grid.astype("f") / 255 * 0.29)
        rgb_land = rgb * np.array([0.43, 0.49, 0.66], "f")
        lerp(rgb_land, (129, 164, 156), borders.astype("f") / 255 * 0.48)
        lerp(sea, rgb_land, land.astype("f") / 255)
        save("shelf", sea)
        del sea, rgb_land
        lerp(rgb, (248, 208, 126), np.exp(-rim / 6) * 0.55)
        save("brazil", rgb)
        # National insert. Densify its coast, independently sample the inner
        # field and keep only triangles whose centres lie in the polygon.
        outline = body.simplify(2).segmentize(5)
        poly = shapely.Polygon(outline.exterior)
        shapely.prepare(poly)
        edge = np.asarray(outline.exterior.coords)[:-1]
        px, py = np.meshgrid(np.arange(-2500, 2500, 6.0), np.arange(-2500, 2500, 6.0))
        inner = np.stack([px.ravel(), py.ravel()], 1)
        inner = inner[sample(rim, inner) > 1.4]
        point = np.vstack([edge, inner])
        tri = Delaunay(point).simplices.copy()
        tri = tri[shapely.contains_xy(poly, *point[tri].mean(1).T)]
        high = 83 + 31 * z * np.minimum(rim / 12, 1)
        verts = np.column_stack([point, sample(high, point)]).astype("f")
        np.savez(
            work / "insert.npz", vertices=verts, faces=tri, outline=verts[: len(edge)]
        )
        plan["stores"] = [
            record(r, high)
            for r in sorted(extra.values(), key=lambda r: -float(r["lat"]))
        ]
        plan["trio"] = {k: record(v, high) for k, v in trio.items()}
        # Low neighbouring plate and ocean swell.
        wave = cv2.resize(
            np.random.default_rng(71).normal(size=(480, 120)).astype("f"),
            size,
            interpolation=cv2.INTER_CUBIC,
        )
        height = np.where(land > 0, 16 + 13 * z, 1.05 * wave)
    step = 4 if local else 6
    np.save(
        work / (title + ".npy"),
        cv2.resize(height, (w // step, h // step), interpolation=cv2.INTER_AREA),
    )
    return plan


plan = {k: terrain(k == "detail") for k in ("detail", "brazil")}
(work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2))
