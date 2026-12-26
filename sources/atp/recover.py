"""Fetch individual spider outputs from earlier ATP releases via HTTP Range."""

import argparse
import hashlib
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryFile
from zipfile import ZipFile

SIZES = {
    '2026-11-28-13-32-35': 3393812474,
    '2026-11-21-13-32-33': 2869045773,
    '2026-11-14-13-32-33': 3003271889,
}


def partial(url, start, end):
    length = end - start + 1
    for delay in (0, 1, 3, 6):
        time.sleep(delay)
        result = subprocess.run([
            'curl', '-fsSL', '--max-time', '120', '--range', f'{start}-{end}',
            '--max-filesize', str(length + 1024), url,
        ], stdout=subprocess.PIPE)
        if result.returncode == 0 and len(result.stdout) == length:
            return result.stdout
    raise ValueError(f'Failed to read range {start}-{end} from {url}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    files = {}
    for line in Path(__file__).with_name('members.txt').read_text().splitlines():
        run, spider, length, checksum = line.split()
        files.setdefault(run, {})[spider] = (int(length), checksum)
    for run_id, spiders in files.items():
        url = f'https://alltheplaces-data.openaddresses.io/runs/{run_id}/output.zip'
        size = SIZES[run_id]
        folder = args.directory / run_id
        folder.mkdir(exist_ok=True, parents=True)
        pending = []
        for spider, (length, checksum) in spiders.items():
            target = folder / f'{spider}.geojson'
            if target.exists():
                if target.stat().st_size != length or hashlib.sha256(target.read_bytes()).hexdigest() != checksum:
                    raise ValueError(f'Unexpected cached file: {target}. Retry in an empty directory.')
            else:
                pending.append(spider)
        if not pending:
            continue
        # Only the central directory and selected members are required.
        with TemporaryFile() as handle:
            start = size - 1048576
            handle.seek(start)
            handle.write(partial(url, start, size - 1))
            with ZipFile(handle) as archive:
                for spider in pending:
                    name = f'output/{spider}.geojson'
                    target = folder / Path(name).name
                    member = archive.getinfo(name)
                    start = member.header_offset
                    handle.seek(start)
                    handle.write(partial(url, start, min(size - 1, start + 4096 + member.compress_size)))
                    data = archive.read(member)
                    if (len(data), hashlib.sha256(data).hexdigest()) != spiders[spider]:
                        raise ValueError(f'Archive member mismatch: {name}')
                    target.write_bytes(data)
                    print(run_id, spider, len(data), flush=True)


if __name__ == '__main__':
    main()
