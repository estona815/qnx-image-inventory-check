"""Test synthetic scenarios against pinned source declarations."""
from pathlib import Path
import sys, hashlib, subprocess, json
from replay import pins
root=Path(__file__).resolve().parent
if len(sys.argv)!=3:
    raise SystemExit('Supply the Pi 4 and Pi 5 buildfiles, in that order')
files=[Path(s).resolve() for s in sys.argv[1:]]
if [hashlib.sha256(f.read_bytes()).hexdigest() for f in files]!=pins:
    raise SystemExit('Input revisions differ from BOARDS.md')
for name,expected,code,observed in [
 ('console-before.synthetic.txt','matches_before',1,'/dev/ser1'),
 ('corrected.synthetic.txt','matches_after',0,'/dev/ser10'),
 ('rpi5-excerpt.synthetic.dumpifs.txt','other_destination',1,'/dev/mock-uart')]:
    p=subprocess.run([sys.executable,'-B','-S',str(root/'migration.py'),*map(str,files),
                      str(root/name),'--origin','synthetic','--require-changed-link','/dev/console'],capture_output=True,text=True,timeout=10)
    if p.returncode!=code:raise SystemExit('Unexpected status for '+name)
    report=json.loads(p.stdout)
    if report.get('required_changed_links')!=['/dev/console']:
        raise SystemExit('Expected console coverage')
    item,=report['checks']
    if (item['target'],item['before']['line'],item['after']['line'],item['observed'],item['outcome'])!=(
        '/dev/console',155,122,observed,expected):raise SystemExit('Unexpected evidence for '+name)
    print(name,observed,expected,'exit',code)
