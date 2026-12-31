"""Recheck public registers locally. Private archives supply names and addresses, never contact fields."""
from collections import defaultdict
import html
from hashlib import sha256
import json
import re
from urllib.parse import unquote

from sources.cnroad.audit import accepted_name_hashes, norm
from sources.field.chinam.audit import CAMPAIGN, table
from sources.field.dec_recheck.audit import GIFT, LIST, PAY, rows
from tools.verify import expect

HISTORY = {'22': GIFT, '23': LIST, 'cm': PAY, 'yd': 'https://www.yidianlife.com/kfc.html'}
CMPAY = 'fc21640f6323619cf4774a3d6c4c54ba7cc807bb6a721b0d179ede61798eec00'
YIDIAN = '6a5a4df97a5e82e9dc7ffe134a7f2d72a0e454468b17894b75a2a1e540b6254f'


def digest(text):
    return sha256(text.encode()).hexdigest()


def mcd_history(archive):
    sheets = {
        '22': table(archive / 'cn/card.html',
                    'b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa', 4736),
        '23': table(archive / 'fields/chinam/campaign.html', CAMPAIGN, 5084),
    }
    return {f'{year}:{i}': (title, address, digest(title + '\n' + address))
            for year, sheet in sheets.items() for i, (title, address) in enumerate(sheet[1:], 1)}


def kfc_history(cmpay, yidian):
    expect(sha256(cmpay.read_bytes()).hexdigest() == CMPAY and
           sha256(yidian.read_bytes()).hexdigest() == YIDIAN, 'Merchant table version')
    result = {}
    for n, line in enumerate(cmpay.read_text().splitlines(), 1):
        hit = re.fullmatch(r'mendianMap\["([^"]+)"\] = (.*);', line.strip())
        if hit:
            for i, entry in enumerate(json.loads(hit[2].replace(r'\B', 'B')), 1):
                title, _, loc = entry.partition(',')
                result[f'cm:{n}:{i}'] = (title, loc, digest(entry))
    records = re.findall(r'<tr\b[^>]*>(.*?)</tr>', yidian.read_text(), re.I | re.S)
    for row in records[1:-1]:
        cols = [html.unescape(re.sub('<[^>]*>', '', col)).strip()
                for col in re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)]
        result['yd:' + cols[0]] = (cols[3], cols[4], digest('\n'.join(cols[:5])))
    expect(len(result) == 5415 + 4734 and len(records) == 4736, 'Merchant rows')
    return result


def branch_page(path):
    page = path.read_text()
    raw = re.search(r'"streetAddress"\s*:\s*("(?:\\.|[^"\\])*")', page)
    canonical = re.search(r'rel="canonical" href="([^"]*)"', page)
    expect(raw and canonical, 'Incomplete address ' + path.name)
    return canonical[1], digest(json.loads(raw[1]))


def links(here, cases, archive=None, cmpay=None, yidian=None, pages=None):
    expect(bool(cmpay) == bool(yidian), 'Use the two KFC registers together')
    full = {}
    if archive:
        full.update(mcd_history(archive))
    if cmpay:
        full.update(kfc_history(cmpay, yidian))
    docs = defaultdict(dict)
    for r in rows(here / 'documents.csv'):
        case, ref = r['case'], r['ref']
        item = cases[case]
        provider = ref.partition(':')[0]
        fingerprint = r['sha256']
        expect(ref not in docs[case] and re.fullmatch(r'[0-9a-f]{64}', fingerprint),
               'Duplicated receipt or hash ' + case)
        if ref == 'branch':
            expect(item['code'] and r['url'].startswith('https://drivethruindex.com/restaurants/cn/')
                   and unquote(r['url']).endswith('/' + item['city'].removesuffix('市')
                                                  + '/kfc-' + item['code']), 'Branch URL ' + case)
            if pages:
                expect(branch_page(pages / (item['code'] + '.html')) == (r['url'], fingerprint),
                       'Branch capture ' + case)
        else:
            expect(r['url'] == HISTORY[provider] and
                   (provider in ('22', '23')) == bool(item['notice_name_sha256']),
                   'Incorrect source ' + case)
            if archive and provider in ('22', '23') or cmpay and provider in ('cm', 'yd'):
                title, addr, receipt = full[ref]
                expect(receipt == fingerprint, 'Changed source row ' + ref)
                if item['notice_name_sha256']:
                    expect(item['notice_name_sha256'] in accepted_name_hashes(title),
                           'No exact notice link ' + case)
                if ref in item['matched'].split('|'):
                    text = norm(title + '\n' + re.sub(r'\d{7,}', '', addr))
                    expect(any(v in text for v in item['tokens'].split('|')),
                           'No attested title/address token at ' + ref)
        docs[case][ref] = r['url']
    expect(cases.keys() == docs.keys(), 'Missing documents')
    for case, item in cases.items():
        refs = docs[case]
        matched = set(item['matched'].split('|'))
        expect(matched and matched <= refs.keys() and 'branch' not in matched, 'Uncited ' + case)
        if item['code']:
            expect(('branch' in refs or item['decision'] == 'hold' or case in {'131', '140', '355', '654', '669', '701', '729', '746'})
                   and refs.keys() - {'branch'} == matched, 'Branch coverage ' + case)
        else:
            expect(any(key.startswith('23:') for key in refs), 'Missing campaign row ' + case)
    return docs
