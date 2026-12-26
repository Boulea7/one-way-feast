"""Independently check every stop, leg, total, certificate and source link."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
R = 6371.0088


def expect(condition, msg):
    if not condition:
        raise ValueError(msg)


def rows(path):
    op = gzip.open if path.suffix==".gz" else open
    with op(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def distance(p, q):
    a, b = math.radians(float(p["lat"])), math.radians(float(q["lat"]))
    c = math.radians(float(q["lon"]) - float(p["lon"]))
    h = math.sin((b-a)/2)**2 + math.cos(a)*math.cos(b)*math.sin(c/2)**2
    return (2*R)*math.atan2(math.sqrt(min(1,h)), math.sqrt(max(0,1-h)))


def geometry(points):
    """Screen minor arcs for interior crossings and overlaps within angular tolerance."""
    phi, lam = np.radians([(float(x["lat"]), float(x["lon"])) for x in points]).T
    xyz = np.column_stack([np.cos(phi) * np.cos(lam), np.cos(phi) * np.sin(lam), np.sin(phi)])
    a, b = xyz[:-1], xyz[1:]
    chord = np.linalg.norm(b - a, axis=1)
    valid = chord > 1e-12
    idx = np.flatnonzero(valid)
    a, b, chord = a[valid], b[valid], chord[valid]
    if not len(a):
        return {"nonzero_legs": 0, "crossing_pairs": 0, "overlap_pairs": 0}
    expect(chord.max() < 2**.5, "Split arcs over 90 degrees before using this diagnostic")
    centers = a + b
    centers /= np.linalg.norm(centers, axis=1)[:, None]
    tree = cKDTree(centers)
    # Taking the difference first avoids cancellation in the cross product on short legs.
    normals = np.cross(a, b - a)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    cross, overlap = [], []
    eps = 2e-10

    def dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    # A candidate intersection of minor arcs must be within both midpoint caps.
    # Each larger cap needs only a query with twice its angular radius.
    for start in range(0, len(a), 2048):
        ids = np.arange(start, min(start + 2048, len(a)))
        near = tree.query_ball_point(centers[ids], chord[ids] + eps)
        i = np.repeat(ids, [len(x) for x in near])
        j = np.concatenate(near)
        keep = (chord[j] < chord[i]) | ((chord[j] == chord[i]) & (j < i))
        i, j = i[keep], j[keep]
        if not len(i):
            continue
        sides = np.stack([dot(normals[i], a[j]), dot(normals[i], b[j]),
                          dot(normals[j], a[i]), dot(normals[j], b[i])])
        outer = ((sides[0] * sides[1] < 0) & (sides[2] * sides[3] < 0)
                 & (np.min(abs(sides), axis=0) > eps) & (abs(j - i) > 1))
        for ii, jj in zip(i[outer], j[outer]):
            cross.append([int(idx[ii]) + 1, int(idx[jj]) + 1])

        # Project the shorter arc onto the longer one's great circle. Extending a
        # centimetre-long leg's plane over kilometres magnifies coordinate noise.
        aligned = np.max(abs(sides[:2]), axis=0) < eps
        i, j = i[aligned], j[aligned]
        if not len(i):
            continue
        tangent = np.cross(normals[i], centers[i])
        x = np.arctan2(dot(a[j], tangent), dot(a[j], centers[i]))
        y = np.arctan2(dot(b[j], tangent), dot(b[j], centers[i]))
        radius = np.arcsin(chord[i] / 2)
        left = np.maximum(-radius, np.minimum(x, y))
        right = np.minimum(radius, np.maximum(x, y))
        shared = right - left > eps
        for ii, jj in zip(i[shared], j[shared]):
            overlap.append([int(idx[ii]) + 1, int(idx[jj]) + 1])
    return {"nonzero_legs": len(a), "crossing_pairs": len(cross), "overlap_pairs": len(overlap),
            "crossings_first": cross[:10], "overlaps_first": overlap[:10], "tolerance_rad": eps}


def verify_route(folder, stores, brand, replay=True):
    path = folder / f"routes/{brand}.csv"
    route = list(rows(path))
    keys = [r["id"] for r in route]
    expected = {s for s in stores if brand=="both" or stores[s]["brand"]==brand}
    expect(len(keys)==len(expected)==len(set(keys)) and set(keys)==expected, "Stops differ from selection")
    points = [stores[s] for s in keys]
    expect(keys[0]!=keys[-1] or len(keys)==1, "Route closes")
    edges = {tuple(sorted((a,b))) for a,b in zip(keys,keys[1:])}
    expect(len(edges)==len(keys)-1, "Repeated pair")
    legs = [0.]
    total = err = 0.
    for i, row in enumerate(route):
        expect(int(row["seq"])==i+1, "Sequence broken")
        if i:
            legs.append(distance(points[i-1],points[i]))
        total += legs[i]
        e1,e2 = abs(float(row["leg_km"])-legs[i]),abs(float(row["total_km"])-total)
        expect(e1<1e-6 and e2<1e-5, f"Distance mismatch in {brand} at row {i+1}")
        err = max(err,e1)
    length = math.fsum(legs)
    bound_path = folder / f"bounds/{brand}.json"
    certificate = json.loads(bound_path.read_text())
    expect(certificate["n"]==len(keys) and certificate["brand"]==brand,"Wrong certificate")
    expect(hashlib.sha256((folder/"stores.csv").read_bytes()).hexdigest()==certificate["input_sha256"],
           "Stale certificate")
    if replay:
        subprocess.run([sys.executable, str(ROOT/"solver/bound/bound.py"), "--input", str(folder/"stores.csv"),
                        "--brand",brand,"--verify",str(bound_path)],check=True)
    lower = certificate["lower_cm"]/1e5
    expect(0<lower<=length and abs(lower-certificate["lower_km"])<1e-8,"Bounds inconsistent")
    top = sorted(range(1,len(legs)),key=legs.__getitem__,reverse=True)[:20]
    scope = Counter(x["country"] for x in points)
    return dict(stops=len(keys),distinct_stops=len(set(keys)),distinct_pairs=len(edges),areas=len(scope),
                first=keys[0],last=keys[-1],distance_km=length,lower_km=lower,
                gap_ceiling_pct=math.ceil(1e4*(length/lower-1))/100,
                max_saving_km=math.ceil((length-lower)*100)/100,
                co_located=sum(x==0 for x in legs[1:]),median_km=statistics.median(legs[1:]),
                max_leg_error_km=err,over_1000_km=sum(x>1000 for x in legs),
                further_than_1000_km=math.fsum(x for x in legs if x>1000),
                top_legs=[dict(seq=i+1,origin=keys[i-1],destination=keys[i],km=legs[i]) for i in top],
                geometry=geometry(points),route_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def verify_selection(folder, stores):
    info = json.loads((folder/"selection.json").read_text())
    raw = folder/"inputs/world.csv.gz"
    manifest = json.loads((folder/"inputs/snapshot.json").read_text())
    expect(hashlib.sha256(raw.read_bytes()).hexdigest()==manifest["archive_sha256"],"Snapshot digest changed")
    keys = set()
    for r in rows(raw):
        key = r["source"], r["source_id"]
        expect(key not in keys, "Repeated candidate key")
        keys.add(key)
    expect(len(keys)==sum(info["input"].values())==sum(manifest["rows"].values()),"Input total mismatch")
    review = {r["id"] for r in rows(folder/"review.csv.gz")}
    expect(not (set(stores)&review) and len(review)==info["review_clusters"],"Invalid review ledger")
    counts, anchors, sources, outcomes = Counter(),Counter(),{},Counter()
    for r in rows(folder/"lineage.csv.gz"):
        keys.remove((r["source"],r["source_id"]))
        outcomes[r["disposition"]]+=1
        k = r["id"]
        if r["disposition"] in ("anchor","linked"):
            expect(k in stores,"Selected ID missing")
            counts[k]+=1
            sources.setdefault(k,set()).add(r["source"])
            anchors[k]+=int(r["disposition"]=="anchor")
        elif k:
            expect(k in review,"Missing review cluster")
    expect(not keys and outcomes==info["decisions"],"Unreconciled candidates")
    for key,r in stores.items():
        expect(counts[key]==int(r["evidence"]) and anchors[key]==1 and
               set(r["sources"].split("|"))==sources[key],"Inconsistent lineage")
        expect(-90<=float(r["lat"])<=90 and -180<=float(r["lon"])<=180,"Bad coordinate")
    markets = list(rows(folder/"markets.csv"))
    for b in ("mcd","kfc"):
        expect(sum(int(r["snapshot"]) for r in markets if r["brand"]==b)==info["geocoded"][b]
               ==sum(r["brand"]==b for r in stores.values()),"Market counts inconsistent")
    return info


def run(folder, write, replay):
    raw = list(rows(folder/"stores.csv"))
    stores = {x["id"]:x for x in raw}
    expect(len(stores)==len(raw) and len(stores)>1,"Invalid store table")
    info = verify_selection(folder,stores)
    results = {brand:verify_route(folder,stores,brand,replay) for brand in ("mcd","kfc","both")}
    summary = dict(snapshot="2026-12-19",radius_km=R,areas=info["areas"],routes=results,
                   stores_sha256=hashlib.sha256((folder/"stores.csv").read_bytes()).hexdigest())
    path = folder/"summary.json"
    if write:
        path.write_text(json.dumps(summary,indent=2)+"\n")
    else:
        previous = json.loads(path.read_text())
        expect(previous["stores_sha256"]==summary["stores_sha256"],"Summary is stale")
        for b,v in results.items():
            for k,value in v.items():
                old = previous["routes"][b][k]
                if isinstance(value,float):
                    expect(abs(old-value)<1e-6,"Inconsistent "+k)
                elif k=="top_legs":
                    expect([(x["seq"],x["origin"],x["destination"]) for x in old]==
                           [(x["seq"],x["origin"],x["destination"]) for x in value],"Long legs changed")
                    expect(len(value)==len(old) and all(abs(x["km"]-y["km"])<1e-6 for x,y in zip(value,old)),
                           "Long leg distances changed")
                else:
                    expect(value==old,"Inconsistent "+k)
    for brand,r in results.items():
        print(brand,r["stops"],"stops",r["first"],"to",r["last"],r["lower_km"],"<=",r["distance_km"],
              "gap <=",r["gap_ceiling_pct"],"%",r["geometry"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder",type=Path,default=ROOT/"data")
    cli.add_argument("--write",action="store_true")
    cli.add_argument("--skip-replay",action="store_true",help="Skip C++ bound replay, for a quick local check")
    args = cli.parse_args()
    run(args.folder,args.write,not args.skip_replay)
