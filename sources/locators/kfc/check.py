"""Check the country join and, optionally, public HTML page titles. Does not extract individual listings."""
import argparse
import csv
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent


class Title(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.title = []

    def handle_starttag(self, tag, attrs):
        if tag == 'title':
            self.inside = True

    def handle_endtag(self, tag):
        if tag == 'title':
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.title.append(data)


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def check(rows):
    ref = [(r['country'], r['market']) for r in read_csv(HERE.parents[2] / 'data/markets.csv')
           if r['brand'] == 'kfc']
    if len(ref) != 152 or [(r['country'], r['market']) for r in rows] != ref:
        raise ValueError('Market list mismatch')
    for r in rows:
        date.fromisoformat(r['checked'])
        kind = r['type']
        url = urlsplit(r['url'])
        if (kind not in {'brand', 'locator', 'unverified'} or not r['note']
                or (kind == 'unverified') != (not r['url'])
                or (r['url'] and (url.scheme != 'https' or not url.hostname or url.username is not None))):
            raise ValueError('Invalid entry: '+r['country'])


def title(url):
    req = Request(url, headers={'User-Agent': 'OneWayFeast-LinkCheck/1.0'})
    try:
        with urlopen(req, timeout=12) as page:
            if page.headers.get_content_type() not in {'text/html', 'application/xhtml+xml'}:
                return str(page.status), page.headers.get_content_type()
            parser = Title()
            parser.feed(page.read(200000).decode('utf-8', errors='replace'))
            return str(page.status), ' '.join(' '.join(parser.title).split())[:110]
    except HTTPError as e:
        return str(e.code), ''
    except (OSError, URLError, ValueError) as e:
        return type(e).__name__, ''


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--online', nargs='+', metavar='COUNTRY', help='ISO codes or ALL')
    args = p.parse_args()
    data = read_csv(HERE / 'locators.csv')
    check(data)
    for category in ['locator', 'brand', 'unverified']:
        print(category, sum(r['type'] == category for r in data))
    if args.online:
        visited = {}
        for item in data:
            if item['url'] and ('ALL' in args.online or item['country'] in args.online):
                link = item['url']
                if link not in visited:
                    visited[link] = title(link)
                    time.sleep(1)
                print(item['country'], *visited[link], flush=True)
