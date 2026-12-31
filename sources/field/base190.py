"""Reconstruct the fixed v1.9.0 comparison set independently of later route order."""
from collections import Counter

from sources.field.base181 import FIELDS, fingerprint, stops as v181
from tools.field_sources import december_29
from tools.verify import expect

FINGERPRINT = '40bbc9ae1007b4dc844bc1c5e04cbaeababdcdca35f853f297bd574514c4a01c'


def stops():
    """Only the ID, brand, country, city, name, address and coordinates are historical."""
    old = {r['id']: r for r in v181()}
    updates, removals = december_29()
    for r in removals:
        del old[r['id']]
    for r in updates:
        expect(r['id'] not in old, 'Overlapping v1.9.0 changes')
        old[r['id']] = {k: r[k] for k in FIELDS}
    records = list(old.values())
    expect(Counter(r['brand'] for r in records) == {'kfc': 24898, 'mcd': 42299},
           'Changes to v1.9.0 counts')
    expect(fingerprint(records) == FINGERPRINT, 'Changes to v1.9.0 locations')
    return records
