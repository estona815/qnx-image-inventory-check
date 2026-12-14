"""Run the actual migration CLI on synthetic fixtures. Requires only Python."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def compare(before, listing, required, code, observed=None):
    args = [sys.executable, '-B', 'migration.py', before, 'demo-b.build',
            'migration-' + listing + '.synthetic.txt', '--origin', 'synthetic']
    if required:
        args += ['--require-changed-link', required]
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=15)
    if proc.returncode != code:
        raise ValueError(f'Expected exit {code}, got {proc.returncode}. {proc.stderr}')
    if code == 2:
        if proc.stdout or proc.stderr.strip() != 'Required path outside changed-link comparison: ' + required:
            raise ValueError('Expected a specific coverage refusal')
        print(f'  {code}  STOP    {required} was not compared. No success report.')
        return
    report = json.loads(proc.stdout)
    row, = report['checks']
    if (report['origin'], row['target'], row['before']['source'], row['after']['source'],
        row['observed'], row['outcome'], report['outside_scope']['removed']) != (
        'synthetic', '/demo/out', '/demo/first', '/demo/second', observed, listing, int(before == 'two.build')):
        raise ValueError('Unexpected comparison. Inspect migration.py output.')
    print(f"  {code}  {'REVIEW' if code else 'MATCH ':6}  {row['target']} -> {observed}"
          f"    removed outside scope = {report['outside_scope']['removed']}")


def main():
    print('Synthetic listings | expected /demo/out -> /demo/second')
    print('Would checking only that the path exists catch an old destination?')
    compare('demo-a.build', 'matches_before', '/demo/out', 1, '/demo/first')
    compare('demo-a.build', 'matches_after', '/demo/out', 0, '/demo/second')
    print('Same inputs below. Only the second check requires /demo/console.')
    compare('two.build', 'matches_after', None, 0, '/demo/second')
    compare('two.build', 'matches_after', '/demo/console', 2)
    print('All four responses reproduced. No claim about board boot or image provenance.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        sys.exit(f'Demo not reproduced. {exc}')
