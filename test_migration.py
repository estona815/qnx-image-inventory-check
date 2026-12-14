"""Synthetic listing cases. No vendor tool or target required."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent

class MigrationTests(unittest.TestCase):
    def run_case(self, case, code, expected=None, same=False):
        p = subprocess.run([sys.executable, '-B', '-S', 'migration.py', 'demo-a.build',
            'demo-a.build' if same else 'demo-b.build', 'migration-'+case+'.synthetic.txt',
            '--origin','synthetic'], cwd=ROOT, capture_output=True, text=True, timeout=8)
        self.assertEqual(p.returncode,code,p.stderr)
        if code==2:
            self.assertFalse(p.stdout)
            self.assertIn(expected,p.stderr)
        else:
            report=json.loads(p.stdout)
            self.assertEqual(report['origin'],'synthetic')
            row,=report['checks']
            self.assertEqual(row['target'],'/demo/out')
            self.assertEqual((row['before']['line'],row['after']['line']),(2,1))
            self.assertEqual(row['outcome'],expected)
    def test_outcomes(self):
        for status in ['matches_before','matches_after','not_link','absent','other_destination']:
            with self.subTest(status=status):
                self.run_case(status,int(status!='matches_after'),status)
    def test_no_scope(self):
        self.run_case('matches_after',2,'No explicit links',True)
    def test_invalid(self):
        for name,reason in [('duplicate','Duplicate path'),('incomplete','Root-dirent'),('mount','mountpoint')]:
            with self.subTest(name=name):
                self.run_case(name,2,reason)

    def test_trailing_space_is_part_of_destination(self):
        self.run_case("trailing", 1, "other_destination")
