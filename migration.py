"""Compare explicit, changed link destinations with a plain QNX dumpifs listing."""
import argparse
import hashlib
import json
from pathlib import Path
from board_diff import compare
from image_inventory import clean_target
from compare_probe import index
from listing_probe import decode_listing


def audit(before, after, listing, origin, require_changed_link=(), *, reject_skips=False):
    required = sorted(set(require_changed_link))
    for name in required:
        if not clean_target(name).startswith('/'):
            raise ValueError('Expected absolute changed link path')
    change = compare(before, after, reject_skips=reject_skips)
    raw = listing.read_bytes()
    mount, entries = index(decode_listing(raw.decode('utf-8-sig')))
    if mount != '/':
        raise ValueError('Only mountpoint / is supported')
    checks = []
    for pair in change['changed']:
        old, new = pair['before'], pair['after']
        if old['kind'] != 'link' or new['kind'] != 'link' or 'source' not in pair['fields']:
            continue
        target = pair['target']
        row = entries.get(target[1:])
        actual = row[1] if row else None
        if row is None:
            outcome = 'optional_absent' if new['optional'] else 'absent'
        elif actual is None:
            outcome = 'not_link'
        elif actual == new['source']:
            outcome = 'matches_after'
        elif actual == old['source']:
            outcome = 'matches_before'
        else:
            outcome = 'other_destination'
        checks.append(dict(target=target, before=old, after=new, observed=actual,
                           outcome=outcome))
    missing = sorted(set(required) - {row['target'] for row in checks})
    if missing:
        raise ValueError('Required path outside changed-link comparison: ' + ', '.join(missing))
    # An empty comparison must never look like a successful migration.
    if not checks:
        raise ValueError('No explicit links with changed destinations to inspect')
    report = dict(scope='Changed explicit link destinations only. No boot or build provenance verdict.',
                reject_skips=reject_skips, origin=origin, listing_sha256=hashlib.sha256(raw).hexdigest(),
                before=change['before'], after=change['after'], checks=checks,
                outside_scope=dict(added=len(change['added']), removed=len(change['removed']),
                                   other_changed=len(change['changed'])-len(checks)))
    if required:
        report['required_changed_links'] = required
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','listing'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--origin', required=True, choices=('synthetic','operator-supplied'))
    parser.add_argument('--require-changed-link', action='append', default=[], metavar='PATH',
                        help='Require an absolute target in the changed-link comparison. Repeat as needed.')
    parser.add_argument('--reject-skips', action='store_true',
                        help='Stop on the first skipped non-global statement in either buildfile.')
    args = parser.parse_args()
    try:
        report = audit(args.before, args.after, args.listing, args.origin, args.require_changed_link,
                       reject_skips=args.reject_skips)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error)+'\n')
    print(json.dumps(report, indent=2))
    return int(any(row['outcome']!='matches_after' for row in report['checks']))


if __name__ == '__main__':
    raise SystemExit(main())
