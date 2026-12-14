"""Compare a saved migration report with a fresh run under caller-selected policy."""
import argparse
import json
from pathlib import Path
from migration import audit


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate report key: " + key)
        result[key] = value
    return result


def canonical(data):
    return json.dumps(data, sort_keys=True, allow_nan=False)


def replay(report, before, after, listing, origin, required=(), strict=False):
    saved = json.loads(report.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(saved, dict):
        raise ValueError("Expected a JSON report object")
    if type(saved.get("reject_skips")) is not bool:
        raise ValueError("Missing or invalid reject_skips. Keep the old report and generate a new one under the intended policy.")
    fresh = audit(before, after, listing, origin, required, reject_skips=strict)
    if saved["reject_skips"] != strict:
        raise ValueError("Coverage policy differs (reject_skips). Regenerate under the intended policy.")
    if canonical(saved) != canonical(fresh):
        changed = [key for key in sorted(saved.keys() | fresh.keys())
                   if key not in saved or key not in fresh
                   or canonical(saved[key]) != canonical(fresh[key])]
        raise ValueError("Report differs in " + ", ".join(changed))
    return all(row["outcome"] == "matches_after" for row in fresh["checks"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("report", "before", "after", "listing"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--origin", required=True, choices=("synthetic", "operator-supplied"))
    parser.add_argument("--require-changed-link", action="append", default=[])
    parser.add_argument("--reject-skips", action="store_true")
    args = parser.parse_args()
    try:
        ok = replay(args.report, args.before, args.after, args.listing, args.origin,
                    args.require_changed_link, args.reject_skips)
    except (ValueError, OSError, RecursionError) as error:
        parser.exit(2, "STOP: " + str(error) + "\n")
    print("REPRODUCED: " + ("MATCH" if ok else "REVIEW"))
    raise SystemExit(0 if ok else 1)
