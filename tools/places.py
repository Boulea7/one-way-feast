"""Reference labels for search. A nearby Natural Earth feature is not an address."""
import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
URL="https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_populated_places.zip"
SHA256="cd149186f03d2603e0410da399b980a4357d0ac32d3a2305a49ed3dffcc41d7b"
R=6371.0088


def extract(source,dest):
    import geopandas as gpd
    source.parent.mkdir(exist_ok=True,parents=True)
    if not source.exists():
        urllib.request.urlretrieve(URL,source)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SHA256:
        raise ValueError("Review the changed Natural Earth gazetteer before import.")
    table=gpd.read_file("zip://"+str(source.resolve()))
    with dest.open("w",encoding="utf-8",newline="") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(["country","lat","lon","name","zh"])
        for p in table.itertuples(index=False):
            if p.ISO_A2 and len(p.ISO_A2)==2 and p.NAME_ZH:
                w.writerow([p.ISO_A2,f"{p.LATITUDE:.6f}",f"{p.LONGITUDE:.6f}",p.NAME,p.NAME_ZH])


def aliases(stores,places):
    import numpy as np
    from scipy.spatial import cKDTree
    def xyz(rows):
        lat,lon=np.radians([(float(r["lat"]),float(r["lon"])) for r in rows]).T
        return np.column_stack((np.cos(lat)*np.sin(lon),np.sin(lat),np.cos(lat)*np.cos(lon)))
    cities,groups=defaultdict(list),defaultdict(list)
    for p in places:
        cities[p["country"]].append(p)
    for i,r in enumerate(stores):
        groups[r["country"]].append(i)
    result=[None]*len(stores)
    for cc,idx in groups.items():
        if not cities[cc]:
            continue
        tree=cKDTree(xyz(cities[cc]))
        chords,hits=tree.query(xyz([stores[i] for i in idx]))
        for i,dest,d in zip(idx,hits,2*R*np.arcsin(np.minimum(1,chords/2))):
            if d<=25:
                r=cities[cc][dest]
                result[i]=[r["zh"],r["name"],float(round(d,1))]
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,default=Path.home()/".cache/one-way-feast/art"/URL.split("/")[-1])
    p.add_argument("--output",type=Path,default=ROOT/"data/places.csv")
    a=p.parse_args()
    extract(a.archive,a.output)
