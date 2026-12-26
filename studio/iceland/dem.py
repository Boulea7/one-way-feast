"""Fetch just the map rectangle from the public, tiled ÍslandsDEM v1.0 GeoTIFF."""

from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np

URL = "https://ftp.natt.is/gisdata/raster/IslandsDEMv1.0_10x10m_isn93_zmasl.tif"
HEADER_DIGEST = "c479ad87613b74de78213baf05efff1f65a991f8aab43f5371402143d887b6d1"
# Grid in EPSG:3057, with an origin on the SW peninsula in kilometres.
ORIGIN = np.array([365, 397])
COLS, ROWS, N = range(10, 39), range(44, 65), 512
WEST, NORTH = np.array([239.99 + 5.12 * COLS.start, 680 - 5.12 * ROWS.start]) - ORIGIN
SHAPE = len(ROWS) * N, len(COLS) * N


def block(cache, name, start, end):
    path = cache / name
    if not path.is_file():
        data = subprocess.check_output([
            "curl", "--retry", "3", "--max-time", "150", "-fsSL",
            "--range", f"{start}-{end - 1}", "--max-filesize", str(end - start), URL,
        ])
        if len(data) != end - start:
            raise RuntimeError(f"Incomplete HTTP range for {name}")
        path.write_bytes(data)
    return path.read_bytes()


def fetch(dest):
    cache = dest / "tiles"
    cache.mkdir(parents=True, exist_ok=True)
    header = block(cache, "header.bin", 0, 65536)
    # The byte offsets, projection, compression type, dimensions and predictor
    # are tied to this exact GeoTIFF revision. Stop if the source has changed.
    if sha256(header).hexdigest() != HEADER_DIGEST:
        raise RuntimeError("Unexpected ÍslandsDEM release")
    assert struct.unpack_from("<9d", header, 0xE996) == (10, 10, 0, 0, 0, 0, 239990, 680000, 0)
    counts = np.frombuffer(header, "<u4", 7446, 230).reshape((73, 102)).astype(np.int64)
    offsets = np.frombuffer(header, "<u4", 7446, 0x753E).reshape((73, 102)).astype(np.int64)
    src = np.lib.format.open_memmap(dest / "dem.npy", mode="w+", dtype="<f4", shape=SHAPE)
    for k, row in enumerate(ROWS):
        a = min(offsets[row, COLS])
        b = max(offsets[row, COLS] + counts[row, COLS])
        print("Fetching row", row, f"({(b - a) / 1e6:.1f} MB)", flush=True)
        data = block(cache, f"row{row}.bin", a, b)
        parts = []
        for col in COLS:
            i = offsets[row, col] - a
            parts.append(data[i:i + counts[row, col]])
        # One independent Zstandard frame per TIFF tile. Undo TIFF's horizontal
        # predictor on the bit patterns before reinterpreting IEEE floats.
        raw = subprocess.check_output(["zstd", "-dc"], input=b"".join(parts))
        tiles = np.frombuffer(raw, "<u4").reshape(len(COLS), N, N)
        floats = np.cumsum(tiles, axis=2, dtype="<u4").view("<f4")
        src[k*N:(k+1)*N] = floats.transpose(1, 0, 2).reshape(N, -1)
    src.flush()
    digest = sha256(src).hexdigest()
    if digest != "e22f6741624bdadf5e1f72c965b63c9a60a21af183ee6c6326bd69498f3f6d1b":
        raise RuntimeError("Mismatched terrain pixels")
    print("Raster SHA256", digest)


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))
