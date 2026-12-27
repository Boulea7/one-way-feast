"""Read a private copy of the public notices. No network access or raw table export."""
import datetime as dt
import hashlib
import html
import re
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree as XML
from zipfile import ZipFile

SITE = 'https://scjgj.cq.gov.cn/zz/'
SECTION = '/zwgk/fdzdgknr_146781/xzxk_146787/'
PREFIX = '重庆肯德基有限公司'
BRAND = re.compile('肯德基|金拱门|麦当劳')
LINK = re.compile(r'<li>\s*<a href="([^"]+)"[^>]*?title="([^"]+)"[^>]*?>.*?</a>\s*'
                  r'<span>([\d-]+)</span>\s*</li>', re.S)
FILE = re.compile(r"""downloadFj\(['"]([^'"]+)['"],['"]([^'"]+)['"]""")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def index(folder):
    for district, pages in [('naq', 9), ('yzq', 13)]:
        base = SITE + district + SECTION + 'xzspjg/'
        for page in range(pages):
            listing = folder / f'{district}{page}.html'
            entries = LINK.findall(listing.read_text(encoding='utf8'))
            assert entries and (page != pages - 1 or min(e[2] for e in entries) < '2026')
            for link, title, day in entries:
                if day[:4] != '2026':
                    continue
                kind = ('food' if '食品经营' in title else
                        'combined' if '行政许可及备案' in title else '')
                if kind:
                    url = urljoin(base, link)
                    assert url.startswith(SITE + district + SECTION)
                    yield district, day, kind, url


def html_rows(text):
    for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', text, re.S | re.I):
        yield [html.unescape(re.sub('<[^>]*>', '', v)) for v in
               re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', tr, re.S | re.I)]


def strings(element):
    return ''.join(t.text or '' for t in element.iterfind('.//{*}t'))


def workbook(path):
    with ZipFile(path) as book:
        sheets = [f for f in book.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', f)]
        assert len(sheets) == 1
        assert sum(f.file_size for f in book.infolist()) < 10_000_000
        shared = ([strings(v) for v in XML.fromstring(book.read('xl/sharedStrings.xml'))]
                  if 'xl/sharedStrings.xml' in book.namelist() else [])
        for row in XML.fromstring(book.read(sheets[0])).iterfind('.//{*}row'):
            cells = [''] * 26
            for cell in row.iterfind('{*}c'):
                col = re.match('[A-Z]+', cell.get('r'))[0]
                if len(col) > 1:
                    continue
                value = cell.findtext('{*}v', '')
                if cell.get('t') == 's':
                    value = shared[int(value)]
                if cell.get('t') == 'inlineStr':
                    value = strings(cell)
                cells[ord(col) - ord('A')] = value
            yield cells


def day(value):
    if value.isdigit():
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(value))).isoformat()
    return dt.datetime.strptime(value.replace('/', '-'), '%Y-%m-%d').date().isoformat()


def permits(rows):
    headers, numbers, subset = [], [], []
    for row in rows:
        v = [re.sub(r'\s+', '', s) for s in row]
        if v and v[0] == '序号' and '许可证编号' in v:
            assert not headers
            headers = v
        elif headers and v and v[0].isdigit():
            fields = dict(zip(headers, v))
            number = fields['许可证编号']
            assert number
            numbers.append(number)
            holder = fields.get('经营者名称') or fields['企业名称']
            if BRAND.search(holder):
                # No individual representatives, phone numbers, residences or unrelated names.
                assert holder.startswith(PREFIX) or holder == '重庆金拱门食品有限公司'
                subset.append(dict(row=v[0], permit=number, business=holder,
                                   address=fields['经营场所'], scope=fields['主体业态'],
                                   issued=day(fields.get('签发日期') or fields['发证日期']),
                                   until=day(fields['有效期至'])))
    return numbers, subset


def collect(folder):
    records, evidence = [], []
    for district, date, kind, url in index(folder):
        page = folder / Path(url).name
        text = page.read_text(encoding='utf8')
        attachments = [urljoin(url, link) for title, link in FILE.findall(text)
                       if '食品经营' in title and link.endswith('.xlsx')]
        assert len(attachments) <= 1
        sheet, sha = '', ''
        h, left = permits(html_rows(text))
        x, right = [], []
        if attachments:
            sheet, = attachments
            assert sheet.startswith(SITE + district + SECTION)
            local = folder / Path(sheet).name
            sha = digest(local)
            x, right = permits(workbook(local))
            assert x
        if h and x:
            assert h == x and left == right, url
        assert h or x
        records.append(dict(district=district, published=date, kind=kind, url=url,
                            page_sha256=digest(page), attachment=sheet, xlsx_sha256=sha,
                            html_rows=str(len(h)), xlsx_rows=str(len(x)), hits=str(len(left or right))))
        evidence.extend(dict(page=page.stem, **entry) for entry in left or right)
    return records, evidence
