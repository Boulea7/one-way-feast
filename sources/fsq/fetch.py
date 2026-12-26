"""Download and verify the public Hugging Face bucket mirror of Foursquare OS Places."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

import requests

ROOT = Path(__file__).resolve().parent
URL = 'https://huggingface.co/buckets/itenaryFreeplaning/fsq-os-places-bucket/resolve/'
PREFIX = 'release/dt=2026-08-11/places/parquet/'


def valid(path, item):
    if not path.exists() or path.stat().st_size != item['Size']:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == item['Sha256']


def download(folder, item):
    target = folder / item['Name']
    if valid(target, item):
        return
    tmp = target.with_suffix('.partial')
    url = URL + PREFIX + target.name
    for n in range(5):
        try:
            with requests.get(url, stream=True, timeout=(20, 90)) as r:
                r.raise_for_status()
                with tmp.open('wb') as fd:
                    for chunk in r.iter_content(1024 * 1024):
                        fd.write(chunk)
            if not valid(tmp, item):
                raise ValueError('Snapshot checksum mismatch')
            tmp.replace(target)
            print('verified', target.name, flush=True)
            return
        except (requests.RequestException, ValueError) as error:
            print(target.name, type(error).__name__, flush=True)
            time.sleep(2 ** n)
    raise RuntimeError(f'Could not verify {target.name}')


def manifest():
    items = json.loads((ROOT / 'files.json').read_text())
    names = [f'places_{i:06}.parquet' for i in range(100)]
    if [item['Name'] for item in items] != names:
        raise ValueError('Incomplete or reordered snapshot manifest')
    return items


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda item: download(folder, item), manifest()))
