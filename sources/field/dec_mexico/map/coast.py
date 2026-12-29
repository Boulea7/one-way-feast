"""The 7027 city conflict. A regional diagram cannot use street-scale projection."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from sources.field.dec_recheck.audit import rows
from sources.field.dec_recheck.map.atlas import dpath
from sources.field.dec_stores.map.island import check_path
from tools.extra import deliver
from tools.verify import distance, expect

OUTPUT = HERE/"coast.json"
SOURCES = {
    "globe/ne_10m_land.zip": "e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc",
    "brazilmap/admin_1_states_provinces_lines.zip": "86acd56ce6c0e47f5fa79725591533b5766f26d6ed1437b086f2b8d4028fe456",
}
SCALE = .274  # SVG units per km. North up at the centre of the map.
IDS = ("m-da1edbf320eba", "m-39468b253349b", "m-86ed3e1a95e47")
PIN = "6f96f7e1325415493a3377e5a0769c68c6de0528806070ff01ee763869848841"


def control():
    places = {p["id"]: p for p in rows(ROOT/"data/revised/stops.csv") if p["id"] in IDS}
    a, b, c = (places[k] for k in IDS)
    expect((a["ref"], b["ref"], c["ref"]) == ("7027", "KAP", "027"), "Acapulco branch references")
    return a, b, c


def draw(archive):
    import pyogrio
    from pyproj import CRS
    from shapely import box
    from shapely.affinity import affine_transform
    a, b, c = control()
    # Azimuthal equidistant about the displaced pin. Distance from it is exact.
    crs = CRS.from_proj4(f"+proj=aeqd +lon_0={a['lon']} +lat_0={a['lat']} +R=6371008.8 +units=m")
    factor = SCALE / 1000
    project = [factor, 0, 0, -factor, 104, 56]
    layers = {}
    for layer, (name, digest) in zip(("land", "states"), SOURCES.items()):
        p = archive/name
        expect(sha256(p.read_bytes()).hexdigest() == digest, "Natural Earth source "+name)
        bounds = (-110, 12, -92, 25)
        seq = pyogrio.read_dataframe(p, bbox=bounds, columns=[]).clip(bounds).to_crs(crs).geometry
        shapes = (affine_transform(s, project).intersection(box(0, 0, 352, 232)) for s in seq)
        layers[layer] = "".join(sorted(dpath(s.simplify(.42)) for s in shapes))
    from pyproj import Transformer
    convert = Transformer.from_crs(4326, crs, always_xy=True)

    def xy(p):
        x, y = convert.transform(float(p["lon"]), float(p["lat"]))
        return [round(104+factor*x, 2), round(56-factor*y, 2)]

    return dict(ids=IDS, pins=[xy(a), xy(b)], km=round(distance(a, b), 2),
                mall=round(1000*distance(b, c), 2), bar=round(SCALE*200, 2), **layers)


def verify(encoded):
    data = json.loads(encoded)
    a, b, c = control()
    expect(tuple(data["ids"]) == IDS and data["km"] == round(distance(a, b), 2) and
           data["mall"] == round(1000*distance(b, c), 2), "7027 regional distances")
    expect(abs(math.dist(*data["pins"])/SCALE-data["km"]) < .05 and math.isclose(data["bar"], SCALE*200),
           "Regional scale")
    for kind in ("land", "states"):
        expect(data[kind], kind)
        check_path("region-"+kind, data[kind], (704, 464), 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Root of pinned Natural Earth downloads")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write and not args.archive:
        parser.error("Provide --archive to write the map")
    buf = (json.dumps(draw(args.archive), separators=(",", ":"))+"\n").encode() if args.archive else OUTPUT.read_bytes()
    verify(buf)
    if not args.write:
        expect(sha256(buf).hexdigest() == PIN, "Regional map changed")
    deliver(OUTPUT, buf, args.write)
    print("Mexico · 7027 wrong city and two already represented store IDs checked")
