"""Fit a continuous crane shot to the eight glass notes and the Icelandic route."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from pyproj import Geod, Transformer
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates

from dem import NORTH, ORIGIN, WEST
from terrain import STEP

FPS, NFRAMES = 24, 240
PIN = .48
LENS = 68.0
GLOBE = Geod(a=6371008.8, f=0)
TRANSFORM = Transformer.from_crs(4326, 3057, always_xy=True)
# seconds, look-at x/y/z, field width at focus, tilt above horizon, heading
DOLLY = np.array([
    [-.75, 28, -6.0, 1.4, 72, 30, -10],
    [0, 21.6, -2, 1.3, 58, 34, -16],
    [1.2, 6.3, 9.1, .95, 39, 36, -23],
    [2.4, -1.0, 10.0, .7, 26, 40, -20],
    [3.65, -3.7, 9.7, .7, 21, 42, -14],
    [4.9, -5.0, 8.2, .7, 23, 45, -9],
    [5.7, -7.5, 6.8, .7, 29, 48, -6],
    [6.4, -13.6, 5.3, .8, 49, 53, -3.5],
    [7.1, -16, 3.3, .9, 77, 59, -1.5],
    [8.8, -2.4, 2.5, .9, 102, 72, -5],
    [10.1, -.6, 2.4, .9, 106, 76, -7],
    [11.5, .1, 2.5, .9, 107, 78, -8],
])


def rig(frame, pose, bounds):
    x, y, z, width, tilt, az = pose
    d = width * LENS / 36
    a = np.deg2rad(az)
    b = np.deg2rad(90 - tilt)
    u = np.array([np.cos(a), np.sin(a), 0])
    v = np.array([-np.sin(a)*np.cos(b), np.cos(a)*np.cos(b), np.sin(b)])
    w = np.cross(u, v)
    eye = [x, y, z] + d*w
    # Keep every corner ray over the surveyed surface, even at the low opening.
    for i in (-.5, .5):
        for j in (-9/32, 9/32):
            ray = -w*d + width*(u*i + v*j)
            hit = eye - ray * (eye[2] / ray[2])
            left, bottom, right, top = bounds
            if not left < hit[0] < right or not bottom < hit[1] < top:
                raise ValueError(f"Map boundary in frame {frame}, {hit}")
    return dict(eye=eye.tolist(), rotation=[b, 0, a], width=width, focus=d)


def plan(folder, data):
    height = np.load(folder / "surface.npy")
    ny, nx = height.shape
    bounds = [WEST, NORTH - ny*STEP, WEST + nx*STEP, NORTH]

    def sample(x, y):
        indices = [(NORTH - y) / STEP - .5, (x - WEST) / STEP - .5]
        return map_coordinates(height, indices, order=1).astype(float)

    with (data / "stores.csv").open(encoding="utf-8-sig") as stream:
        stores = {row["id"]: row for row in csv.DictReader(stream)
                  if row["country"] == "IS" and row["brand"] == "kfc"}
    selection = json.loads((data / "iceland.json").read_text())
    ids = selection["order"]
    assert len(ids) == 8 and set(ids) == set(stores)
    geo = np.array([[float(stores[i][k]) for k in ("lon", "lat")] for i in ids])
    stops, legs = [], []
    for i, (a, b) in enumerate(zip(geo, geo[1:])):
        coords = np.array([a, *GLOBE.npts(*a, *b, 255), b])
        x, y = (np.array(TRANSFORM.transform(*coords.T)).T / 1000 - ORIGIN).T
        ground = sample(x, y)
        length = GLOBE.inv(*a, *b)[2] / 1000
        t = np.linspace(0, 1, len(x))
        chord = np.interp(t, [0, 1], [ground[0], ground[-1]]) + PIN
        arch = 4*t*(1-t)
        rise = max(.073 * length, np.max((ground + .29 - chord)[1:-1] / arch[1:-1]))
        points = np.column_stack((x, y, chord + arch * rise))
        assert np.min(points[:, 2] - ground) >= .2899
        print(f"Leg {i+1}: {length:.4f} km, illustrated lift {rise:.2f}")
        legs.append(dict(length_km=length, points=points.tolist()))
        if i == 0:
            stops.append(points[0].tolist())
        stops.append(points[-1].tolist())
    length = sum(leg["length_km"] for leg in legs)
    assert abs(length - selection["distance_km"]) < 1e-8
    stations = [dict(id=key, city=stores[key]["city"], point=p, frame=i*FPS+1)
                for i, (key, p) in enumerate(zip(ids, stops))]
    path = CubicSpline(DOLLY[:, 0], DOLLY[:, 1:], axis=0)
    frames = [rig(f, path((f-1)/FPS), bounds) for f in range(1, NFRAMES+1)]
    settings = {
        "lens": LENS, "fps": FPS, "pin": PIN, "bounds": bounds, "km": length,
        "stores": stations, "legs": legs, "camera": frames,
        "hashes": {p.name: sha256(p.read_bytes()).hexdigest() for p in (
            data / "stores.csv", data / "iceland.json", folder / "atlas.png", folder / "surface.npy"
        )},
    }
    (folder / "plan.json").write_text(json.dumps(settings, ensure_ascii=False))


if __name__ == "__main__":
    plan(Path(sys.argv[1]), Path("data"))
