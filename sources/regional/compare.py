"""Compare two independent snapshots. Publish aggregate diagnostics only."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

if __package__:
    from .directory import FILES, HERE, WARNINGS, basename
else:
    from directory import FILES, HERE, WARNINGS, basename

RADIUS = 6371008.8
ROOT = HERE.parents[1]


def points(rows):
    return np.array([(float(r["lat"]), float(r["lon"])) for r in rows]).reshape(-1, 2)


def xyz(points):
    lat, lon = np.radians(points).T
    return RADIUS * np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


def metres(chord):
    return 2 * RADIUS * np.arcsin(np.clip(chord / (2 * RADIUS), 0, 1))


def nearest(original, coarse):
    if not len(original):
        return {}
    distances, _ = cKDTree(xyz(original)).query(xyz(coarse), workers=1)
    d = metres(distances)
    return dict(median_m=round(np.median(d)), over_1200_m=int((d > 1200).sum()),
                over_10_km=int((d > 10000).sum()), over_50_km=int((d > 50000).sum()))


def unique(rows, key):
    index = defaultdict(list)
    for i, r in enumerate(rows):
        label = key(r)
        if label and len(label) >= 2:
            index[label].append(i)
    return {k: v[0] for k, v in index.items() if len(v) == 1}


def pairs(left, right):
    # Text matches alone select the sample. Distance must not condition its membership.
    common = sorted(left.keys() & right.keys())
    return [left[k] for k in common], [right[k] for k in common]


def hypotheses(original):
    grid = original * 100
    # Tolerate binary floating-point error at exact grid lines; round ties away from zero.
    return {"rounded": np.sign(grid) * np.floor(np.abs(grid) + 0.5 + 1e-9),
            "truncated": np.sign(grid) * np.floor(np.abs(grid) + 1e-9)}


def calibration(original, coarse):
    if not len(original):
        return {"pairs": 0}
    d = metres(np.linalg.norm(xyz(original) - xyz(coarse), axis=1))
    result = dict(pairs=len(d), median_m=round(np.median(d)), max_m=round(max(d)), over_1200_m=int((d > 1200).sum()))
    for key, projected in hypotheses(original).items():
        result[key] = int(np.all(projected == np.rint(coarse * 100), axis=1).sum())
    return result


def branch(row):
    name = unicodedata.normalize("NFKC", row["name"]).upper()
    return re.sub(r"[\W_]+|车速取餐点|肯德基|KFC|餐厅|店", "", name)


def china_diagnostics(original, candidates):
    # Only the reference points move, only in memory, to test competing grid hypotheses.
    from coord_convert.transform import wgs2bd, wgs2gcj

    i, j = pairs(unique(original, branch), unique(candidates, branch))
    coarse = points(candidates)
    cells = {tuple(pair) for pair in np.rint(coarse * 100)}
    scenarios = {}
    for label, convert in [("unchanged", None), ("gcj02", wgs2gcj), ("bd09", wgs2bd)]:
        coords = points(original)
        if convert:
            coords = np.array([convert(lon, lat)[::-1] for lat, lon in coords]).reshape(-1, 2)
        hits = {name: sum(tuple(p) in cells for p in pts) for name, pts in hypotheses(coords).items()}
        scenarios[label] = dict(unique_name_pairs=calibration(coords[i], coarse[j]), grid_hits=hits,
                                nearest_ref=nearest(coords, coarse))
    return dict(reference_rows=len(original), restaurant_name_rows=len(candidates), scenarios=scenarios)


def compare(stores, folder=HERE):
    baseline = defaultdict(list)
    with stores.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            baseline[row["brand"], row["country"]].append(row)
    market_stats, ref_stats = [], []
    for brand in FILES:
        groups = defaultdict(list)
        with gzip.open(folder / (basename(brand) + ".gz"), "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                r["lat"], r["lon"] = json.loads(r["coordinates"])
                groups[r["country_code"]].append(r)
        for cc, rows in sorted(groups.items()):
            ref = baseline[brand, cc]
            if len(rows) < 20 or len(ref) < 20:
                continue
            primary, coarse = points(ref), points(rows)
            market = dict(brand=brand, country=cc, free_rows=len(rows), reference_rows=len(ref),
                          **nearest(primary, coarse))
            clean = [r for r in rows if not any(p.search(r["name"]) for p in WARNINGS.values())]
            if 20 <= len(clean) < len(rows):
                market["without_name_warnings"] = dict(rows=len(clean), **nearest(primary, points(clean)))
            market_stats.append(market)
            i, j = pairs(unique(ref, lambda r: r.get("ref")), unique(rows, lambda r: r["id"].removeprefix(cc + ":")))
            if len(i) >= 20:
                ref_stats.append(dict(brand=brand, country=cc, **calibration(primary[i], coarse[j])))
    with (folder / "cn-kfc.csv").open(encoding="utf-8", newline="") as f:
        named = [r for r in csv.DictReader(f) if r["decision"] == "restaurant_name"]
    return dict(reference_sha256=hashlib.sha256(stores.read_bytes()).hexdigest(),
                directory_sha256=hashlib.sha256((folder / "cn-kfc.csv").read_bytes()).hexdigest(),
                cn_kfc=china_diagnostics(baseline["kfc", "CN"], named),
                same_ref=ref_stats, same_country_nearest=market_stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stores", type=Path, default=ROOT / "data/stores.csv")
    p.add_argument("--output", type=Path, default=HERE / "comparison.json")
    args = p.parse_args()
    args.output.write_text(json.dumps(compare(args.stores), indent=2, sort_keys=True) + "\n", encoding="utf-8")
