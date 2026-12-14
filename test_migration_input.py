import json
from pathlib import Path
import subprocess
import sys
import unittest

class InputCoverage(unittest.TestCase):
    def run_check(self, a, b, *flags, listing='after'):
        return subprocess.run([sys.executable, '-B', '-S', 'migration.py', a, b,
            'migration-matches_'+listing+'.synthetic.txt', '--origin', 'synthetic',
            *flags], cwd=Path(__file__).parent, capture_output=True, text=True, timeout=10)

    def test_default_subset(self):
        r=self.run_check('partial-a.build','partial-b.build')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['after']['excluded'],{'unsupported_source':1})

    def test_neither_side_may_skip(self):
        for a,b,bad in [('partial-a.build','demo-b.build','partial-a.build'),
                        ('demo-a.build','partial-b.build','partial-b.build')]:
            r=self.run_check(a,b,'--reject-skips','--require-changed-link','/demo/out')
            self.assertEqual((r.returncode,r.stdout),(2,''))
            self.assertIn(bad+' line 3: unsupported_source',r.stderr)

    def test_covered_match_and_mismatch(self):
        for which,rc in [('after',0),('before',1)]:
            r=self.run_check('demo-a.build','demo-b.build','--reject-skips',
                '--require-changed-link','/demo/out',listing=which)
            self.assertEqual(r.returncode,rc,r.stderr)
            self.assertEqual(json.loads(r.stdout)['checks'][0]['outcome'],'matches_'+which)
