"""Rebuild SEMAS comparison, optionally from the exact public ZIP."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
from itertools import combinations
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
STORES = HERE.parents[1] / 'data/stores.csv'
SHA256 = 'c83b30e7a1d1144864a91d0e1818abf360f565972878d6e3c88d75ceafe2286a'
MCD = re.compile('맥도날드|한국맥도날중계역점|m(?:a)?cdonald')
KFC = re.compile('kfc|케이에프[씨시]|켄터키후라이드치킨|kentuckyfriedchicken')
# Exact record exceptions for this release, see README for the external checks.
OTHER_SECTOR = {'MA0101202506A0014369', 'MA0101202505A0004761'}
OFFICE = {'서울특별시 중구 통일로 92', '서울특별시 종로구 창경궁로 120'}


def save(name, obj):
    (HERE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def write(name, columns, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(columns.split())
        writer.writerows(rows)


def extract(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for block in iter(lambda: file.read(2**20), b''):
            digest.update(block)
    if digest.hexdigest() != SHA256:
        raise ValueError('Expected the September 2026 archive')
    regions, rejects = {}, Counter()
    groups = defaultdict(list)
    by_name = defaultdict(set)
    with ZipFile(path) as z:
        for member in sorted(z.namelist()):
            if not member.endswith('.csv'):
                continue
            counts, cities = Counter(), set()
            with io.TextIOWrapper(z.open(member), encoding='utf-8-sig') as stream:
                reader = csv.reader(stream)
                header = next(reader)
                assert [header[i] for i in (0,1,2,4,12,14,31,37,38)] == [
                    '상가업소번호','상호명','지점명','상권업종대분류명','시도명','시군구명','도로명주소','경도','위도']
                for r in reader:
                    counts[r[12]] += 1
                    cities.add(r[14])
                    name = re.sub('[^가-힣a-z0-9]', '', unicodedata.normalize('NFKC', r[1]+r[2]).lower())
                    brand = 'mcd' if MCD.search(name) else 'kfc' if KFC.search(name) else None
                    if not brand:
                        continue
                    if r[31] in OFFICE:
                        rejects['office_address'] += 1
                        continue
                    if r[0] == 'MA0101202311A0103900':
                        rejects['ambiguous'] += 1
                        continue
                    if r[0] in OTHER_SECTOR:
                        signal = 'other_sector'
                    elif r[4] != '음식':
                        rejects['non_food'] += 1
                        continue
                    elif name in {'한국맥도날드','맥도날드','케이에프씨코리아','케이에프씨','kfc'}:
                        signal = 'generic'
                    else:
                        signal = 'named'
                    lat, lon = float(r[38]), float(r[37])
                    assert 33 < lat < 39 and 124 < lon < 132
                    if signal == 'named':
                        by_name[brand,name].add((lat,lon))
                    groups[brand,lat,lon].append((r[0],signal,r[12]))
            regions[member] = dict(rows=counts, district_names=len(cities))
    records = []
    for (brand,lat,lon), items in sorted(groups.items()):
        ids, signals, areas = zip(*sorted(items))
        assert len(set(areas)) == 1
        records.append(('|'.join(ids),brand,lat,lon,areas[0],'|'.join(sorted(set(signals)))))
    write('kr.csv','semas_ids brand lat lon region signals',records)
    review = []
    for (brand,_), sites in by_name.items():
        for a,b in combinations(sorted(sites),2):
            i,j = (min(row[0] for row in groups[(brand,) + site]) for site in (a,b))
            d = distance(tuple(map(math.radians,a)),tuple(map(math.radians,b)))
            review.append((brand,i,j,round(d,2)))
    write('same_name.csv','brand semas_id_a semas_id_b meters', sorted(set(review)))
    save('source.json',dict(dataset='소상공인시장진흥공단_상가(상권)정보_20260930',
        url='https://www.data.go.kr/data/15083033/fileData.do',
        catalog='https://www.data.go.kr/catalog/15083033/fileData.json',
        license='이용허락범위 제한 없음',policy='https://www.data.go.kr/ugs/selectPortalPolicyView.do',
        published='2026-10-30', retrieved='2026-12-26', sha256=SHA256,
        total_rows=sum(sum(v['rows'].values()) for v in regions.values()),
        excluded_after_name_match=rejects, files=regions))


def distance(a,b):
    lat,lon = a
    x,y = b
    h = math.sin((lat-x)/2)**2 + math.cos(lat)*math.cos(x)*math.sin((lon-y)/2)**2
    return 12742017.6 * math.asin(math.sqrt(h))


def audit():
    points = defaultdict(dict)
    rows = Counter()
    regions = defaultdict(lambda: Counter(kfc=0,mcd=0))
    for origin,path in [('semas',HERE/'kr.csv'),('stores',STORES)]:
        with path.open(encoding='utf8', newline='') as f:
            for r in csv.DictReader(f):
                if r.get('country','KR') != 'KR':
                    continue
                brand = r['brand']
                ids = r.get('semas_ids') or r['id']
                if origin == 'semas':
                    regions[r['region']][brand] += 1
                rows[brand,origin] += len(ids.split('|'))
                layer = points[brand,origin]
                assert ids not in layer
                layer[ids] = tuple(math.radians(float(r[k])) for k in ('lat','lon'))
    summary, pairs = {}, []
    for brand in ('kfc','mcd'):
        summary[brand] = {}
        for origin,target in [('semas','stores'),('stores','semas')]:
            local,other = points[brand,origin],points[brand,target]
            ds = []
            for key,xy in local.items():
                d,near = min((distance(xy,p),i) for i,p in other.items())
                ds.append(d)
                pairs.append((d,brand,origin,key,near))
            summary[brand][origin] = dict(rows=rows[brand,origin],queries=len(ds),
                gt_m={m:sum(d>m for d in ds) for m in (100,250,500,1000,5000,10000)})
    save('summary.json',dict(by_brand=summary,semas_coordinates_by_region=dict(sorted(regions.items()))))
    write('nearest.csv','brand origin ids nearest_ids meters gt_1000m',
          ((b,o,i,j,f'{d:.2f}',int(d>1000)) for d,b,o,i,j in sorted(pairs,reverse=True)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--extract', type=Path, metavar='ZIP')
    args = parser.parse_args()
    if args.extract:
        extract(args.extract)
    audit()
