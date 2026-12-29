"""Replay a conservative name/code screen for two archived bank promotions.

No network calls. No route or coordinate output. Public rows use a signature of
the normalized name instead of reproducing a shop list. Only an exact join can
expose the matching regional name. Complete source addresses stay in --cache.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from html import unescape
from io import StringIO
import json
from pathlib import Path
import re
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
REGION = HERE.parents[1] / 'regional/cn-kfc.csv'
PAGES = {
    'ct': ('https://ccc.spdb.com.cn/miniSite/1153/ct.shtml',
           '2966e6d24421a745009c771069697cf0fb6ac4a2479b9e30e1f581ae0195748f'),
    'shops': ('https://ccc.spdb.com.cn/miniSite/2248/358d22a/list.shtml',
              '4bc777752ef975599d77418fbae42749a22ad6b70715b7ca0482722429d7bc35')
}
REGION_SHA = '004e507902c34ce7b546ef73988cebaa16c96281a6050ed4c15b71bc86d5aa8b'
SCREEN_SHA = '3e625605b4c9e4f3573dbbe4acb4a0f91e9c3a8dc6a58ddaab75834cf13f4ee1'
SIZE = {('ct', 'Shanghai'): 297, ('ct', 'Guangzhou'): 146, ('shops', 'Shanghai'): 510}
ROW = re.compile(r'<tr\b[^>]*>((?:(?!<tr\b).)*?)</tr>', re.I | re.S)
CELL = re.compile(r'<td\b[^>]*>(.*?)</td>', re.I | re.S)
CODE = re.compile(r'(?:SHA?|GZH?)[0-9]{3,4}')
IDENT = 'page line city ordinal bank_code name_key'.split()
FIELDS = IDENT + 'rule regional_id stem street_no'.split()
HITS = ('code_name', 'name')
CITY = {'Shanghai': '上海', 'Guangzhou': '广东'}


def check(condition, label):
    if not condition:
        raise ValueError(label)


def fingerprint(data):
    return sha256(data).hexdigest()


def table(rows, fields):
    body = StringIO()
    writer = csv.DictWriter(body, fieldnames=fields, lineterminator='\n', extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows)
    return body.getvalue().encode()


def tidy(s):
    return ''.join(normalize('NFKC', s).upper().split())


def stem(title, code=''):
    name = tidy(title)
    if code:
        name = name.replace('(' + code + ')', '').replace(code, '')
    name = re.sub(r'^(上海肯德基|肯德基上海|肯德基|KFC)', '', name)
    return re.sub(r'(餐厅|KFC|店)$', '', name)


def key(label):
    return fingerprint(label.encode())[:24]


def street(address):
    # Include one short street and its house number, not a phone, nearby
    # landmark, unit, district chain or substring of a long number.
    address = re.sub(r'^(?:上海市|广东省|广州市)+', '', tidy(address))
    matches = re.findall(r'([\u4e00-\u9fff]{2,14}(?:大道|路|街)[0-9]{1,5}(?:号|弄))', address)
    if len(matches) != 1:
        return ''
    token = re.sub(r'^.*(?:区|镇)(?=.{2,}(?:路|街|大道))', '', matches[0])
    if token.startswith('楼和') or '街路商业街' in token:
        return ''
    return token


def extract(cache):
    rows = []
    seen = Counter()
    for page, (_, digest) in PAGES.items():
        blob = (cache / (page + '.html')).read_bytes()
        check(fingerprint(blob) == digest, 'Unexpected snapshot ' + page)
        src = blob.decode('utf-8').replace('\r\n', '\n')
        start, line = 0, 1
        for match in ROW.finditer(src):
            cells = [unescape(re.sub(r'<[^>]+>', '', s)).strip() for s in CELL.findall(match[1])]
            if len(cells) != 3:
                continue
            first, title, address = cells
            if page == 'ct':
                if not first.isdecimal():
                    continue
                code, = CODE.findall(tidy(title))
                city = 'Shanghai' if code.startswith('SH') else 'Guangzhou'
            else:
                if first != '肯德基':
                    continue
                check(title.startswith('肯德基上海'), title)
                code, city = '', 'Shanghai'
            seen[page, city] += 1
            rank = str(seen[page, city])
            check((page != 'ct' or rank == first) and title and address, first)
            line += src.count('\n', start, match.start())
            start = match.start()
            rows.append(dict(page=page, line=str(line),
                             city=city, ordinal=rank, bank_code=code, name_key=key(stem(title, code)),
                             raw_name=title, raw_address=address))
    check(seen == SIZE, seen)
    return rows


def registry():
    blob = REGION.read_bytes()
    check(fingerprint(blob) == REGION_SHA, 'Recheck regional edition')
    by_id, by_name = {}, defaultdict(list)
    for p in csv.DictReader(StringIO(blob.decode('utf-8-sig'))):
        city = p['city']
        if p['decision'] != 'restaurant_name' or CITY.get(city) != p['region_zh']:
            continue
        token = stem(p['name'])
        check(token and p['id'] not in by_id and token[0] not in '=+-@', p['id'])
        by_id[p['id']] = (city, token)
        by_name[city, key(token)].append(p['id'])
    return by_id, by_name


def resolve(rows):
    regional, names = registry()
    counts = Counter((r['page'], r['city'], r['name_key']) for r in rows)
    codes = Counter(r['bank_code'] for r in rows if r['bank_code'])
    linked = defaultdict(set)
    totals, ranks, last = defaultdict(Counter), Counter(), Counter()
    for row in rows:
        page, city, code, token = [row[k] for k in ('page', 'city', 'bank_code', 'name_key')]
        ranks[page, city] += 1
        check((page, city) in SIZE and str(ranks[page, city]) == row['ordinal']
              and re.fullmatch('[0-9a-f]{24}', token) and int(row['line']) > last[page], row['line'])
        last[page] = int(row['line'])
        check((page == 'ct' and CODE.fullmatch(code) and code.startswith(
            'SH' if city == 'Shanghai' else 'GZ')) or (page == 'shops' and code == ''), row['line'])
        options = names[city, token]
        if counts[page, city, token] > 1 or codes[code] > 1 or len(options) > 1:
            rule = 'ambiguous'
        elif code in regional and code not in options:
            rule = 'code_conflict'
        elif not options:
            rule = 'unmatched'
        elif code and options[0] != code:
            rule = 'code_differs'
        elif not code and len(regional[options[0]][1]) < 3:
            rule = 'short'
        else:
            rule = 'code_name' if code else 'name'
        uid = options[0] if rule in HITS else ''
        if uid:
            check(page not in linked[uid], 'Same ID twice in ' + page)
            linked[uid].add(page)
        totals[page + '_' + city][rule] += 1
        hint = street(row['raw_address']) if 'raw_address' in row else row['street_no']
        row.update(rule=rule, regional_id=uid, stem=regional[uid][1] if uid else '',
                   street_no=hint if uid else '')
        check(not row['street_no'] or re.fullmatch(
            r'[\u4e00-\u9fff]{2,14}(?:大道|路|街)[0-9]{1,5}(?:号|弄)', row['street_no']), row)
    check(ranks == SIZE, 'Incomplete source rows')
    return dict(street_ids=len({r['regional_id'] for r in rows if r['street_no']}),
                links=len(linked), matched_rows=sum(map(len, linked.values())),
                both_pages=sum(len(g) == 2 for g in linked.values()),
                street_rows=sum(bool(r['street_no']) for r in rows), totals=totals,
                pages={k: dict(url=url, sha256=h) for k, (url, h) in PAGES.items()},
                regional_sha256=REGION_SHA, regional_rows=len(regional),
                screen_sha256=fingerprint(table(rows, FIELDS)), route_additions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, help='Read ct.html and shops.html, verify exact bytes and facts')
    parser.add_argument('--write', action='store_true', help='Rebuild only from the two pinned bank pages')
    args = parser.parse_args()
    if args.write and not args.cache:
        parser.error('--write needs --cache')
    ledger = HERE / 'screen.csv'
    if args.cache:
        rows = extract(args.cache)
    else:
        rows = list(csv.DictReader(StringIO(ledger.read_text(encoding='utf-8'))))
    stats = resolve(rows)
    check(stats['screen_sha256'] == SCREEN_SHA, 'Recheck bank fingerprint, line numbers and address extracts')
    for out, data in ((ledger, table(rows, FIELDS)),
                      (HERE / 'summary.json', (json.dumps(stats, sort_keys=True, indent=2) + '\n').encode())):
        if args.write:
            out.write_bytes(data)
        else:
            check(data == out.read_bytes(), 'Stale ' + out.name)
    print(stats['matched_rows'], 'clues for', stats['links'], 'IDs;', stats['both_pages'],
          'in both promotions; no route changes')


if __name__ == '__main__':
    main()
