"""Build an aligned Iceland map for the eight-stop puzzle from the rendered relief."""
from pathlib import Path
import argparse
import csv
import json
import subprocess

from pyproj import Transformer
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]

def build(folder):
    plan=json.loads((folder/'plan.json').read_text())
    x0,y0,x1,y1=plan["bounds"]
    with Image.open(folder/'atlas.png') as image:
        w,h=image.size
    # Render area in kilometres, relative to the Blender map origin.
    x,y,width,height=-46,29,92,54
    dx=round((x-x0)/(x1-x0)*(w-1))//2*2
    dy=round((y1-y)/(y1-y0)*(h-1))//2*2
    box=(dx,dy,round(width*(w-1)/(x1-x0)),round(height*(h-1)/(y1-y0)))
    dest=ROOT/'web/src'
    subprocess.run(["cwebp","-quiet","-q","89","-crop",*map(str,box),"-resize","1840","1080",
                    folder/"atlas.png","-o",dest/"iceland.webp"],check=True)
    ice=json.loads((ROOT/"data/iceland.json").read_text())
    with (ROOT/"data/stores.csv").open(encoding="utf-8") as file:
        stores={r["id"]:r for r in csv.DictReader(file)}
    project=Transformer.from_crs(4326,3057,always_xy=True)
    points={}
    for key in ice['nodes']:
        r=stores[key]
        a,b=project.transform(float(r['lon']),float(r['lat']))
        u=((a/1000-365-x0)/(x1-x0)*(w-1)-dx)/box[2]
        v=((y1-b/1000+397)/(y1-y0)*(h-1)-dy)/box[3]
        assert 0<u<1 and 0<v<1
        points[key]=[round(u*100,5),round(v*100,5)]
    (dest/"iceland.json").write_text(json.dumps(points,indent=2)+"\n")

if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("folder",type=Path)
    build(args.parse_args().folder)
