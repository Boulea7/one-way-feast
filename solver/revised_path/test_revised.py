"""Tiny revision/replay checks, including geometry on and across the dateline."""

import argparse
from contextlib import redirect_stdout
import csv
from decimal import Decimal
import io
import math
import os
from pathlib import Path
import tempfile
import unittest

from solver.revised_path.run import FIELDS, initial, load_changes, run
from solver.revised_path.audit import audit, no_pass_through, verify


def write(path, fields, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(values)


class Changes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.data = data = root / 'data'
        self.changes = change = root / 'changes'
        engine = os.environ.get('FEAST_ENGINE')
        self.options = argparse.Namespace(data=data, changes=change, output=root/'out',
                                          brand=None, verify=False, engine=engine, steps=2)
        rows = [(k, brand, 0, x) for k, brand, x in (
            ('a', 'kfc', 174), ('b', 'kfc', -176), ('c', 'kfc', 180), ('d', 'kfc', 176),
            ('e', 'mcd', -175), ('f', 'mcd', 179), ('g', 'mcd', 178), ('h', 'mcd', -174))]
        for path, group in [('stores.csv', rows[:6]), ('updates/extra.csv', rows[6:7]),
                            ('records/extra.csv', rows[7:])]:
            write(data / path, FIELDS, group)
        for brand, ids in [('kfc', 'abcd'), ('mcd', 'efgh'), ('both', 'abcdefgh')]:
            write(data/'records'/f'{brand}.csv', ['id'], [[k] for k in ids])
        write(change/'remove.csv', ['id', 'reason'], [('a', 'remove'), ('e', 'relocate')])
        write(change/'extra.csv', [*FIELDS, 'note'], [
            ('e', 'kfc', 0, -178, 'moved'), ('j', 'mcd', 0, -180, 'same site as c')])

    def test_rebuild_verify_and_reject_tampering(self):
        args = self.options
        with redirect_stdout(io.StringIO()):
            report = run(args)
            with self.assertRaises(ValueError):
                run(args)
            args.verify = True
            self.assertEqual(report, run(args))
        self.assertEqual(report['both']['stops'], 8)
        self.assertEqual(report['both']['sites'], 7)
        self.assertGreater(Decimal(report['both']['saved_interval_km'][0]), 0)
        for brand, expected in [('kfc', 'bcde'), ('mcd', 'fghj'), ('both', 'bcdefghj')]:
            self.assertEqual(report[brand]['geometry']['crossing_pairs'], 0)
            with (args.output / f'{brand}.csv').open() as f:
                self.assertCountEqual([r['id'] for r in csv.DictReader(f)], expected)
        args.brand = 'kfc'
        path = args.output/'kfc.csv'
        text = path.read_text()
        path.write_text(text.replace('seq,id,', 'seq,id,id,'))
        with self.assertRaisesRegex(ValueError, 'Wrong route columns'):
            run(args)
        path.write_text(text.replace('0.000000000', '1.000000000', 1))
        with self.assertRaisesRegex(ValueError, 'Bad leg'):
            run(args)

    def test_remove_only(self):
        change = self.changes / 'single'
        write(change/'remove.csv', ['id'], [['a'], ['b']])
        points, seed = initial(self.data, 'both', *load_changes(self.data, change))
        self.assertEqual(seed, list('cdefgh'))
        self.assertEqual(set(points), set(seed))

    def test_add_only(self):
        change = self.changes / 'single'
        write(change/'extra.csv', FIELDS, [('z', 'kfc', 0, -173)])
        points, seed = initial(self.data, 'both', *load_changes(self.data, change))
        self.assertEqual(seed, list('abcdefghz'))
        self.assertEqual(set(points), set(seed))

    def test_bad_changes(self):
        for ids in [('a', 'a'), ('unknown',), ('',)]:
            write(self.changes/'remove.csv', ['id'], [[k] for k in ids])
            with self.assertRaises(ValueError):
                load_changes(self.data, self.changes)
        write(self.changes/'remove.csv', ['id'], [])
        for row in [('b', 'kfc', 0, 0), ('z', 'kfc', 92, 0), ('z', 'kfc', 'nan', 0),
                    ('z', 'mcd', 89, 181), ('z', 'other', 0, 0)]:
            write(self.changes/'extra.csv', FIELDS, [row])
            with self.assertRaises(ValueError):
                load_changes(self.data, self.changes)
        with self.assertRaises(ValueError):
            load_changes(self.data, self.data/'unknown')

    def test_incomplete_old_route(self):
        write(self.data/'records'/'kfc.csv', ['id'], [['b'], ['c'], ['d']])
        with self.assertRaisesRegex(ValueError, 'Invalid v1.2.0'):
            initial(self.data, 'kfc', *load_changes(self.data, self.changes))

    def test_reject_crossing_and_return(self):
        path = self.data/'records'/'kfc.csv'
        points = {k: dict(lat=lat, lon=lon) for k, lat, lon in [
            ('a', -1, 179), ('b', 1, -179), ('c', 1, 179), ('d', -1, -179)]}
        write(path, ['seq', 'id', 'leg_km', 'total_km'],
              [[i+1, k, 0, 0] for i, k in enumerate(points)])
        with self.assertRaisesRegex(ValueError, 'geometry'):
            verify(path, points, list(points))
        points['c'] = points['a']
        with self.assertRaisesRegex(ValueError, 'Returned'):
            verify(path, points, list(points))

    def test_pass_through(self):
        coords = [(Decimal(0), Decimal(x)) for x in [179, -179, 180]]
        vectors = [audit.project(c) for c in coords]
        chords = [math.isqrt(audit.squared(a, b)) for a, b in zip(vectors, vectors[1:])]
        with self.assertRaisesRegex(ValueError, 'stop 3 on leg 1 to 2'):
            no_pass_through(coords, vectors, chords, [audit.arc(c, True) for c in chords])


if __name__ == '__main__':
    unittest.main()
