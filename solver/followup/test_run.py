"""Small synthetic delta, including a replacement across the date line."""

import json
import os
from pathlib import Path
import tempfile
import unittest

from solver.followup import run


class Followup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        data = self.data = Path(temp.name)
        changes = self.changes = data / 'delta'
        changes.mkdir()
        (data / 'revised/bounds').mkdir(parents=True)
        header = 'id,brand,lat,lon\n'
        for folder in ['updates', 'records', 'revised']:
            (data / folder).mkdir(exist_ok=True)
            (data / folder / 'extra.csv').write_text(header)
        names = ['kfc', 'mcd'] * 4
        lng = [174, 176, 177, 178, 179, -180, -179, -178]
        (data / 'stores.csv').write_text(
            header + ''.join(f'{i},{b},0,{lng[i]}\n' for i, b in enumerate(names)))
        (changes / 'remove.csv').write_text('id\n2\n7\n')
        (changes / 'extra.csv').write_text(header + '7,mcd,0,-177\nx,kfc,0,180\n')
        self.tables = run.inputs(data, changes)
        for b in run.revise.BRANDS:
            _, old, _ = run.edition(self.tables, b)
            (data / f'revised/{b}.csv').write_text('id\n' + ''.join(p['id']+'\n' for p in old))
            n = len(old)
            proof = dict(n=n, brand=b, method=run.local.METHOD,
                         input_sha256=run.revise.digest(run.revise.canonical(old)),
                         prices_cm=[0]*n, combs=[], groups=[], path_cuts=[],
                         tree_edges=[j for i in range(n-1) for j in [i, i+1]])
            (data / f'revised/bounds/{b}.json').write_text(json.dumps(proof))

    def test_order(self):
        rows, _, gone = run.edition(self.tables, 'both')
        self.assertEqual(gone, {2, 7})
        self.assertEqual([p['id'] for p in rows], list('0134567x'))
        self.assertEqual(rows[-2]['lon'], '-177')

    def test_single_delta(self):
        add_only = self.data / 'add'
        add_only.mkdir()
        (add_only / 'extra.csv').write_text('id,brand,lat,lon,source\ny,kfc,1.2000,-179,test\n')
        tables = run.inputs(self.data, add_only)
        rows, _, gone = run.edition(tables, 'kfc')
        self.assertEqual(gone, set())
        self.assertEqual(rows[-1], dict(id='y', brand='kfc', lat='1.2000', lon='-179'))
        drop_only = self.data / 'drop'
        drop_only.mkdir()
        (drop_only / 'remove.csv').write_text('id\n0\n')
        rows, _, gone = run.edition(run.inputs(self.data, drop_only), 'both')
        self.assertEqual(gone, {0})
        self.assertEqual(len(rows), 7)

    def test_invalid(self):
        for extra in ['0,kfc,0,1', '7,kfc,0,1', 'x,other,0,1', 'x,kfc,91,1', 'x,kfc,0,NaN']:
            (self.changes / 'extra.csv').write_text('id,brand,lat,lon\n' + extra + '\n')
            with self.assertRaises(ValueError):
                run.inputs(self.data, self.changes)
        for removal in ['2\n2', 'missing']:
            (self.changes / 'remove.csv').write_text(f'id\n{removal}\n')
            with self.assertRaisesRegex(ValueError, 'removal'):
                run.inputs(self.data, self.changes)

    def test_replay(self):
        target = self.data / 'output'
        tools = Path(os.environ.get('FOLLOWUP_TOOLS', self.data))
        if tools == self.data:
            run.compile_tools(tools, False)

        def invoke(*opts):
            return run.run(run.parse(['--data', str(self.data), '--changes', str(self.changes),
                                      '--output', str(target), '--tools', str(tools), *opts]))

        reports = {b: invoke('--brand', b)[b] for b in run.revise.BRANDS}
        summary = invoke('--summarize')
        self.assertEqual(summary, invoke('--verify'))
        self.assertEqual(summary['both'], reports['both'])
        records = [json.loads(s) for s in (target / 'audit.jsonl').read_text().splitlines()]
        self.assertEqual(records[-1]['both']['sites'], 7)
        self.assertEqual(records[-1]['both']['stops'], 8)
        # Refine on the replacement coordinates and keep both antimeridian IDs.
        from solver.refine_path import run as region
        refined = self.data / 'refined'
        options = region.parse(['--data', str(self.data), '--changes', str(self.changes),
                                '--engine', str(tools / 'search'), '--source', str(target),
                                '--output', str(refined), '--fieldcheck', '--brand', 'both',
                                '--scales', '0', '--width', '8', '--seed', '722'])
        region.run(options)
        with self.assertRaisesRegex(ValueError, 'fresh output'):
            region.run(options)
        from solver.revised_path.audit import verify
        rows, old, gone = run.edition(self.tables, 'both')
        seed = run.initial(self.data, 'both', rows, old, gone)
        replay = verify(refined / 'both.csv', {r['id']: r for r in rows}, seed)
        self.assertEqual((replay['stops'], replay['sites']), (8, 7))
        self.assertLessEqual(float(replay['route_interval_km'][1]),
                             float(summary['both']['route_ceiling_km']) + 1e-6)
        renewed = self.data / 'renewed'
        args = ['--data', str(self.data), '--changes', str(self.changes), '--tools', str(tools),
                '--output', str(renewed), '--brand', 'mcd']
        improved = run.run(run.parse([*args, '--resume', str(target), '--polish', '1']))
        self.assertEqual(improved, run.run(run.parse([*args, '--verify'])))
        self.assertEqual(improved['mcd']['route_sha256'], summary['mcd']['route_sha256'])
        self.assertGreaterEqual(float(improved['mcd']['lower_km']), float(summary['mcd']['lower_km']))
        for name in ['extra.csv', 'remove.csv']:
            (target / name).write_bytes((self.changes / name).read_bytes())
        fresh = self.data / 'newer'
        fresh.mkdir()
        (fresh / 'extra.csv').write_text(
            'id,brand,lat,lon\ny,kfc,0,176\nx,kfc,0,180\n7,mcd,0,-176\n')
        (fresh / 'remove.csv').write_text('id\n7\n')
        changed = ['--data', str(self.data), '--changes', str(fresh), '--tools', str(tools),
                   '--output', str(self.data / 'rebased'), '--brand', 'both']
        report = run.run(run.parse([*changed, '--basis', str(target)]))
        self.assertEqual(report['both']['n'], 10)
        self.assertEqual(report, run.run(run.parse([*changed, '--verify'])))
        with self.assertRaises(FileExistsError):
            invoke()
        (target / 'bounds.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Stale audit'):
            invoke('--verify')
        route = target / 'mcd.csv'
        route.write_text(route.read_text().replace('\n1,', '\n2,', 1))
        with self.assertRaisesRegex(ValueError, 'Position mismatch'):
            invoke('--brand', 'mcd', '--verify')
        f = target / 'bounds/kfc.json'
        doc = json.loads(f.read_bytes())
        doc['lower_cm'] += 1
        f.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, 'differs from replay'):
            invoke('--brand', 'kfc', '--verify')
