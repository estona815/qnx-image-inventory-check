"""Run from any directory with Python 3.9+. Uses only the standard library."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SCANNER = ROOT / 'image_inventory.py'
BUILD = ROOT / 'third_party/qnx-rpi5/rpi5-placement-excerpt.build'


def run(label, path, expected_code, expected_count, expected_issues):
    args = [sys.executable, '-B', '-S', str(SCANNER), str(BUILD),
            '--listing', str(ROOT / path), '--listing-origin', 'synthetic', '--summary']
    result = subprocess.run(args, capture_output=True, encoding='utf-8', timeout=10)
    if result.returncode != expected_code:
        raise ValueError(f'{label}: expected exit {expected_code}, got {result.returncode}. {result.stderr}')
    if expected_code == 2:
        if result.stdout.strip() or 'Root-dirent' not in result.stderr:
            raise ValueError(f'{label}: expected a boundary error without an inventory result')
        print(f'{label} | exit 2 | no verdict, missing Root-dirent')
        return
    report = json.loads(result.stdout)
    listing = report['listing']
    issues = [(x['target'], x['status']) for x in listing['differences']]
    if (listing['matched'] != expected_count or issues != expected_issues
            or listing['origin'] != 'synthetic' or listing['optional_absent']):
        raise ValueError(f'{label}: unexpected inventory result {listing}')
    print(f"{label} | exit {expected_code} | {expected_count}/11 match | {len(issues)} differences")
    for row in listing['differences']:
        detail = ''
        if row['status'] == 'different_link_target':
            detail = f" (expected {row['expected']}, found {row['observed']})"
        print(f"  Line {row['line']:2d}  {row['target']:15}  {row['status']}{detail}")


def main():
    print('QNX 8.0 | Raspberry Pi 5 buildfile excerpt | synthetic text listings')
    run('1. Changed', 'rpi5-excerpt.synthetic.dumpifs.txt', 1, 8, [
        ('/dev/console', 'different_link_target'), ('/var/log', 'not_link'),
        ('/etc/pf.os', 'absent')])
    run('2. Corrected', 'corrected.synthetic.txt', 0, 11, [])
    run('3. Incomplete', 'incomplete.synthetic.txt', 2, None, [])
    print('All three expected outcomes reproduced. No board or IFS was tested.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        sys.exit(f'Demo check failed: {exc}')
