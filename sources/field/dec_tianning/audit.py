"""Offline checks for the Tianning appendix. Python 3.9+, standard library."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PINS = {
    'checks.csv': '47322dfe051402b6e24e6cca3702df47205190c93086ae652e9b878804de95c1',
    'months.csv': '88b9b0295868a64e3d4c4775fd2594ff14cbbe2c4c8c99847ed843c1e995cc81',
    'records.csv': '0d9e0ca7ad56fbe5b54bd5459ba7cf3cc0bb699df80f96cdea1825ea1dc41a05',
    'sites.geojson': 'd4976bb9492ac9895065dae7decfeebf665ae25f8f45b504915b4c766371dadd',
}
KEYWORDS = re.compile('肯德基|金拱门|麦当劳|上海鸾鼎|百胜餐饮|必胜客|联创建元')
HEADERS = {'许可证编号', '经营者名称', '主体名称', '序号', '经营场所', '企业名称'}


def require(ok, label):
    if not ok:
        raise SystemExit('核验失败：' + label)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def rich_text(elem):
    return ''.join(t.text or '' for t in elem.findall('.//{*}t'))


def worksheet_rows(src):
    with ZipFile(src) as book:
        strings = []
        if 'xl/sharedStrings.xml' in book.namelist():
            table = ET.fromstring(book.read('xl/sharedStrings.xml'))
            strings = [rich_text(item) for item in table.findall('{*}si')]
        for path in book.namelist():
            if not re.fullmatch(r'xl/worksheets/sheet\d+\.xml', path):
                continue
            sheet = ET.fromstring(book.read(path))
            for index, row in enumerate(sheet.iterfind('.//{*}row'), 1):
                cells = {}
                for cell in row.findall('{*}c'):
                    col = re.match('[A-Z]+', cell.get('r', ''))
                    if not col:
                        continue
                    value = cell.findtext('{*}v', '')
                    if cell.get('t') == 's' and value:
                        value = strings[int(value)]
                    elif cell.get('t') == 'inlineStr':
                        value = rich_text(cell)
                    cells[col[0]] = value.strip()
                yield Path(path).name, row.get('r', str(index)), cells


def workbook(path, month, records):
    label = month['month']
    require(path.is_file(), '找不到 ' + month['title'] + ' 或 ' + label + '.xlsx')
    hits = {}
    count = 0
    with path.open('rb') as src:
        require(sha256(src.read()).hexdigest() == month['sha256'], label + ' SHA-256')
        src.seek(0)
        for sheet, number, cells in worksheet_rows(src):
            count += 1
            if int(number) <= 4 and HEADERS.intersection(cells.values()):
                continue
            if any(KEYWORDS.search(v) for v in cells.values()):
                key = (sheet, number)
                require(key not in hits, label + ' 重复行号')
                hits[key] = (cells.get('C'), cells.get('E'))
    require(count == int(month['xml_rows']), label + ' XML 行数')
    expected = {(r['sheet'], r['row']): (r['operator'], r['premises'])
                for r in records if r['month'] == label}
    require(hits == expected, label + ' 命中行或 C、E 列')


def contains(point, ring):
    # Even-odd crossing for the single closed, hole-free rings in this snapshot.
    x, y = point
    require(len(ring) >= 4 and ring[0] == ring[-1], '地块闭合')
    inside = False
    for (a, b), (c, d) in zip(ring, ring[1:]):
        if (b > y) != (d > y) and x < a + (y-b)*(c-a)/(d-b):
            inside = not inside
    return inside


def check_links(root, checks):
    features = json.loads((HERE / 'sites.geojson').read_text(encoding='utf-8'))['features']
    nodes = {f['id']: f for f in features if f['geometry']['type'] == 'Point'}
    areas = {f['id']: f['geometry']['coordinates'][0]
             for f in features if f['geometry']['type'] == 'Polygon'}
    linked = [c for c in checks if c['status'] != 'brand_unknown']
    require({c['osm_node'] for c in linked} == nodes.keys(), '节点集合')
    names = {c['branch'] for c in linked}
    directory = [r for r in rows(root / 'sources/regional/cn-kfc.csv')
                 if r['region'] == 'Jiangsu' and r['city'] == 'Changzhou'
                 and r['name'] in names and r['decision'] == 'restaurant_name']
    require(Counter(r['name'] for r in directory) == Counter(names), '常州分店名唯一性')
    ids = {r['name']: r['id'] for r in directory}
    wanted = {c['stop_id'] for c in linked}
    stops = [r for r in rows(root / 'data/fieldcheck/stops.csv') if r['id'] in wanted]
    require(Counter(r['id'] for r in stops) == Counter(wanted), '站号唯一性')
    for stop in stops:
        require(stop['country'] == 'CN' and stop['brand'] == 'kfc'
                and 'osm' in stop['sources'].split('|'), stop['id'])
    for c in linked:
        key = c['osm_node']
        tags = nodes[key]['properties']['tags']
        require(tags['brand:en'] == 'KFC' and tags['branch'] == c['branch']
                and ids[c['branch']] == c['regional_id'], key + ' 分店名与区域编号')
        # tools/resolve.py make_store uses the source key, independent of coordinates.
        stable = 'k-' + sha256(('kfc/osm/' + key).encode()).hexdigest()[:13]
        require(stable == c['stop_id'], key + ' 站号')
        point = nodes[key]['geometry']['coordinates']
        require([k for k, ring in areas.items() if contains(point, ring)] == [c['osm_area']],
                key + ' 地块及对照地块')
        require(c['reference'].split('?')[0].endswith('/kfc-' + c['regional_id']), key + ' 链接')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=HERE.parents[2], help='版本根目录')
    parser.add_argument('--xlsx-dir', type=Path, help='含全部十份原始工作簿的目录')
    args = parser.parse_args()
    for filename, digest in PINS.items():
        data = (HERE / filename).read_text(encoding='utf-8').encode()
        require(sha256(data).hexdigest() == digest, filename + ' 内容指纹')
    months = list(rows(HERE / 'months.csv'))
    records = list(rows(HERE / 'records.csv'))
    checks = list(rows(HERE / 'checks.csv'))
    require([m['month'] for m in months] == [f'2026-{n:02}' for n in range(1, 11)], '月份')
    require(Counter(r['month'] for r in records) ==
            Counter({m['month']: int(m['matches']) for m in months if int(m['matches'])}), '月计数')
    cases = {}
    for r in records:
        pair = (r['operator'], r['premises'])
        first = f"T{r['month'][-2:]}-{int(r['row']):03}"
        require(cases.setdefault(pair, first) == r['case_key'], first + ' 合并键')
    require(Counter(cases.values()) == Counter(c['case_key'] for c in checks), '案例覆盖')
    for c in checks:
        operator, _ = next(pair for pair, key in cases.items() if key == c['case_key'])
        require(('肯德基' in operator) == (c['status'] != 'brand_unknown'), c['case_key'])
    check_links(args.root, checks)
    print('通过：10 个月，8 行，7 例。5 个分店名、来源站号和地块相符，2 例品牌未定。')
    if args.xlsx_dir:
        for month in months:
            path = args.xlsx_dir / month['title']
            if not path.is_file():
                path = args.xlsx_dir / (month['month'] + '.xlsx')
            workbook(path, month, records)
        print('通过：10 份 XLSX 的 SHA-256、XML 行数、命中行号及 C、E 列。')
    else:
        print('未提供原始 XLSX，未重验工作簿。')
    print('未重读 PBF、访问外链或确认营业、同店及通行情况。')


if __name__ == '__main__':
    main()
