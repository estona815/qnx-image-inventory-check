import json
from pathlib import Path
import subprocess
import sys
import unittest


class NonLinkTest(unittest.TestCase):
    def run_cli(self, *paths, listing='redirect.synthetic.txt', text='/etc/hosts=hosts\n/etc/services=services'):
        cmd = [sys.executable, '-B', 'image_inventory.py', '-', '--summary', '--reject-skips']
        if listing:
            cmd.extend(['--listing', listing, '--listing-origin', 'synthetic'])
        for path in paths:
            cmd.extend(['--require-nonlink', path])
        return subprocess.run(cmd, cwd=Path(__file__).parent, text=True, input=text, capture_output=True)

    def test_target_scope(self):
        for paths in [(), ('/etc/services',)]:
            r = self.run_cli(*paths)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)['listing']['matched'], 2)
        for paths in [('/etc/hosts',), ('/etc/services','/etc/hosts','/etc/hosts')]:
            r = self.run_cli(*paths)
            self.assertEqual(r.returncode, 1, r.stderr)
            result = json.loads(r.stdout)['listing']
            self.assertEqual(result['matched'], 1)
            self.assertEqual(result['require_nonlink'], sorted(set(paths)))
            self.assertEqual(result['differences'], [dict(target='/etc/hosts', line=1,
                             status='unexpected_link', observed='/tmp/hosts')])

    def test_invalid_policy_has_no_verdict(self):
        for opts in [dict(text='[type=link] /etc/hosts=/tmp/hosts'),dict(text='[+optional] /etc/hosts=hosts'),
                     dict(text='/etc/other=other'),dict(listing=None),dict(listing='incomplete.synthetic.txt')]:
            r = self.run_cli('/etc/hosts', **opts)
            self.assertEqual((r.returncode, r.stdout), (2,''), r.stderr)

    def test_corrected_and_absent(self):
        r = self.run_cli('/etc/hosts', listing='corrected.synthetic.txt')
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli('/missing', text='/missing=local')
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(json.loads(r.stdout)['listing']['differences'][0]['status'], 'absent')
