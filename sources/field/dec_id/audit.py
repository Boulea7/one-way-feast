"""Rebuild the Indonesian closure decisions from local files, offline."""
import argparse
import csv
import gzip
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.revised_points import REMOVE, evidence
from tools.verify import distance, expect

ANNUAL = 'https://annual-reports.kfcku.com/2025/files/basic-html/page214.html'
REPORT = 'sources/field/dec_id/remove.csv'
MALL = 'https://samarindakota.go.id/sarana-prasarana/pariwisata/kfc-plaza-mulia-samarinda-11/'
MAIN = 'k-4c7533d5fd699'
REMOTE = 'k-c51006261063b'
CITO = 'k-c0b58db7caa2c'
MANGGARAI = 'k-4a78ff2559848'
BONTANG = 'k-75f5b00ef71e5'
ZANUR = 'k-11c536bc0db62'

# Key, raw Foursquare place, distinguishing text, corroboration and manual decision.
CASES = [
    (MANGGARAI, '55840cbc498ea0faf9185701', 'Stasiun Manggarai',
     'https://wanderlog.com/place/details/4351144/kfc-stasiun-manggarai',
     '运营商记录 Manggarai 车站店于 2025-01-02 关闭。原始店名含车站，另有永久关闭标记。保留 Sultan Agung 路的 Pasaraya 店。'),
    (ZANUR, '4c7e03bb5af8b60c1a4e9110', 'Mega Zanur Mall',
     'https://restaurantguru.com/KFC-Gorontalo-2',
     '运营商记录 Gorontalo 的 Zanur 店于 2025-02-22 关闭。年报首词拼作 Maga，原始地址和停业页同指 Mega Zanur、Agus Salim 51 号。'),
    (BONTANG, '51b1c8f1498eaadf32076bc3', 'Ramayana Bontang',
     'https://bekesah.co/kfc-cabang-plaza-taman-ramayana-bontang-resmi-tutup-kalah-bersaing-dengan-city-mall',
     '运营商记录 Bontang 的 Ramayana 店于 2025-02-28 关闭，地方报道确认。保留 Brigjen Katamso 路 10 号的另一家。'),
    (MAIN, '4c298cf03492a5933e28b928', 'Plaza Mulia, G Floor', MALL,
     '运营商记录 Samarinda 的 Plaza Mulia 店于 2025-03-08 关闭。原始地址为商场底层，与市政府登记的旧址吻合。'),
    (REMOTE, '5310131e498e96f5b2d60451', 'KFC Plaza Mulia', MALL,
     '运营商记录 Samarinda 的 Plaza Mulia 店于 2025-03-08 关闭。此点偏离旧址约 5.2 公里，原始名称和地址仍指向该商场，与旧址点共用上游编号。'),
    (CITO, '4e96c9d1775b4d50292f9941', 'City of Tomorrow',
     'https://www.bankmandiri.co.id/documents/20143/45659490/List%2BMerchant%2BKFC.pdf/d5865d9c-9982-aef4-1d1d-9757c3669369?t=1643767097610&version=1.0#page=7',
     '运营商记录 City of Tomorrow 店于 2025-03-14 关闭。原始地址为 Surabaya 的 CITO 商场美食区，银行历史商户表第 294 项核对店名。')
]


def read(relative):
    file = ROOT / relative
    with (gzip.open if file.suffix == '.gz' else open)(file, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def run():
    base = {r['id']: r for r in read('data/revised/stops.csv')
            if r['country'] == 'ID' and r['brand'] == 'kfc'}
    drops = {r[0] for r in CASES}
    expect(len(base) == 698 and len(drops) == len(CASES) == 6 and drops <= base.keys(), 'baseline')
    links = {(r['source'], r['source_id']): r['id'] for r in read('data/lineage.csv.gz')
             if r['id'] in drops}
    raw = {k: {} for k in drops}
    for r in read('data/inputs/world.csv.gz'):
        i = links.get((r['source'], r['source_id']))
        if i:
            raw[i][r['source_id']] = r
    upstream = {r['source_id']: (r['dataset'], r['record_id'])
                for r in read('sources/overture/upstream.csv.gz')
                if not r['property'] and ('overture', r['source_id']) in links}
    for i in (MAIN, REMOTE):
        rec, = [r for r in raw[i].values() if r['source'] == 'overture']
        expect(rec['address'] == 'Plaza Mulia' and rec['city'] == 'Samarinda'
               and upstream[rec['source_id']] == ('meta', '2067188893375327'), i)
    expect(5.19 < distance(base[MAIN], base[REMOTE]) < 5.21, 'Plaza Mulia outlier')
    expect(upstream['64828d77-1d13-400c-a7f7-29f30c1fee6c'] == ('Foursquare', CASES[-1][1])
           and '64828d77-1d13-400c-a7f7-29f30c1fee6c' in raw[CITO], 'CITO ancestry')
    expect(any('Agus Salim No. 51' in r['address'] for r in raw[ZANUR].values()), 'Zanur')
    expect(any('BOX Stasiun Manggarai' in r['name'] for r in raw[MANGGARAI].values()), 'railway')
    for i in ['k-dc358999f7f1b', 'k-2a2e127b62658', 'k-38d7a84fbb8cc']:
        expect(i in base and i not in drops, i)
    out = io.StringIO(newline='')
    w = csv.DictWriter(out, fieldnames=REMOVE, lineterminator='\n')
    w.writeheader()
    for i, fsq, key, other, reason in CASES:
        source = raw[i][fsq]
        expect(source['source'] == 'fsq' and key in source['name'] + ' ' + source['address'], i)
        expect(distance(source, base[i]) < .11, i)
        expect(any(r['brand'] == 'kfc' and distance(base[i], r) == 0 for r in raw[i].values()), i)
        item = dict(id=i, reason=reason, url=ANNUAL, same_as='', action='omit',
                    review_file=REPORT, second_url=other)
        evidence(item)
        w.writerow(item)
    return out.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Only rebuild remove.csv next to this script')
    args = parser.parse_args()
    target = HERE / 'remove.csv'
    expect(target == ROOT / REPORT, 'output path')
    data = run()
    if args.write:
        target.write_bytes(data)
    expect(target.read_bytes() == data, 'remove.csv mismatch')
    print('Indonesia: 698 KFC stops checked against 6 withdrawals for 5 closed restaurants')
