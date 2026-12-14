"""Read-only comparison of explicit placements in two QNX buildfiles."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from image_inventory import parse_buildfile

def scan(path, *, reject_skips=False):
    raw = path.read_bytes()
    rows, skipped = parse_buildfile(raw.decode('utf-8-sig'))
    if reject_skips:
        for line, reason in skipped:
            if reason != "global_attributes":
                raise ValueError(f"{path.name} line {line}: {reason}. Cannot confirm input coverage.")
    if not rows:
        raise ValueError("No supported explicit placements in " + path.name)
    return rows, dict(sha256=hashlib.sha256(raw).hexdigest(), targets=len(rows),
                      excluded=dict(Counter(reason for _, reason in skipped)))

def compare(before, after, *, reject_skips=False):
    a, old = scan(before, reject_skips=reject_skips)
    b, new = scan(after, reject_skips=reject_skips)
    shared = a.keys() & b.keys()
    changes = []
    for target in sorted(shared):
        fields = [k for k in ('source','kind','optional')
                  if getattr(a[target], k) != getattr(b[target], k)]
        if fields:
            changes.append(dict(target=target, fields=fields,
                                before=asdict(a[target]), after=asdict(b[target])))
    return dict(scope="Explicit declarations only. No image or hardware check.",
                before=old, after=new, shared=len(shared), changed=changes,
                removed=[asdict(a[k]) for k in sorted(a.keys()-b.keys())],
                added=[asdict(b[k]) for k in sorted(b.keys()-a.keys())])

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('before','after'):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    try:
        result = compare(args.before,args.after)
    except (ValueError,OSError) as exc:
        cli.exit(2,str(exc)+'\n')
    print(json.dumps(result,indent=2))
