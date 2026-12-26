"""Use all 8! permutations to check an exact, small instance independently."""
import argparse
import csv
from itertools import permutations, pairwise
import json
import math
from pathlib import Path


def km(a, b):
    x, y = map(math.radians, (float(a["lat"]),float(b["lat"])))
    z = math.radians(float(a["lon"])-float(b["lon"]))
    d = math.sin((x-y)/2)**2 + math.cos(x)*math.cos(y)*math.sin(z/2)**2
    return 12742.0176*math.asin(math.sqrt(min(d,1)))


def solve(folder):
    with (folder/"stores.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["brand"]=="kfc" and r["country"]=="IS"]
    if len(rows) != 8:
        raise ValueError("Review Iceland locations before regenerating the eight-stop case.")
    rows.sort(key=lambda r:r["id"])
    ids = [r["id"] for r in rows]
    mat = [[km(r,t) for t in rows] for r in rows]
    best = (math.inf, ())
    lengths = []
    for path in permutations(range(8)):
        length = math.fsum(mat[i][j] for i,j in pairwise(path))
        best = min(best, (length,path))
        lengths.append(length)
    lengths.sort()
    result = {"nodes":ids, "order":[ids[i] for i in best[1]], "distance_km":best[0],
              "runner_up_km":next(x for x in lengths if x > best[0]+1e-8),
              "optimal_orders":sum(abs(x-best[0]) < 1e-8 for x in lengths),
              "permutations":len(lengths), "max_km":lengths[-1],
              "median_km":(lengths[20159]+lengths[20160])/2}
    (folder/"iceland.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder",type=Path,default=Path("data"))
    solve(ap.parse_args().folder)
