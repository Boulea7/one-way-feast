"""Rebuild v1.8.1 before checking subsequent field evidence, without network access."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from sources.field.dec_mexico.audit import v180
from sources.field.dec_recheck.audit import rows
from tools.verify import expect

FIELDS = 'id brand country city name address lat lon'.split()
FINGERPRINT = '6e10ce740826e5c2bf66366d457da79424b6d439339ac6f360b02432b7ca2b75'
MEXICO = Path(__file__).resolve().parent / 'dec_mexico'


def fingerprint(entries):
    ordered = sorted(tuple(row[k] for k in FIELDS) for row in entries)
    blob = json.dumps(ordered, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(blob).hexdigest()


def stops():
    """Return the historical roster. Do not use inherited sequence or distance columns."""
    old = v180()
    for name in ('remove.csv', 'retired.csv'):
        for row in rows(MEXICO / name):
            del old[row['id']]
    for row in rows(MEXICO / 'extra.csv'):
        expect(row['id'] not in old, row['id'])
        old[row['id']] = row
    records = [{k: r[k] for k in FIELDS} for r in old.values()]
    expect(Counter(r['brand'] for r in records) == {'mcd': 42033, 'kfc': 24685}, 'Roster counts')
    expect(fingerprint(records) == FINGERPRINT, 'Changed v1.8.1 reference data')
    return records
