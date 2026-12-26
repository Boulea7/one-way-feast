"""Project the Iceland proof, relief model and original glass chimes into an offline atlas sheet."""
import argparse
import base64
import csv
import gzip
from itertools import pairwise
import json
import math
from pathlib import Path
import sys
import zlib

import numpy as np
from PIL import Image
from pyproj import Geod, Transformer
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio" / "score"))
sys.path.insert(0, str(ROOT))
from solver.iceland.roads import mm

GEOD = Geod(a=6371008.8, f=0)
CRS = Transformer.from_crs(4326, 3057, always_xy=True)
STUDY = ROOT / 'data/iceland-roads'
W, H = 104000, 58000
NAME = "ABCDEFGH"


def project(q):
    x, y = CRS.transform(*q)
    return [round(x-313000, 2), round(426000-y, 2)]


def projected(line):
    return [project(q) for q in line]


def sphere(stops, solution):
    order = "".join(NAME[solution["nodes"].index(k)] for k in solution["order"])
    legs = []
    for a, b in pairwise(order):
        p, q = stops[a]["store"], stops[b]["store"]
        length = GEOD.inv(*p, *q)[2]
        samples = max(2, math.ceil(length/150))
        legs.append(dict(pair=a+b, mm=round(length*1000), xy=projected(
            [p, *GEOD.npts(*p, *q, samples-1), q])))
    return dict(order=order, mm=round(solution["distance_km"]*1e6), legs=legs,
                overlap=0, repeats=[], edges=7, vertices=8)


def roads(source):
    legs = []
    for r in source["legs"]:
        assert sum(mm(p, q) for p, q in pairwise(r["xy"])) == r["mm"]
        legs.append(dict(pair=r["from"]+r["to"], mm=r["mm"], xy=projected(r["xy"])))
    assert sum(leg["mm"] for leg in legs) == source["mm"]
    return dict(order=source["order"], mm=source["mm"], legs=legs, overlap=source["repeat_mm"],
                repeats=projected(source["repeat_nodes"]), edges=source["edges"], vertices=source["unique_nodes"])


def closeups(d, cases, stops):
    focus = d["focus"]
    ring = projected(focus["ring"])
    studs = projected(focus["repeated"]["xy"])
    pts = cases["strict"]["repeats"]
    ports = {k: projected(b["xy"]) for k, b in d["bridges"].items()}
    old, new = [projected(focus[k]["xy"]) for k in ("original", "bypass")]
    assert old[0] == new[0] and old[-1] == new[-1]
    assert all(pt in old and pt not in new for pt in studs)
    # Half-widths of the local street survey. Preserve all vertices in the
    # centre and both ends of any segment crossing a bounding box.
    scope = [(k, p, 320) for k, p in zip(("j1", "j2"), pts)]
    scope += [(k, stops[k]["near"], 350) for k in ports]
    scope += [("loop", studs[1], 340)]
    clips = {k: [] for k, *_ in scope}
    raw = json.loads(gzip.decompress((STUDY/'osm.json.gz').read_bytes()))
    for way, _, coords, tags in raw["roads"]:
        line = projected(coords)
        kind = tags["highway"]
        access = next((tags[k] for k in ("motorcar", "motor_vehicle", "vehicle", "access") if k in tags), "yes")
        if access not in {"yes", "permissive", "customers", "destination", "designated"}:
            continue
        if tags.get("area") == "yes" or tags.get("service") in {"driveway", "bus", "emergency_access", "drive-through"}:
            continue
        weight = 2 if kind in ("motorway", "trunk", "primary", "secondary") else 0 if kind == "service" else 1
        minx, miny = map(min, zip(*line))
        maxx, maxy = map(max, zip(*line))
        for key, (x, y), half in scope:
            if (x-half > maxx or x+half < minx or y-half > maxy or y+half < miny or
                    (weight == 0 and key not in ports)):
                continue
            path = []
            for left, right in pairwise(line):
                if (x-half > max(left[0], right[0]) or x+half < min(left[0], right[0]) or
                        y-half > max(left[1], right[1]) or y+half < min(left[1], right[1])):
                    if path:
                        clips[key].append([weight, path])
                        path = []
                else:
                    if not path:
                        path.append(left)
                    path.append(right)
            if path:
                clips[key].append([weight, path])
    assert all(clips.values())
    return dict(ring=ring, studs=studs, old=old, new=new, clips=clips, ports=ports)


