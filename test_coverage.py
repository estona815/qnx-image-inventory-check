import json
from pathlib import Path
import subprocess
import sys
import unittest

class CoverageTest(unittest.TestCase):
    def scan(self, text, *options, listing='corrected.synthetic.txt'):
        cmd=[sys.executable,'-B','image_inventory.py','-',*options]
        if listing:
            cmd.extend(['--listing',listing,'--listing-origin','synthetic'])
        return subprocess.run(cmd,cwd=Path(__file__).parent,input=text,
                              capture_output=True,text=True)

    def test_partial_result_is_opt_in_rejected(self):
        text='/etc/hosts=hosts\n/manual="local copy"\n'
        normal=self.scan(text)
        self.assertEqual(normal.returncode,0)
        self.assertEqual(json.loads(normal.stdout)['listing']['matched'],1)
        for listing in (None,'corrected.synthetic.txt'):
            for opts in ([],['--summary']):
                result=self.scan(text,'--reject-skips',*opts,listing=listing)
                self.assertEqual((result.returncode,result.stdout),(2,''))
                self.assertIn('Line 2: unsupported_source',result.stderr)

    def test_multiple_skips_report_first_line_and_total(self):
        r=self.scan('# heading\n/etc/hosts=hosts\n[type=dir] /tmp\nimplicit\n','--reject-skips')
        self.assertEqual((r.returncode,r.stdout),(2,''))
        self.assertIn('Line 3: directory. Skipped statements: 2',r.stderr)

    def test_applied_defaults_and_differences(self):
        for name,expected in [('hosts',0),('absent',1)]:
            r=self.scan('[prefix=etc]\n'+name+'=host\n','--reject-skips')
            self.assertEqual(r.returncode,expected,r.stderr)
            self.assertEqual(json.loads(r.stdout)['listing']['matched'],1-expected)
