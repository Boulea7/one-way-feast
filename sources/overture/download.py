"""Download the pinned public Overture Places extract, two verified objects at a time."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import time
import xml.etree.ElementTree as ET

import requests

BUCKET = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/"
PREFIX = "release/2026-12-16.0/theme=places/type=place/"
PIN = Path(__file__).with_name("objects.json")


def inventory():
    response = requests.get(BUCKET, params={"list-type": 2, "prefix": PREFIX}, timeout=60)
    response.raise_for_status()
    root = ET.fromstring(response.content)
    if root.findtext("{*}IsTruncated") != "false":
        raise ValueError("Unexpected truncated release listing")
    objects = [
        dict(key=o.findtext("{*}Key"), size=int(o.findtext("{*}Size")),
             etag=o.findtext("{*}ETag").strip('"'))
        for o in root.findall("{*}Contents") if o.findtext("{*}Key").endswith(".parquet")
    ]
    if len(objects) != 16 or sum(o["size"] for o in objects) != 13038027426:
        raise ValueError("Unexpected release size")
    return objects


def fetch(folder, obj):
    target = folder / Path(obj["key"]).name
    partial = target.with_suffix(".partial")
    if target.is_file() and target.stat().st_size == obj["size"]:
        with target.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if digest == obj.get("sha256", digest):
            return {**obj, "sha256": digest}
    for attempt in range(6):
        try:
            start = partial.stat().st_size if partial.exists() else 0
            if start >= obj["size"]:
                start = 0
            headers = {"If-Match": f'"{obj["etag"]}"', "Range": f"bytes={start}-"}
            with requests.get(BUCKET + obj["key"], headers=headers, timeout=90, stream=True) as r:
                r.raise_for_status()
                if r.status_code == 200:
                    start = 0
                if r.headers["ETag"].strip('"') != obj["etag"]:
                    raise ValueError("Object changed")
                with partial.open("ab" if start else "wb") as stream:
                    for chunk in r.iter_content(2**20):
                        stream.write(chunk)
            if partial.stat().st_size != obj["size"]:
                raise IOError("Incomplete download")
            with partial.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if obj.get("sha256", digest) != digest:
                raise IOError("Checksum failed")
            partial.replace(target)
            print(target.name, obj["size"], digest, flush=True)
            return {**obj, "sha256": digest}
        except (requests.RequestException, OSError) as error:
            if attempt == 5:
                raise
            print("Retrying", target.name, error, flush=True)
            time.sleep(2 ** attempt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    objects = json.loads(PIN.read_text()) if PIN.exists() else inventory()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(lambda obj: fetch(args.cache, obj), objects))
    if not PIN.exists():
        PIN.write_text(json.dumps(result, indent=2) + "\n")
