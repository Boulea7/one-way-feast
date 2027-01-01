"""Reconcile individually reviewed batches against each other and the last register."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.extra import csv_bytes, deliver
from tools.fieldcheck import DEST
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence, read
from tools.revised_summary import COLUMNS, REV
from tools.verify import distance, expect

FIELD = ROOT / 'sources/field'
# Ref numbers identify the evidence rows. New stop IDs follow the v1.4 convention.
BATCHES = {'andes': 5, 'atp': 45, 'china': 6, 'india': 7}
SAME = ('k-fe741890ab78d', 'node/2408025033')
SEPARATE = {'k-30c9b9a8cb110', 'k-395724688c32b'}


def links(*urls):
    return '|'.join(dict.fromkeys(link for s in urls for link in s.split('|') if link))


def proposed():
    result = []
    for batch, expected in BATCHES.items():
        path = FIELD / ('dec_' + batch) / 'review.csv'
        items = []
        for r in read(path, ['decision', 'review_id', 'brand', 'note', 'source_id', 'precision']):
            if r['decision'] == 'hold':
                continue
            expect(r['decision'] == ('propose' if batch == 'atp' else 'add'), path.name)
            precision = r['precision']
            if precision == 'reference':
                # Existing Overture/FSQ restaurant coordinate, not a surveyed entrance.
                expect(batch == 'india' and r['source'] in ('fsq', 'overture'), r['review_id'])
                precision = 'poi'
            flags = ['fieldcheck', precision]
            radius = ''
            if r['review_id'] == 'm-3d7964e86be86':
                expect(precision == 'building' and r['source_id'] == 'way/412778544', 'Via Verde')
                radius = '145'
            if r['review_id'] == 'm-855a29bc3e46f':
                flags.append('corrected')
            if batch == 'china' and '龙华路地铁站' in r['address']:
                flags.append('access_unknown')
            p = {key: r.get(key, '') for key in EXTRA}
            p.update(id=addition_id(r), action='add', precision=precision, radius_m=radius,
                     flags='|'.join(flags), reason=r['note'], review_file=path.relative_to(ROOT).as_posix(),
                     second_url=links(r['secondary_url'], r.get('osm_urls', ''), r.get('other_url', '')))
            items.append(p)
        expect(len(items) == expected, f'{batch}: expected {expected} proposals')
        result.extend(items)
    osm = list(read(FIELD / 'dec_osm/extra.csv', EXTRA))
    expect(len(osm) == 21 and all(p['action'] == 'add' for p in osm), 'OSM additions')
    first = list(read(FIELD / 'dec_first/extra.csv', EXTRA))
    expect(len(first) == 2 and all(p['precision'] == 'building' for p in first), 'Sanming malls')
    small = list(read(FIELD / 'dec_small/extra.csv', EXTRA))
    expect(Counter(p['country'] for p in small) == dict(PY=6, NI=3, HN=2, TJ=2, GY=1), 'Small markets')
    for p in small:
        if p['country'] == 'HN':
            p['flags'] += '|check'
            p['reason'] += ' 未获品牌方近期在营确认。'
            if p['city'] == 'Tegucigalpa':
                p['second_url'] = links(p['second_url'], 'https://elespectadorhn.com/lugar/kfc-city-mall-tgu-tegucigalpa')
            else:
                p['second_url'] = links(p['second_url'], 'https://restaurantguru.com/KFC-Foresta-San-Pedro-Sula')
    mw = list(read(FIELD / 'dec_mw/extra.csv', EXTRA))
    expect(len(mw) == 1 and mw[0]['precision']=='block' and mw[0]['country']=='MW', 'Chichiri')
    points = result + osm + first + small + mw
    regional = {'north': 12, 'west': 5, 'east': 14, 'yellow': 18, 'extra': 9, 'kcn': 6}
    for area, count in regional.items():
        brand = 'kfc' if area == 'kcn' else 'mcd'
        cases = list(read(FIELD / ('dec_' + area) / 'extra.csv', EXTRA))
        expect(len(cases) == count and all(p['brand'] == brand and p['country'] == 'CN'
                                           for p in cases), f'Check the {area} batch')
        points.extend(cases)
    paired = list(read(FIELD / 'dec_blank/extra.csv', EXTRA))
    expect(Counter(p['brand'] for p in paired) == dict(kfc=7, mcd=20)
           and all(p['country'] == 'CN' for p in paired), 'Mall pairs')
    world = list(read(FIELD / 'dec_global/extra.csv', EXTRA))
    additions = [r for r in world if r['action'] == 'add']
    expect(len(world) == 17 and Counter(p['brand'] for p in additions) == dict(kfc=15, mcd=1),
           'Global follow-up')
    locator = list(read(FIELD / 'dec_locator/extra.csv', EXTRA))
    expect(len(locator) == 28 and Counter(p['brand'] for p in locator) == dict(kfc=11, mcd=17)
           and all(p['action'] == 'add' for p in locator), 'Second pass over locator rows')
    island = list(read(FIELD / 'dec_mu/extra.csv', EXTRA))
    expect(len(island) == 13 and Counter(p['brand'] for p in island) == dict(kfc=8, mcd=5)
           and all(p['action'] == 'add' and p['country'] == 'MU' for p in island), 'Mauritius directories')
    return points + paired + additions + locator + island


def reconcile(candidates):
    by_ref = {row['review_id']: row.copy() for row in candidates}
    expect(len(by_ref) == len(candidates), 'Duplicate evidence identifier')
    for p, q in combinations(candidates, 2):
        if p['brand'] != q['brand'] or distance(p, q) >= 1:
            continue
        pair = {p['review_id'], q['review_id']}
        if pair == SEPARATE:
            expect({p['country'], q['country']} == {'TH'} and p['url'] != q['url']
                   and p['address'] != q['address'], 'Check the two motorway service areas')
        else:
            expect(pair == set(SAME), f'Review close pair {pair}')
    a, b = by_ref[SAME[0]], by_ref.pop(SAME[1])
    expect(a['country'] == b['country'] == 'DE' and a['brand'] == b['brand'] == 'kfc'
           and a['address'] == b['address'] == 'Marktstraße 20' and distance(a, b) < .09, 'Wiesbaden')
    a['reason'] += ' 同门牌的 OSM 餐厅点相距约 89 米，两处仅计一站，采用定位器坐标。'
    a['second_url'] = links(a['second_url'], b['second_url'])
    a['review_file'] = links(a['review_file'], b['review_file'])
    return sorted(by_ref.values(), key=lambda p: p['id'])


def xyz(points):
    lat, lon = np.radians([(float(p['lat']), float(p['lon'])) for p in points]).T
    return np.column_stack([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)])


def check_against_register(points):
    old = list(read(REV / 'stops.csv', COLUMNS))
    retired = {p['id'] for p in read(REV / 'remove.csv', REMOVE)}
    keys = {p['id'] for p in old} | retired
    expect(len({p['id'] for p in points}) == len(points), 'Repeated proposed ID')
    for p in points:
        evidence(p)
        expect(p['id'] not in keys and p['action'] == 'add' and addition_id(p) == p['id'], p['id'])
        expect(all((ROOT / name).is_file() for name in p['review_file'].split('|')), p['review_file'])
    for b in ('kfc', 'mcd'):
        previous = [p for p in old if p['brand'] == b]
        new = [p for p in points if p['brand'] == b]
        _, indices = cKDTree(xyz(previous)).query(xyz(new))
        for p, j in zip(new, indices):
            q = previous[j]
            if distance(p, q) <= .5:
                # Honduras: disjoint malls. Colombo: two ordering pages, one in
                # Havelock City Mall, the other at no. 137. Audit both distances.
                separate = {('add-b63a4d96662fe', 'k-e8aff26c44bb2'): (.44, .45),
                            ('add-4b4ba7c5133b2', 'k-36b81a7b08f6c'): (.494, .495),
                            # Distinct addresses in Durban, Prague and Grugliasco,
                            # and a separate Kosher outlet in Abasto, Buenos Aires.
                            ('add-ecc1123c58c67', 'k-5e01dc2240108'): (.487, .488),
                            ('add-facb8b9b04051', 'k-7a3996d09900c'): (.130, .131),
                            ('add-94174555ecad8', 'm-18f69b9ad0a26'): (.250, .251),
                            ('add-cb49ac0f78a85', 'm-65f6936448ba1'): (.052, .053),
                            # Tribeca food court vs the separate drive-through building.
                            ('add-6832341395909', 'm-e0f1c1b6cd180'): (.231, .232)}
                lo, hi = separate.get((p['id'], q['id']), (0, 0))
                expect(lo < distance(p, q) < hi, f"Reassess {p['id']} vs {q['id']}")


def december_27():
    """Rebuild the v1.6.1 delta before the next directory sweep."""

    points = reconcile(proposed())
    check_against_register(points)
    removed = list(read(FIELD / 'dec_duplicates/review.csv', REMOVE))
    retired = {r['id'] for r in removed}
    kept = {r['same_as'] for r in removed}
    expect(len(retired) == len(removed) == 31 and not retired & kept, 'Review paired withdrawals')
    for p in removed:
        expect(p['action'] == 'omit' and p['same_as'], 'Unexpected unpaired withdrawal')
        evidence(p)
    shared = list(read(FIELD / 'dec_address/remove.csv', REMOVE))
    expect([(r['id'], r['same_as'], r['action']) for r in shared] ==
           [('k-6e24547387b91', 'k-4f8212db439d8', 'omit')], 'Milan address review')
    evidence(shared[0])
    removed.extend(shared)
    kitchens = list(read(FIELD / 'dec_uk/review.csv', REMOVE))
    expect(len(kitchens) == 4 and len({q['id'] for q in kitchens} - retired - kept) == 4, 'UK withdrawals')
    for p in kitchens:
        expect(p['action'] == 'omit' and not p['same_as'], 'Delivery kitchen is a distinct premises')
        evidence(p)
    removed.extend(kitchens)
    usa = list(read(FIELD / 'dec_us/remove.csv', REMOVE))
    expect(len(usa) == 13 and sum(bool(p['same_as']) for p in usa) == 3, 'US withdrawals')
    for p in usa:
        evidence(p)
        expect(p['action'] == 'omit', 'US withdrawal action')
    removed.extend(usa)
    closed = list(read(FIELD / 'dec_id/remove.csv', REMOVE))
    expect(len(closed) == 6 and all(p['action']=='omit' and not p['same_as'] for p in closed),
           'Indonesia store closures')
    closed_set = {p['id'] for p in closed}
    for p in read(FIELD / 'dec_pairs/review.csv', ['first', 'second', 'decision']):
        if p['decision'] == 'closed':
            expect({p['first'], p['second']} <= closed_set, 'Unpaired closure')
    for p in closed:
        evidence(p)
    removed.extend(closed)
    edits = list(read(FIELD / 'dec_border/extra.csv', EXTRA))
    replacements = list(read(FIELD / 'dec_border/remove.csv', REMOVE))
    expect(len(edits) == len(replacements) == 9 and all(r['action'] == 'edit'
            for r in edits + replacements), 'Border corrections')
    col = list(read(FIELD / 'dec_co/extra.csv', EXTRA))
    withdrawals = list(read(FIELD / 'dec_co/remove.csv', REMOVE))
    expect(len(col) == 10 and len(withdrawals) == 14 and all(p['action'] == 'edit' for p in col)
           and {p['id'] for p in withdrawals if p['action'] == 'omit'} ==
           {'k-ac1d7fca82ca3', 'k-f3cdd798527a4', 'k-c4aa9908cec30', 'k-ab5b34c62e5d5'},
           'Colombia corrections')
    locations = list(read(FIELD / 'dec_pairs/extra.csv', EXTRA))
    pair_withdrawals = list(read(FIELD / 'dec_pairs/remove.csv', REMOVE))
    expect(len(locations) == 5 and all(p['action']=='edit' for p in locations)
           and sum(p['action']=='omit' and bool(p['same_as']) for p in pair_withdrawals)==35,
           'Upstream pair review')
    venues = [p for p in read(FIELD / 'dec_global/extra.csv', EXTRA) if p['action'] == 'edit']
    removals = list(read(FIELD / 'dec_global/remove.csv', REMOVE))
    expect(len(venues) == 1 and Counter(r['action'] for r in removals) == dict(omit=10, edit=1)
           and sum(bool(p['same_as']) for p in removals) == 2, 'Global identity corrections')
    edits.extend(venues)
    replacements.extend(removals)
    edits.extend(locations)
    replacements.extend(pair_withdrawals)
    edits.extend(col)
    replacements.extend(withdrawals)
    aliases = list(read(FIELD / 'dec_identity/remove.csv', REMOVE))
    details = list(read(FIELD / 'dec_identity/extra.csv', EXTRA))
    expect(Counter(p['action'] for p in aliases) == dict(omit=56, edit=5)
           and sum(bool(p['same_as']) for p in aliases) == 56 and len(details) == 5
           and all(p['action'] == 'edit' for p in details), 'Shop number and branch page review')
    replacements.extend(aliases)
    edits.extend(details)
    for r in edits + replacements:
        evidence(r)
    expect({p['id'] for p in edits} == {p['id'] for p in replacements if p['action'] == 'edit'}, 'Unpaired edits')
    points = sorted(points + edits, key=lambda p: p['id'])
    removed = sorted(removed + replacements, key=lambda p: p['id'])
    expect(len({p['id'] for p in removed}) == len(removed), 'Two batches remove the same ID')
    retired = {p['id'] for p in removed if p['action'] == 'omit'}
    expect(not retired.intersection(p['same_as'] for p in removed), 'Retired ID used as successor')
    previous = {p['id']: p for p in read(REV / 'stops.csv', COLUMNS)}
    for p in edits:
        expect(all(p[k] == previous[p['id']][k] for k in ('brand', 'lat', 'lon')), p['id'])
    for p in points + removed:
        expect(all((ROOT / name).is_file() for name in p['review_file'].split('|')), p['review_file'])
    return points, removed


def december_29():
    """Read only the reviewed deltas to v1.8.1; a pointer in another audit is not an addition."""
    updates, withdrawals = [], []
    for name, adds, edits, moves, omitted in (
        ('planet', 11, 0, 1, 0), ('szm', 6, 0, 1, 0), ('mexico_id', 0, 0, 0, 11),
        ('cross', 2, 4, 0, 0), ('binjiang', 3, 0, 0, 0), ('sites', 431, 0, 0, 0),
        ('direct', 6, 0, 0, 0), ('near', 1, 0, 20, 9),
        ('coast', 33, 2, 0, 0), ('italia', 13, 0, 0, 7),
    ):
        folder = FIELD / ('dec_' + name)
        incoming = list(read(folder / 'extra.csv', EXTRA)) if adds + edits + moves else []
        outgoing = list(read(folder / 'remove.csv', REMOVE)) if edits + moves + omitted else []
        expect(Counter(r['action'] for r in incoming) == Counter(add=adds, edit=edits, move=moves)
               and Counter(r['action'] for r in outgoing) == Counter(omit=omitted, edit=edits, move=moves)
               and all(p['id'] == addition_id(p) for p in incoming if p['action'] == 'add')
               and {(r['id'], r['action']) for r in incoming if r['action'] != 'add'} ==
                   {(r['id'], r['action']) for r in outgoing if r['action'] != 'omit'}, name)
        expect(all(r['same_as'] for r in outgoing if r['action'] == 'omit'), name)
        updates.extend(incoming)
        withdrawals.extend(outgoing)
    return updates, withdrawals


def december_31():
    """Read three independently audited batches relative to the immutable v1.9.0 roster."""
    added = []
    for name, expected in (('host', {'kfc': 224}), ('shvenues', {'kfc': 5, 'mcd': 12}),
                           ('centres', {'kfc': 14, 'mcd': 7})):
        records = list(read(FIELD / f'dec_{name}/extra.csv', EXTRA))
        expect(Counter(p['brand'] for p in records) == expected and all(
            p['action'] == 'add' and addition_id(p) == p['id'] for p in records), name)
        added.extend(records)
    held = list(read(FIELD / 'dec_centres/remove.csv', REMOVE))
    expect([(p['id'], p['action'], p['same_as']) for p in held] ==
           [('m-a6ed83b6d1f6f', 'omit', '')], 'Dalma Mall unresolved old point')
    return added, held


def year_end():
    """Reconcile the late locator and counter audits against the 1.9.1 roster."""
    updates, drops = [], []
    for batch, adds, moves, edits, omitted in (
        ('locator26', 177, 11, 0, 0), ('japan', 1, 1, 8, 19),
        ('shopfront', 21, 0, 0, 0), ('counter', 28, 0, 0, 0)
    ):
        folder = FIELD / ('dec_' + batch)
        additions = list(read(folder / 'extra.csv', EXTRA))
        removals = list(read(folder / 'remove.csv', REMOVE)) if moves + edits + omitted else []
        expect(Counter(p['action'] for p in additions) == Counter(add=adds, move=moves, edit=edits)
               and Counter(p['action'] for p in removals) == Counter(omit=omitted, move=moves, edit=edits)
               and {(p['id'], p['action']) for p in additions if p['action'] != 'add'} ==
                   {(p['id'], p['action']) for p in removals if p['action'] != 'omit'}
               and all(p['id'] == addition_id(p) for p in additions if p['action'] == 'add'), batch)
        updates.extend(additions)
        drops.extend(removals)
    expect(Counter(p['brand'] for p in updates if p['action'] == 'add') == {'kfc': 48, 'mcd': 179}
           and Counter(p['id'][0] for p in drops if p['action'] == 'omit') == {'k': 4, 'm': 15},
           'Year-end brand deltas')
    return updates, drops


def build(folder, write=False):
    points, removed = december_27()
    review = FIELD / 'dec_stores'
    later = list(read(review / 'extra.csv', EXTRA))
    withdrawn = list(read(review / 'remove.csv', REMOVE))
    later.extend(read(FIELD / 'dec_venues/extra.csv', EXTRA))
    withdrawn.extend(read(FIELD / 'dec_venues/remove.csv', REMOVE))
    later.extend(read(FIELD / 'dec_recheck/extra.csv', EXTRA))
    gallery = list(read(FIELD / 'dec_gallery_m/extra.csv', EXTRA))
    shifted = list(read(FIELD / 'dec_gallery_m/remove.csv', REMOVE))
    expect([(p['id'], p['action']) for p in shifted] == [('m-3828bbfff262b', 'move')]
           and len(gallery) == 24 and all(p['action'] == 'move' if p['id'] == shifted[0]['id']
           else p['action'] == 'add' and p['id'] == addition_id(p) for p in gallery), 'Gongbei')
    later.extend(gallery)
    withdrawn.extend(shifted)
    zhuhai = list(read(FIELD / 'dec_zhuhai/extra.csv', EXTRA))
    labels = list(read(FIELD / 'dec_zhuhai/remove.csv', REMOVE))
    expect(len(zhuhai) == len(labels) == 2 and all(r['action'] == 'edit' for r in labels + zhuhai)
           and {p['id'] for p in zhuhai} == {p['id'] for p in labels}, 'Zhuhai market labels')
    later.extend(zhuhai)
    withdrawn.extend(labels)
    for batch, expected in [('dec_gallery_k', 19), ('dec_satara', 13), ('dec_brazil', 26)]:
        additions = list(read(FIELD / batch / 'extra.csv', EXTRA))
        expect(len(additions) == expected and all(r['action'] == 'add' and
               r['id'] == addition_id(r) for r in additions), batch)
        later.extend(additions)
    mexico = list(read(FIELD / 'dec_mexico/extra.csv', EXTRA))
    former = list(read(FIELD / 'dec_mexico/remove.csv', REMOVE))
    expect(Counter((r['brand'], r['action']) for r in mexico) == {
        ('kfc', 'add'): 13, ('mcd', 'add'): 3, ('kfc', 'move'): 2}
        and {(p['id'], p['action']) for p in former} == {
            ('m-51f9b63209785', 'omit'), ('k-17f6a3085a1f7', 'move'), ('k-cb45644c169f3', 'move')}
        and all(p['id'] == addition_id(p) for p in mexico if p['action'] == 'add')
        and {p['id'] for p in mexico if p['action'] == 'move'} ==
            {p['id'] for p in former if p['action'] == 'move'}, 'Mexico DENUE decisions')
    aliases = list(read(FIELD / 'dec_mexico/retired.csv', REMOVE))
    expect(len(aliases) == 18 and all(p['action'] == 'omit' for p in aliases)
           and {r['id'] for r in aliases if not r['same_as']} == {'m-da1edbf320eba'}
           and len({p['same_as'] for p in aliases if p['same_as']}) == 16, 'Mexico identities')
    withdrawn.extend(aliases)
    later.extend(mexico)
    withdrawn.extend(former)
    updates, removals = december_29()
    later.extend(updates)
    withdrawn.extend(removals)
    updates, removals = december_31()
    later.extend(updates)
    withdrawn.extend(removals)
    updates, removals = year_end()
    later.extend(updates)
    withdrawn.extend(removals)
    # All batches are relative to the film register. An earlier change may
    # not be silently superseded, even when the later row uses the same ID.
    first = {p['id'] for p in points + removed}
    expect(not first.intersection(p['id'] for p in later + withdrawn), 'Conflicting December reviews')
    points = sorted(points + later, key=lambda p: p['id'])
    removed = sorted(removed + withdrawn, key=lambda p: p['id'])
    for rows in (points, removed):
        expect(len({r['id'] for r in rows}) == len(rows), 'Repeated change')
    expect({r['id'] for r in removed if r['action'] != 'omit'} ==
           {r['id'] for r in points if r['action'] != 'add'}, 'Unpaired location correction')
    retired = {p['id'] for p in removed if p['action'] == 'omit'}
    expect(not retired.intersection(r['same_as'] for r in removed), 'Retired successor')
    for p in later + withdrawn:
        evidence(p)
        expect(all((ROOT / f).is_file() for f in p['review_file'].split('|')), p['id'])
    deliver(folder / 'extra.csv', csv_bytes(EXTRA, points), write)
    deliver(folder / 'remove.csv', csv_bytes(REMOVE, removed), write)
    print('Changes:', dict(Counter(p['action'] for p in points + [r for r in removed if r['action'] == 'omit'])))
    print('Additions:', dict(Counter(p['brand'] for p in points if p['action'] == 'add')))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    cli.add_argument('--folder', type=Path, default=DEST)
    args = cli.parse_args()
    build(args.folder, args.write)
