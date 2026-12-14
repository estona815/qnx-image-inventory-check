import json, subprocess, sys, unittest
from pathlib import Path
class Coverage(unittest.TestCase):
    def check(self, rc, *paths, after='demo-b.build', listing='matches_after', before='two.build'):
        args=[sys.executable,'-B','-S','migration.py',before,after,'migration-'+listing+'.synthetic.txt','--origin','synthetic']
        for path in paths: args+=['--require-changed-link',path]
        p=subprocess.run(args,cwd=Path(__file__).parent,capture_output=True,text=True,timeout=8)
        self.assertEqual(p.returncode,rc,p.stderr)
        if rc==2:
            self.assertEqual(p.stdout,'')
            self.assertNotIn('Traceback',p.stderr)
            return p.stderr
        return json.loads(p.stdout)
    def test_subset(self):
        self.assertEqual(self.check(0)['outside_scope']['removed'],1)
        self.assertIn('/demo/console',self.check(2,'/demo/out','/demo/console'))
        self.assertIn('/demo/out',self.check(2,'/demo/out',after='demo-a.build'))
        self.assertIn('/etc/example',self.check(2,'/etc/example'))
    def test_paths(self):
        for path in ['demo/out','//demo/out','/demo/../out','/demo//out','/']:
            self.check(2,path)
        self.assertEqual(self.check(0,'/demo/out','/demo/out')['required_changed_links'],['/demo/out'])
    def test_listing_still_checked(self):
        self.check(1,'/demo/out',listing='matches_before')
        self.assertEqual(self.check(1,'/demo/out',after='optional.build',listing='absent')['checks'][0]['outcome'],'optional_absent')
