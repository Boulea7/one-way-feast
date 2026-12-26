"""Optional cross-check against the publisher's public Git tree for this release."""
import hashlib

import requests

from fetch import PREFIX, manifest

REVISION = '4e05cdc5258fedef5aa33cc4960c7c1d7979c6c9'
TREE = f'https://huggingface.co/api/datasets/foursquare/fsq-os-places/tree/{REVISION}/'


def pointer_id(item):
    # Compare the public Git blob identifier for the standard Git LFS pointer.
    pointer = ('version https://git-lfs.github.com/spec/v1\n'
               f"oid sha256:{item['Sha256']}\nsize {item['Size']}\n").encode()
    return hashlib.sha1(f'blob {len(pointer)}\0'.encode() + pointer).hexdigest()


if __name__ == '__main__':
    response = requests.get(TREE + PREFIX.rstrip('/'), timeout=30)
    response.raise_for_status()
    expected = {entry['path']: (entry['size'], entry['oid']) for entry in response.json()}
    actual = {PREFIX + item['Name']: (item['Size'], pointer_id(item)) for item in manifest()}
    if expected != actual:
        raise ValueError('Official tree does not match snapshot')
    print(f'All {len(actual)} file sizes and Git LFS pointer IDs match the publisher.')
