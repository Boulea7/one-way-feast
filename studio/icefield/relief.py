"""Build a midnight survey print from cached, georeferenced 10 m rasters."""

import csv
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Geod, Transformer
from scipy import ndimage as nd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "studio/iceland"))
import itertools

from dem import NORTH, ORIGIN, SHAPE, WEST

Image.MAX_IMAGE_PIXELS = np.prod(SHAPE)
LEFT, TOP = -52.0, 29.0
STEP, NX, NY = 0.1, 1040, 580
LIFT = 5.4
TF = Transformer.from_crs(4326, 3057, always_xy=True)
SPHERE = Geod(a=6371008.8, f=0)
CROP = (round((LEFT - WEST) * 100), round((NORTH - TOP) * 100))
R = np.random.default_rng(27012)


def project(pts):
    return np.stack(TF.transform(*np.asarray(pts).T), axis=-1) / 1000 - ORIGIN


def grid(src, folder):
    x, y = CROP
    w, h = 10 * NX, 10 * NY

    def half(array):
        return np.mean(array.reshape(h // 2, 2, w // 2, 2), axis=(1, 3), dtype="f4")

    def mask(layer):
        with Image.open(src / (layer + ".png")) as img:
            assert img.size == SHAPE[::-1]
            return half(np.asarray(img.crop((x, y, x + w, y + h)))) / 255.0

    z = np.load(src / "dem.npy", mmap_mode="r")
    assert z.shape == SHAPE
    a = half(np.maximum(0.0, z[y : y + h, x : x + w]))
    land = mask("strandlina_flakar")
    water = mask("vatnafar_flakar") * land
    roads = mask("samgongur_linur")
    z = np.maximum(a, 0) * land
    hgt = nd.map_coordinates(
        nd.gaussian_filter(z, 1.55),
        np.mgrid[0 : NY + 1, 0 : NX + 1].astype("f4") * 5 - 0.5,
        order=1,
        mode="nearest",
    ) * (LIFT / 1000.0)
    # Chamfer the corners on cell boundaries. No georeferenced feature is warped.
    np.save(folder / "height.npy", hgt)
    coast = nd.distance_transform_edt(land < 0.5).astype("f4")
    near = nd.gaussian_filter(roads, 1.0)
    town = nd.uniform_filter(nd.uniform_filter(roads, 25), 27)
    town = np.clip(town * 8 - 0.2, 0, 1)
    noise = R.standard_normal(z.shape, dtype="f4")
    pigment = np.empty((*z.shape, 3), dtype="u1")
    light = np.empty_like(pigment)
    for line in range(0, len(z), 300):
        n = min(300, len(z) - line)
        start = max(0, line - 65)
        src_rows = slice(start, line + n + 65)
        buf = slice(line - start, line - start + n)
        target = slice(line, line + n)
        a, sea, lake, dist, ways, halo, towns, grain = (
            m[src_rows] for m in (z, 1 - land, water, coast, roads, near, town, noise)
        )
        smooth = nd.gaussian_filter(a, 0.77)
        dy, dx = np.gradient(smooth, 20 / LIFT)
        length = np.sqrt(1 + dx * dx + dy * dy)
        sun = (0.76 * dx + 0.49 * dy + 0.47) / length
        ridge = np.tanh(
            (smooth - nd.uniform_filter(smooth, 12)) * 0.145
            + (smooth - nd.uniform_filter(smooth, 59)) * 0.026
        )
        fine = nd.gaussian_filter(grain, 1.8)
        white = np.clip(
            (smooth - 176) / 120
            + 0.13
            + ridge * 0.50
            - (1 - 1 / length) * 1.06
            + fine * 0.33
            + grain * 0.035,
            0,
            1,
        )
        white = white * white * (3 - 2 * white)
        lightness = np.clip(0.65 + 0.59 * sun + 0.27 * ridge, 0.22, 1.32)
        contour = np.where(
            dist > 3, (np.maximum(0, np.cos(np.sqrt(dist + 2) * 3.55)) ** 10) * np.exp(-dist / 108), 0.0
        )
        shelf = np.exp(-dist / 27.0)
        surf = np.exp(-dist * 0.47)
        floe = nd.gaussian_filter(grain, (0.52, 2.5)) * 11
        ripple = np.maximum(0.0, floe - 2.7)
        roll = np.clip(smooth / 210.0, 0, 1)
        for c in range(3):
            rock = (42, 73, 84)[c] + (47, 42, 37)[c] * roll + ridge * (28, 30, 26)[c]
            ice = (156, 189, 209)[c] + sun * (43, 26, 13)[c]
            soil = (rock * (1 - white) + ice * white) * lightness
            soil += grain * 2.2 + fine * 6 + towns * (6, 3, 0)[c]
            soil += (ways * 0.74 + halo * 0.50) * (87, 88, 81)[c]
            inland = (9, 51, 64)[c] + (floe * 1.2)
            ocean = (
                (9, 35, 56)[c]
                + shelf * (3, 54, 64)[c]
                + surf * (42, 96, 89)[c]
                + floe
                + ripple * 7
                + contour * (14, 36, 38)[c]
            )
            tint = soil * (1 - sea - lake) + inland * lake + sea * ocean
            pigment[target, :, c] = np.clip(tint[buf], 0, 255)
            # Independent channels for street lights, coastal fluorescence and a roughness mask.
        lit = (
            (ways * 0.38 + halo * 0.32) * (0.43 + 0.55 * towns) * (0.75 + 0.25 * np.clip(grain, -1, 1))
        )
        light[target, :, 0] = np.clip(lit[buf] * 255, 0, 255)
        light[target, :, 1] = np.clip(
            (sea * (contour * 0.16 + surf * 0.33 + shelf * 0.11))[buf] * 255, 0, 255
        )
        light[target, :, 2] = np.clip((sea + lake)[buf] * 215 + 17, 0, 255)
    for layer, array in (("snow", pigment), ("night", light)):
        img = Image.fromarray(array)
        img.save(folder / (layer + ".png"), compress_level=3)
    print("Snowline, fjords and streetlights", pigment.shape, flush=True)
    return hgt, roads, town, land - water


def ground(hgt, xy):
    x, y = np.asarray(xy).T
    return nd.map_coordinates(hgt, [(TOP - y) / STEP, (x - LEFT) / STEP], order=1)


def routes(hgt):
    path = ROOT / "data/iceland-roads/routes.json"
    src = json.loads(path.read_bytes())
    selection = json.loads((ROOT / "data/iceland.json").read_bytes())
    with open(ROOT / "data/stores.csv", encoding="utf-8-sig") as fp:
        stores = {row["id"]: row for row in csv.DictReader(fp) if row["id"] in selection["nodes"]}
    names = "ABCDEFGH"
    assert "".join(names[selection["nodes"].index(i)] for i in selection["order"]) == "ADBHGECF"
    positions = {}
    for key, ident in zip(names, selection["nodes"]):
        ll = [float(stores[ident][k]) for k in ("lon", "lat")]
        assert np.allclose(ll, src["stops"][key]["store"], rtol=0, atol=1e-7)
        positions[key] = ll
    repeated = src["routes"]["strict"]["repeat_nodes"]
    ll = list(positions.values()) + repeated
    xy = project(ll)
    anchors = np.column_stack((xy, ground(hgt, xy)))
    paths = {}
    for route, order, beats in [
        ("globe", "ADBHGECF", [25, 61, 73, 85, 97, 109, 121, 157]),
        ("baseline", "FCEHGBDA", [193, 229, 241, 253, 265, 277, 289, 337]),
        ("strict", "ABDGHECF", [433, 481, 505, 529, 553, 577, 601, 649]),
    ]:
        legs = []
        if route != "globe":
            data = src["routes"][route]
            assert data["order"] == order
        for k, (a, b) in enumerate(itertools.pairwise(order)):
            if route == "globe":
                p, q = positions[a], positions[b]
                length = SPHERE.inv(*p, *q)[2] / 1000
                xy = project([p, *SPHERE.npts(*p, *q, 255), q])
                t = np.linspace(0, 1, len(xy))
                base = ground(hgt, xy)
                chord = np.interp(t, [0, 1], [base[0], base[-1]]) + 0.28
                arch = 4 * t * (1 - t)
                peak = max(0.098 * length, np.max(((base + 0.155 - chord)[1:-1]) / arch[1:-1]))
                z = chord + peak * arch
            else:
                leg = data["legs"][k]
                assert (leg["from"], leg["to"]) == (a, b)
                length = leg["mm"] / 1e6
                # Densification keeps all graph vertices, including sub-10 m roundabout edges.
                points = project(leg["xy"])
                seg = np.linalg.norm(np.diff(points, axis=0), axis=1)
                s = np.r_[0, np.cumsum(seg)]
                d = np.unique(np.r_[s, np.linspace(0, s[-1], 1 + int(s[-1] / 0.034))])
                xy = np.stack([np.interp(d, s, c) for c in points.T], axis=1)
                # Smooth at a constant physical spacing. Index-based filtering would
                # create near-vertical kinks at dense OSM nodes on a grade.
                regular = np.linspace(0.0, s[-1], int(s[-1] / 0.012) + 2)
                samples = np.stack([np.interp(regular, s, c) for c in points.T], axis=1)
                terrain = ground(hgt, samples)
                bed = nd.gaussian_filter1d(nd.maximum_filter1d(terrain, 5), 2.6)
                bed += 0.038 + 0.035 * np.clip((terrain - 0.4) / 0.8, 0, 1)
                z = np.interp(d, regular, bed)
            pts = np.column_stack((xy, z))
            legs.append({"pair": a + b, "km": length, "xyz": pts.round(7).tolist()})
        km = sum(leg["km"] for leg in legs)
        assert abs(km - (selection["distance_km"] if route == "globe" else data["mm"] / 1e6)) < 1e-8
        paths[route] = {"order": order, "beats": beats, "km": km, "legs": legs}
    assert abs(paths["strict"]["km"] - paths["baseline"]["km"] - 0.039158) < 1e-9
    return {
        "anchors": anchors.tolist(),
        "ids": selection["nodes"],
        "paths": paths,
        "source": sha256(path.read_bytes()).hexdigest(),
        "credit": src["attribution"],
    }


def villages(folder, hgt, roads, town, dry, plan):
    # Illustrative architecture sited along the actual IS 50V transport network.
    routepts = np.concatenate(
        [np.asarray(l["xyz"])[:, :2] for p in plan["paths"].values() for l in p["legs"]]
    )
    g = cKDTree(routepts)
    ii, jj = np.nonzero((roads > 0.22) & (town > 0.06) & (dry > 0.9))
    x, y = LEFT + 0.02 * (jj + 0.5), TOP - 0.02 * (ii + 0.5)
    idx = R.permutation(len(x))[:65000]
    x, y = x[idx], y[idx]
    intensity = town[ii[idx], jj[idx]]
    cand = np.stack((x, y), axis=1)
    separation = g.query(cand)[0]
    ok = (separation > 0.10) & (R.random(len(idx)) < 0.075 + 0.30 * intensity)
    cand = cand[ok]
    blocked = set()
    hamlets = []
    for x, y in cand:
        cell = (round(x * 6), round(y * 6))
        if cell in blocked or abs(x) > 49 or abs(y) > 26:
            continue
        blocked.add(cell)
        hamlets.append((x, y))
    h = np.array(hamlets)
    np.save(folder / "villages.npy", np.column_stack((h, ground(hgt, h))).astype("f4"))
    emit = np.stack((LEFT + 0.02 * (jj + 0.5), TOP - 0.02 * (ii + 0.5)), axis=1)
    lamps = emit[R.choice(len(emit), size=min(14000, len(emit)), replace=False)]
    lamps = lamps[(abs(lamps[:, 0]) < 48) & (abs(lamps[:, 1]) < 26)]
    np.save(folder / "lanterns.npy", np.column_stack((lamps, ground(hgt, lamps))).astype("f4"))
    print("Villages", len(h), "Road lights", len(lamps))


if __name__ == "__main__":
    src, folder = map(Path, sys.argv[1:3])
    folder.mkdir(exist_ok=True, parents=True)
    hgt, roads, town, dry = grid(src, folder)
    plan = routes(hgt)
    villages(folder, hgt, roads, town, dry, plan)
    plan.update(left=LEFT, top=TOP, nx=NX, ny=NY, step=STEP, lift=LIFT)
    (folder / "survey.json").write_text(json.dumps(plan, separators=(",", ":")))
