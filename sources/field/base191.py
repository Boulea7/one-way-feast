"""Reconstruct the fixed v1.9.1 comparison set independently of later route order."""
from collections import Counter

from sources.field.base181 import FIELDS, fingerprint
from sources.field.base190 import stops as v190
from tools.field_sources import december_31
from tools.verify import expect

FINGERPRINT = '81612aa75e9bcf844742bbc31b2f6d81b2073319b333f57b6d4fc595209e3dd0'


def stops():
    """Only the ID, brand, country, city, name, address and coordinates are historical."""
    old = {r['id']: r for r in v190()}
    updates, removals = december_31()
    for r in removals:
        del old[r['id']]
    for r in updates:
        expect(r['id'] not in old, 'Overlapping v1.9.1 changes')
        old[r['id']] = {k: r[k] for k in FIELDS}
    records = list(old.values())
    expect(Counter(r['brand'] for r in records) == {'kfc': 25141, 'mcd': 42317},
           'Changes to v1.9.1 counts')
    expect(fingerprint(records) == FINGERPRINT, 'Changes to v1.9.1 locations')
    return records
