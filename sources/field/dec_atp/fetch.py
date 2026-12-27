"""Read selected small ATP archives with verified byte ranges, never a full ZIP."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import subprocess
import time
import zlib
import zipfile

HERE = Path(__file__).resolve().parent
RUN = '2026-12-12-13-32-53'
URL = f'https://alltheplaces-data.openaddresses.io/runs/{RUN}/output.zip'
SIZE = 3591513151
NAMES = """kfc_in kfc_de kfc_es kfc_fr kfc_za kfc_ca kfc_hu kfc_hr kfc_cz kfc_my
kfc_ph kfc_th kfc_jp kfc_gb mcdonalds_kr mcdonalds_es mcdonalds_it mcdonalds_fr
mcdonalds_tr mcdonalds_il mcdonalds_latin_america mcdonalds_pt""".split()


def read_range(offset, length):
    if not 0 < length <= 1048576 or not 0 <= offset <= SIZE - length:
        raise ValueError("Unexpected range")
    end = offset + length - 1
    for delay in (0, 2, 5):
        time.sleep(delay)
        result = subprocess.run([
            'curl', '-fsSL', '--max-time', '50', '--range', f'{offset}-{end}',
            '--max-filesize', str(length + 128), '--write-out',
            '%{response_code} %{header_json}', URL
        ], stdout=subprocess.PIPE)
        raw = result.stdout
        if not result.returncode and raw[length:].startswith(b'206 ') and (
            f'bytes {offset}-{end}/{SIZE}'.encode() in raw[length:]
        ):
            return raw[:length]
    raise RuntimeError(f'HTTP Range failed at {offset}')


def get_member(member):
    data = read_range(member.header_offset, member.compress_size + 512)
    header = struct.unpack_from('<4s5H3I2H', data)
    assert header[0] == b'PK\x03\x04' and header[3] == zipfile.ZIP_DEFLATED
    assert data[30:30+header[-2]].decode() == member.filename
    start = 30 + header[-1] + header[-2]
    raw = zlib.decompress(data[start:start+member.compress_size], -15)
    if zlib.crc32(raw) != member.CRC or len(raw) != member.file_size:
        raise ValueError(member.filename)
    return raw


def main():
    cache = HERE / '.local'
    cache.mkdir(exist_ok=True)
    tail = cache / 'tail'
    if not tail.exists():
        tail.write_bytes(read_range(SIZE - 1048576, 1048576))
    manifest = HERE / 'members.txt'
    lines = []
    with zipfile.ZipFile(BytesIO(tail.read_bytes())) as archive:
        for name in NAMES:
            member = archive.getinfo(f'output/{name}.geojson')
            # ZipFile interprets the partial ZIP as a self-extracting archive.
            member.header_offset += SIZE - 1048576
            target = cache / f'{name}.geojson'
            if not target.exists():
                target.write_bytes(get_member(member))
            data = target.read_bytes()
            digest = sha256(data).hexdigest()
            line = f'{name} {member.header_offset} {member.compress_size} {len(data)} {digest}'
            print(line, flush=True)
            lines.append(line)
    text = '\n'.join(lines) + '\n'
    if manifest.exists() and text != manifest.read_text():
        raise ValueError('Unexpected archive contents')
    if not manifest.exists():
        manifest.write_text(text)


if __name__ == '__main__':
    main()
