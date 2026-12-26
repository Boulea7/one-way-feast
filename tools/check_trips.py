"""Re-open all six itineraries and every nested KML, checking the published station order."""
import argparse
import csv
import io
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from export_trips import ROOT, CHAPTER, MODES, LICENSES, rows, split_line


def expect(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify_data(archive,member):
    blob = archive.read(member)
    expect(blob.startswith(b'\xef\xbb\xbf'),member)
    return list(csv.DictReader(io.StringIO(blob.decode('utf-8-sig'))))


def kml(archive,item):
    with ZipFile(io.BytesIO(archive.read(item))) as z:
        expect(z.testzip() is None and z.read('dot.png')[:4]==b'\x89PNG',item)
        return ET.fromstring(z.read('doc.kml'))


def paths(document):
    return [[tuple(map(float,p.split(',')[:2])) for p in tag.text.split()]
            for tag in document.findall('.//{*}LineString/{*}coordinates')]


def point(point_tag):
    return tuple(map(float,point_tag.findtext('{*}coordinates').split(',')[:2]))


def verify_archive(file,data,mode):
    with ZipFile(file) as archive:
        expect(archive.testzip() is None and len(set(archive.namelist()))==len(archive.namelist()),file)
        for name in LICENSES:
            expect(archive.read(name)==(ROOT/name).read_bytes(),name)
        for prefix,source in [('', 'routes'),('supplement/','updates')]:
            route=verify_data(archive,prefix+'itinerary.csv')
            expected=list(rows(data/source/(mode+'.csv')))
            ids=[r['id'] for r in route]
            expect(len(ids)==len(set(ids)) and ids==[r['id'] for r in expected],'Visit order')
            expect(all(all(a[k]==b[k] for k in ('seq','leg_km','total_km')) for a,b in zip(expected,route)),'Mileage')
            if prefix:
                added=verify_data(archive,prefix+'extra.csv')
                expect([q['id'] for q in added]==[k for k in ids if k.startswith('add-')],'Evidence')
            coords=[(float(s['lon']),float(s['lat'])) for s in route]
            overview=kml(archive,prefix+'overview.kmz')
            expect([point(tag) for tag in overview.findall('.//{*}Point')]==[coords[0],coords[-1]],'Map endpoints')
            lines=[]
            for i in range(0,len(route),CHAPTER):
                name=prefix+route[i]['chapter']
                chunk=kml(archive,name)
                shops=chunk.findall('.//{*}Point')
                expect([point(tag) for tag in shops]==coords[i:i+CHAPTER],name)
                paths_here=paths(chunk)
                expect(all(abs(a[0]-b[0])<=180.00001 for line in paths_here for a,b in zip(line,line[1:])),name)
                expect(len(paths_here)==len(list(split_line(coords[max(0,i-1):i+CHAPTER]))),name)
                lines.extend(paths_here)
            expect(paths(overview)==lines,'Overview does not match chapters')
            print(file.name,source,len(route),'stops,',(len(route)+CHAPTER-1)//CHAPTER,'chapters checked',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.local/deliverables')
    args=parser.parse_args()
    for mode in MODES:
        verify_archive(args.output/f'feast-{mode}.zip',ROOT/'data',mode)