def chimes():
    import ice_score
    import synth
    notes = {}
    samples = []
    for i, name in enumerate(NAME):
        note = ice_score.NOTES[name]
        notes[name] = ice_score.transpose(note, 1)
        synth.key(2*i, notes[name], .32, .71, 0, "glass")
        p = 2*i*synth.RATE
        sig = synth.dry[0, p:p+72000].astype("f8")
        y = resample_poly(sig, 1, 2)
        y[-720:] *= np.linspace(1, 0, 720)
        samples.append(y)
    pcm = np.array(samples)
    pcm = np.rint(pcm / np.abs(pcm).max()*9600).astype("<i2")
    return notes, pcm.tobytes(), {
        k: [round(ice_score.field(frame)-ice_score.field(frames[0]), 4) for frame in frames]
        for k, (order, frames) in ice_score.CUES.items()
    }


def landscape(art, out):
    # The height source is saved in kilometres after vertical exaggeration.
    snow = art/"icefield"
    relief = np.load(snow/"height.npy", mmap_mode="r")[::2, ::2] / .0054
    h = round(float(relief.max()), 1)
    mesh = np.rint(relief*255/h).clip(0, 255).astype("uint8")
    assert mesh.shape == (291, 521)
    size = (2600, 1450)
    with Image.open(snow/"snow.png") as f:
        rgb = np.asarray(f.resize(size, Image.Resampling.LANCZOS), dtype="f4")
    with Image.open(snow/"night.png") as f:
        lights = np.asarray(f.resize(size, Image.Resampling.LANCZOS), dtype="f4") / 255
    # The film uses separate emissive and colour textures. Combine both on
    # the web so that the 2D fallback still shows the fjords and roads.
    rgb *= np.array([.79, .87, .96], dtype="f4")
    rgb += lights[:, :, :1]*np.array([108, 85, 53], dtype="f4")
    rgb += lights[:, :, 1:2]*np.array([28, 94, 119], dtype="f4")
    tex = Image.fromarray(np.rint(np.clip(rgb, 0, 255)).astype('uint8'))
    tex.save(out/"roads.webp", quality=90, method=5)
    return dict(cols=mesh.shape[1], rows=mesh.shape[0], hmax=h, w=W, h=H,
                mesh=base64.b64encode(zlib.compress(mesh.tobytes(), 9)).decode())


def build(art, out):
    out.mkdir(parents=True, exist_ok=True)
    d = json.loads((STUDY/'routes.json').read_bytes())
    answer = json.loads((ROOT/'data/iceland.json').read_bytes())
    raw = d['stops']
    cases = {"sphere": sphere(raw, answer), **{k: roads(r) for k, r in d["routes"].items()}}
    notes, bells, beats = chimes()
    with (ROOT/'data/stores.csv').open() as f:
        stores = {p["id"]: p for p in csv.DictReader(f) if p["country"] == "IS" and p["brand"] == "kfc"}
    assert set(stores) == set(answer["nodes"])
    stops = {}
    for l, key in zip(NAME, answer['nodes'], strict=True):
        q = stores[key]
        assert [float(q[k]) for k in ("lon", "lat")] == raw[l]["store"]
        stops[l] = dict(id=key, pitch=notes[l], name=q['address'] or q['city'], city=q["city"],
                        store=project(raw[l]['store']), street=project(raw[l]['street']),
                        near=project(raw[l]["near"]), streetMM=raw[l]["street_mm"], nearMM=raw[l]["near_mm"])
    for name, case in cases.items():
        key = dict(sphere='store', near='near').get(name, 'street')
        assert set(case["order"]) == set(stops)
        for (a, b), leg in zip(pairwise(case["order"]), case["legs"], strict=True):
            assert leg["pair"] == a+b
            assert leg["xy"][0] == stops[a][key] and leg["xy"][-1] == stops[b][key]
            assert all(0 < x < W and 0 < y < H for x, y in leg["xy"])
        case["beats"] = beats.get(name, beats["baseline"])
    info = dict(stops=stops, cases=cases, focus=closeups(d, cases, stops), attribution=d['attribution'],
                time=d["roads_utc"], grid=landscape(art, out))
    (out/"roads.json").write_text(json.dumps(info, separators=(",", ":"), ensure_ascii=False)+"\n")
    (out/"bells.pcm").write_bytes(bells)
    print("Validated", [(k, r["mm"]) for k, r in cases.items()])
    print("Street excerpts:", {k: len(r) for k, r in info["focus"]["clips"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("art", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"web/src/land")
    args = parser.parse_args()
    build(args.art, args.output)
