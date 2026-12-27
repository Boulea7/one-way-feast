"""Offline review of South American KFC records from the 66,415-stop edition."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path

from pyproj import Transformer
from shapely import Point, from_wkt, transform

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
CHECKED = "2026-12-27"
FIELDS = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km reason secondary_url osm_urls boundary_m nearest_address "
          "precision review_date").split()

CASES = [
    ('k-90db0d48a01e1', 'San Cristóbal', 'Sambil San Cristóbal', 'Feria · FC-10',
     'https://www.sambil.com/san-cristobal/tiendas/kfc', 704405825,
     '同组 FSQ 列 Centro Sambil，另一个落在同一商场的候选 k-6c9f4adb4ec18 不重计。'),
    ('k-99a93c744f92d', 'Adrogué', 'Boulevard Shopping', 'Planta Alta · 223-224-253',
     'https://boulevardshopping.com.ar/', 181157280,
     '原地址在 Hipólito Yrigoyen 大道，两条来源同组，仅取一个点。'),
    ('k-358948fa87d12', 'San Lorenzo', 'Pinedo Shopping', 'Local 7',
     'https://pinedo.com.py/gastronomia-locales/kfc/', 116398657,
     '原点在同名商业用地外约 0.2 米，距商场建筑约 2 米。同名候选 k-a5f0d65116e02 在场外，另一个同街候选 k-b06642fc5899f 距建筑约 27 米，均未重计。'),
    ('k-e291b976172aa', 'Montevideo', 'Nuevocentro Shopping', 'Nivel 2',
     'https://nuevocentroshopping.com.uy/locales/kfc/', 243502545,
     '原始记录缺街名，点在商场范围内，官网确认楼层。'),
    ('k-40eec375cc408', 'Montevideo', 'Punta Carretas Shopping', 'Nivel 3 · Plaza de Comidas',
     'https://www.puntacarretas.com.uy/tiendas/gastronomia/kentucky-fried-chicken/', 81796454,
     '原始记录缺街名，点在商场范围内，官网确认美食区。'),
    ('k-b788ddc6ebf0c', 'Godoy Cruz', 'Palmares Open Mall', '',
     'https://www.elsol.com.ar/empresas/kfc-llega-a-palmares-open-mall/', 160429386,
     '原记录给出商场名。找到开店报道和外送菜单，暂未核到商场官方店页。'),
]


def rows(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def distance(a, b):
    x, y, z = map(math.radians, [float(a["lat"]), float(b["lat"]), float(a["lon"]) - float(b["lon"])])
    h = math.sin((x-y)/2)**2 + math.cos(x)*math.cos(y)*math.sin(z/2)**2
    return 12742.0176 * math.asin(math.sqrt(min(1, h)))


def original_sources(groups):
    links = {(r["source"], r["source_id"]): r["id"] for r in rows(DATA / "lineage.csv.gz")
             if r["id"] in groups and float(r["offset_m"]) == 0}
    refs = {}
    for raw in rows(DATA / "inputs/world.csv.gz"):
        key = raw["source"], raw["source_id"]
        if key in links and all(raw[k] == groups[links[key]][k] for k in ("brand", "country", "lat", "lon")):
            assert key[0] in {"fsq", "overture"} and links[key] not in refs
            refs[links[key]] = key
    assert set(groups) == set(refs)
    return refs


def check_shape(record, way, shapes):
    crs = f"+proj=aeqd +lat_0={record['lat']} +lon_0={record['lon']} +datum=WGS84 +units=m"
    project = Transformer.from_crs(4326, crs, always_xy=True)
    centre = Point(0, 0)
    shape = transform(shapes[way], project.transform, interleaved=False)
    ways = [way]
    if way == 116398657:
        assert 0 < shape.distance(centre) < 0.3
        building = transform(shapes[722050829], project.transform, interleaved=False)
        assert 1.5 < building.distance(centre) < 2.5
        ways.append(722050829)
    else:
        assert shape.contains(centre)
    urls = "|".join(f"https://www.openstreetmap.org/way/{key}" for key in ways)
    return urls, f"{shape.boundary.distance(centre):.2f}"


def audit():
    ids = {c[0] for c in CASES}
    candidates = [r for r in rows(DATA / "review.csv.gz") if r["brand"] == "kfc"]
    groups = {r["id"]: r for r in candidates if r["id"] in ids}
    assert len(groups) == len(CASES)
    refs = original_sources(groups)
    used = {r["review_id"] for r in rows(DATA / "revised/extra.csv")}
    assert ids.isdisjoint(used)
    stores = [r for r in rows(DATA / "revised/stops.csv") if r["brand"] == "kfc"]
    assert len(stores) == 24548
    shapes = {int(r["way"]): from_wkt(r["wkt"]) for r in rows(HERE / "geometry.csv")}
    assert len(shapes) == 7 and all(g.is_valid for g in shapes.values())
    related = {r["id"] for r in candidates if r["id"] not in ids | used
               and any(distance(r, g) < 1 for g in groups.values())}
    assert related == {"k-6c9f4adb4ec18", "k-a5f0d65116e02", "k-b06642fc5899f"}, related
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    for rid, city, mall, unit, url, way, note in CASES:
        g = groups[rid]
        osm_urls, boundary = check_shape(g, way, shapes)
        km, index = min((distance(g, s), i) for i, s in enumerate(stores))
        assert km > 2.7
        nearest = stores[index]
        print(mall, round(km, 3), nearest["id"], nearest["city"], nearest["address"])
        writer.writerow([
            "add" if unit else "hold", rid, "kfc", g["lat"], g["lon"], g["country"], city,
            mall + (" · " + unit if unit else ""), "KFC · " + mall, url, note, *refs[rid],
            "商场官方名录与商场轮廓" if unit else "报道与餐厅名录", nearest["id"], f"{km:.6f}",
            g["reason"], "" if unit else "https://www.rappi.com.ar/restaurantes/delivery/6592-kfc",
            osm_urls, boundary, nearest["address"], "poi", CHECKED
        ])
    return out.getvalue().encode()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Recompute this directory's review.csv")
    args = parser.parse_args()
    result = audit()
    path = HERE / "review.csv"
    if args.write:
        path.write_bytes(result)
    assert result == path.read_bytes(), "review.csv differs from audit results"
