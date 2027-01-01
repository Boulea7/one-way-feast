"""Compare pinned 26 December ATP members against the published inputs and v1.9.1."""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.atp.collect import COLUMNS, extract, read_features
from sources.field.base191 import stops
from sources.field.dec_atp.audit import clean, km, read, xyz
from tools.extra import csv_bytes, deliver
from tools.verify import expect

INPUT = ('spider source_id brand country region city address name ref lat lon updated '
         'has_hours').split()
OUTPUT = ['case', *INPUT, 'status', 'shift_m', 'old_country', 'old_ref', 'same_addr',
          'nearest', 'gap_m', 'second', 'next_gap_m']
STATS = 'features located unlocated excluded new shifted far_new distant_existing'.split()
NAMES = 'spider collection'.split() + STATS


def previous():
    before = {r['source_id']: r for label in ('world', 'unlocated')
              for r in read(ROOT / f'data/inputs/{label}.csv.gz') if r['source'] == 'atp'}
    for r in read(HERE.parent / 'dec_atp/delta.csv'):
        expect(r['source_id'] not in before, r['source_id'])
        before[r['source_id']] = r
    expect(len(before) == 50035, 'Input archive changed')
    return before


def collect(folder):
    items, rejected = [], Counter()
    counts = {}
    for line in (HERE / 'members.txt').read_text(encoding='utf-8').splitlines():
        name, _, _, size, digest = line.split()
        data = (folder / (name + '.geojson')).read_bytes()
        expect(len(data) == int(size) and sha256(data).hexdigest() == digest, name)
        dates, totals = set(), Counter()
        reasons = Counter()
        for date, feat in read_features(BytesIO(data), True):
            dates.add(date)
            totals['features'] += 1
            values = extract(feat, name, date, reasons)
            if not values:
                continue
            if values[3] == '':
                totals['unlocated'] += 1
                continue
            row = dict(zip(COLUMNS, values, strict=True))
            row.update(source_id='atp:' + row['source_id'], spider=name,
                       has_hours=str(int(bool(feat['properties'].get('opening_hours')))))
            for k in ('lat', 'lon'):
                row[k] = f'{row[k]:.7f}'
            items.append({k: row[k] for k in INPUT})
            totals['located'] += 1
        totals['excluded'] = sum(reasons.values())
        rejected.update(reasons)
        expect(totals['features'] == totals['located'] + totals['unlocated'] +
               totals['excluded'], name)
        counts[name] = dict(spider=name, collection='|'.join(sorted(dates)),
                            **{key: totals[key] for key in STATS})
    expect(len(items) == len({p['source_id'] for p in items}) == 48818, 'ATP identity')
    return items, counts, rejected


def distances(items, baseline, previous_ids):
    """Compare every usable coordinate to the two closest same-brand v1.9.1 stops."""
    by_address = defaultdict(list)
    for row in baseline:
        addr = clean(row['address'])
        if addr:
            by_address[row['brand'], row['country'], addr].append(row['id'])
    for brand in ('mcd', 'kfc'):
        points = [row for row in items if row['brand'] == brand]
        live = [row for row in baseline if row['brand'] == brand]
        loc = xyz(points)
        chords, indices = cKDTree(xyz(live)).query(loc, k=2)
        prior = [previous_ids.get(row['source_id']) for row in points]
        expect(all(p is None or p['lat'] for p in prior), 'Newly geocoded record')
        old_pos = xyz([p or r for p, r in zip(prior, points)])
        shifts = km(np.linalg.norm(old_pos - loc, axis=1)) * 1000
        for i, row in enumerate(points):
            old = prior[i]
            status = 'new' if not old else 'shift' if round(float(shifts[i]), 2) >= 100 else 'stable'
            key = brand, row['country'], clean(row['address'])
            first, second = [live[j] for j in indices[i]]
            gap, next_gap = [f'{float(km(d)) * 1000:.2f}' for d in chords[i]]
            yield dict(row, status=status, shift_m=f'{shifts[i]:.2f}' if old else '',
                       old_country=old['country'] if old else '', old_ref=old['ref'] if old else '',
                       same_addr='|'.join(sorted(by_address.get(key, ()))),
                       nearest=first['id'], gap_m=gap, second=second['id'], next_gap_m=next_gap)


def numbered(rows):
    order = sorted((r for r in rows if r['status'] != 'stable'),
                   key=lambda r: (r['status'], -float(r['gap_m']), r['source_id']))
    return [dict(case=f'L{i:03d}', **r) for i, r in enumerate(order, 1)]


