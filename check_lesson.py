"""Reproduce the examples with Python 3.9+. Offline, no SDK or third-party packages."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def require(condition, label):
    if not condition:
        raise ValueError(label)

def run(record, args):
    # Construct commands from known local fixtures, never execute tutorial text.
    command = 'python3 -B ' + ' '.join(args)
    require(record['cmd'] == command, 'Unexpected example command for ' + args[1])
    result = subprocess.run([sys.executable, '-I', '-B', '-S', '-c',
        'import sys,runpy;sys.path.insert(0, ".");sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")',
        *args], cwd=ROOT, capture_output=True, text=True, timeout=10)
    require(result.returncode == record['code'], 'Exit mismatch for ' + command)
    if result.returncode == 2:
        require(not result.stdout and result.stderr.strip(), 'Expected only a diagnostic for ' + command)
        expected = record.get('error', record.get('output', record.get('result')))
        require(result.stderr.strip() == expected, 'Diagnostic mismatch for ' + command)
        if 'report' in record:
            require(record['report'] is None, 'Unexpected report for ' + command)
    else:
        require(not result.stderr, 'Unexpected diagnostic for ' + command)
        expected = record['report'] if 'report' in record else json.loads(record.get('output', record.get('result')))
        require(json.loads(result.stdout) == expected, 'Report mismatch for ' + command)

def verify(text):
    def data(marker):
        require(text.count(marker)==1, 'Missing or repeated section ' + marker)
        return json.JSONDecoder().raw_decode(text.split(marker)[1])[0]
    inventory = data('const cases=')
    samples = data('const samples=')
    coverage = data('const runs=')
    files = ['redirect','corrected','incomplete']
    paths = ['', '/etc/dhcpcd.conf','/etc/hosts','/etc/netconfig','/etc/protocols','/etc/services','/etc/pf.os']
    require(set(inventory)==set(files), 'Inventory selection changed')
    for name in files:
        filename=name+'.synthetic.txt'
        lines=[' '.join(x.split()) for x in (ROOT/filename).read_text().splitlines()]
        require(set(inventory[name])==set(paths), 'Missing or unexpected policy for '+name)
        for path in paths:
            case=inventory[name][path]
            args=['image_inventory.py','third_party/qnx-rpi5/rpi5-placement-excerpt.build',
                  '--listing',filename,'--listing-origin','synthetic','--reject-skips','--summary']
            if path:
                args+=['--require-nonlink',path]
            require(case['lines'] and all(' '.join(x.split()) in lines for x in case['lines']), 'Sample row mismatch in '+name)
            run(case,args)
    print('Inventory and non-link policies agree.')
    keys=['matches_before','other_destination','matches_after','not_link','absent','incomplete','mount','duplicate']
    require([s['key'] for s in samples]==keys,'Migration examples changed')
    for case,key in zip(samples,keys):
        filename='migration-'+key+'.synthetic.txt'
        require(case['listing']==(ROOT/filename).read_text(), 'Listing mismatch in '+key)
        run(case,['migration.py','demo-a.build','demo-b.build',filename,'--origin','synthetic'])
    print('Migration checks agree.')
    args=['migration.py','two.build','demo-b.build','migration-matches_after.synthetic.txt','--origin','synthetic']
    require(len(coverage)==3, 'Coverage examples changed')
    for case,path in zip(coverage,['','/demo/out','/demo/console']):
        if path:
            args+=['--require-changed-link',path]
        run(case,args)
    print('Coverage checks agree. All 32 examples match the host programs.')

if __name__ == '__main__':
    try:
        verify((ROOT/'lesson.html').read_text(encoding='utf-8'))
    except (ValueError,KeyError,OSError,subprocess.TimeoutExpired) as exc:
        sys.exit('Verification failed. '+str(exc))
