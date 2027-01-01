"""Verify the pinned ZIP directory and retrieve the 62 brand members only."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import struct
import subprocess
import time
from zipfile import ZIP_DEFLATED, ZipFile
import zlib

HERE = Path(__file__).resolve().parent
RUN = '2026-12-26-13-32-33'
URL = f'https://alltheplaces-data.openaddresses.io/runs/{RUN}/output.zip'
SIZE = 4037619273
TAIL = 1048576
DIRECTORY = '5cc512eb4222aec45fa4d1a66c850df565c94adb55756b467238b988d9494603'
PATTERN = re.compile(r'output/(?:mcdonalds?|kfc|kbp)(?:_[a-z0-9_]+)?\.geojson')


def get(start, length):
    if not 0 < length <= 2097152 or not 0 <= start <= SIZE - length:
        raise ValueError('Unexpected byte range')
    end = start + length - 1
    for delay in (0, 3, 9, 20):
        time.sleep(delay)
        proc = subprocess.run([
            'curl', '-fsSL', '--connect-timeout', '16', '--max-time', '150',
            '--range', f'{start}-{end}', '--max-filesize', str(length + 1),
            '--write-out', '%{response_code} %{header_json}', URL
        ], stdout=subprocess.PIPE)
        headers = proc.stdout[length:]
        if not proc.returncode and headers.startswith(b'206 ') and (
                f'bytes {start}-{end}/{SIZE}'.encode() in headers):
            return proc.stdout[:length]
    raise RuntimeError(f'Cannot read {start}-{end}')


def member_bytes(member):
    if not member.file_size:
        return b''
    raw = get(member.header_offset, member.compress_size + 513)
    head = struct.unpack_from('<4s5H3I2H', raw)
    if (head[0] != b'PK\x03\x04' or head[3] != ZIP_DEFLATED or
            raw[30:30 + head[-2]].decode() != member.filename):
        raise ValueError(member.filename)
    start = 30 + head[-1] + head[-2]
    return zlib.decompress(raw[start:start + member.compress_size], -15)


def cached(path, digest, retrieve):
    if path.exists():
        data = path.read_bytes()
    else:
        data = retrieve()
        time.sleep(0.8)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected content in {path.name}')
    if not path.exists():
        path.write_bytes(data)
    return data


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    tail = cached(folder / 'end.zip.part', DIRECTORY, lambda: get(SIZE - TAIL, TAIL))
    with ZipFile(BytesIO(tail)) as archive:
        all_members = archive.infolist()
        matched = [m for m in all_members if PATTERN.fullmatch(m.filename)]
    expected = (HERE / 'members.txt').read_text(encoding='utf-8').splitlines()
    if len(all_members) != 6466 or len(matched) != 62:
        raise ValueError('Directory size mismatch')
    for m, line in zip(sorted(matched, key=lambda r: r.filename), expected, strict=True):
        name, offset, compressed, unpacked, digest = line.split()
        m.header_offset += SIZE - TAIL
        if (m.filename, m.header_offset, m.compress_size, m.file_size) != (
                f'output/{name}.geojson', int(offset), int(compressed), int(unpacked)):
            raise ValueError(name)
        data = cached(folder / f'{name}.geojson', digest, lambda: member_bytes(m))
        if zlib.crc32(data) != m.CRC or len(data) != m.file_size:
            raise ValueError(m.filename)
        print(name, len(data), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--members', type=Path, default=HERE / '.local')
    fetch(parser.parse_args().members)