def reconstruct(folder, baseline, before, write):
    items, counts, excluded = collect(folder)
    records = list(distances(items, baseline, before))
    expect(len(records) == len(items), 'Missing brand')
    far = []
    for row in records:
        stats = counts[row['spider']]
        if row['status'] == 'new':
            stats['new'] += 1
            stats['far_new'] += int(float(row['gap_m']) >= 100)
        elif row['status'] == 'shift':
            stats['shifted'] += 1
        elif float(row['gap_m']) >= 100:
            # Missing, excluded or displaced in the register, even with a stable source ID.
            stats['distant_existing'] += 1
            far.append(row)
    rows = numbered(records)
    deliver(HERE / 'collections.csv', csv_bytes(NAMES, counts.values()), write)
    deliver(HERE / 'excluded.csv', csv_bytes(['reason', 'count'], [
        {'reason': k, 'count': v} for k, v in sorted(excluded.items())]), write)
    blob = csv_bytes(OUTPUT, rows)
    path = HERE / 'delta.csv.gz'
    if write:
        path.write_bytes(gzip.compress(blob, mtime=0))
    expect(gzip.decompress(path.read_bytes()) == blob, 'Delta content mismatch')
    return far



def backcheck(records, live):
    """Classify stable distant pins, preserving prior corrections and review sources."""
    from tools.revised_points import addition_id

    wanted = {p['source_id'] for p in records}
    groups = {p['source_id']: p['id'] for p in read(ROOT / 'data/lineage.csv.gz')
              if p['source_id'] in wanted}
    paths = ('dec_identity/decisions', 'harbour/conflicts', 'dec_italia/review',
             'dec_uk/review', 'dec_pairs/review', 'krfood/conflicts',
             'dec_global/actions', 'dec_duplicates/review')
    references = defaultdict(list)
    for file in paths:
        for row in read(HERE.parent / (file + '.csv')):
            for key in ('id', 'old_id', 'first', 'second'):
                if row.get(key):
                    references[row[key]].append(file)
    out = []
    for row in records:
        code = row['case']
        group = groups.get(row['source_id'], '')
        direct_id = addition_id(dict(row, source='atp'))
        key = direct_id if direct_id in live else group
        links = ''
        if key in live:
            label = 'live'
        elif row['same_addr']:
            label, key = 'same', row['same_addr']
        elif key:
            label = 'retired'
            links = '|'.join('sources/field/' + p + '.csv' for p in sorted(set(references[key])))
            expect(links, 'No prior review ' + code)
        else:
            label = 'review'
        out.append(dict(case=code, source_id=row['source_id'], group=group,
                        status=label, id=key, basis=links))
    expect(Counter(p['status'] for p in out) == dict(live=88, same=21, retired=57, review=18),
           'Previous edition identities changed')
    return out


def prior_cases(raw, baseline, before, write):
    path = HERE / 'stable.csv.gz'
    if raw is not None:
        stable = sorted(raw, key=lambda p: (-float(p['gap_m']), p['source_id']))
        table = [dict(case=f'R{i:03d}', **r) for i, r in enumerate(stable, 1)]
        blob = csv_bytes(OUTPUT, table)
        if write:
            path.write_bytes(gzip.compress(blob, mtime=0))
        expect(gzip.decompress(path.read_bytes()) == blob, 'Changed stable records')
    table = list(read(path))
    expect(len(table) == len({r['source_id'] for r in table}) == 184, 'Stable sample')
    compared = list(distances([{k: r[k] for k in INPUT} for r in table], baseline, before))
    stable = sorted(compared, key=lambda p: (-float(p['gap_m']), p['source_id']))
    expect(all(p['status'] == 'stable' and float(p['gap_m']) >= 100 for p in stable)
           and table == [dict(case=f'R{i:03d}', **r) for i, r in enumerate(stable, 1)],
           'Stable-pin geometry changed')
    trace = backcheck(table, {r['id'] for r in baseline})
    deliver(HERE / 'trace.csv', csv_bytes(trace[0].keys(), trace), write)
    return table, {r['case'] for r in trace if r['status'] == 'review'}

def replay(folder=None, write=False):
    baseline, before = stops(), previous()
    raw = reconstruct(folder, baseline, before, write) if folder else None
    stable, wanted = prior_cases(raw, baseline, before, write)
    counts = list(read(HERE / 'collections.csv'))
    excluded = list(read(HERE / 'excluded.csv'))
    sums = {k: sum(int(r[k]) for r in counts) for k in STATS}
    expect(len(counts) == 62 and list(sums.values())[:7] ==
           [59822, 48818, 981, 10023, 4004, 44, 233], 'Collection statistics')
    expect(sum(int(r['count']) for r in excluded) == sums['excluded'], 'Exclusions')
    data = list(read(HERE / 'delta.csv.gz'))
    expect(len(data) == len({r['source_id'] for r in data}) == 4048, 'Delta size')
    for row in data:
        expect(row['spider'] in {r['spider'] for r in counts} and row['country'] and
               row['has_hours'] in ('0', '1'), row['case'])
    replayed = numbered(distances([{k: r[k] for k in INPUT} for r in data], baseline, before))
    expect(replayed == data, 'Delta distances or identities changed')
    expect(Counter((r['status'], bool(r['old_country'] and r['old_country'] != r['country']))
                   for r in data) == {('new', False): 4004, ('shift', False): 19,
                                        ('shift', True): 25}, 'Country or status changes')
    expect(sum(bool(r['same_addr']) for r in data if r['status'] == 'new') == 3235,
           'Address matches')
    expect(sums["distant_existing"] == len(stable), "Stable count")
    return data, stable, wanted, {r['id']: r for r in baseline}
