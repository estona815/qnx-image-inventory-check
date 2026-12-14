"""Compare QNX dumpifs path inventories within the same image mountpoint."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from listing_probe import Listing, decode_listing

HEADER = re.compile(r"(?:^|\s)mountpoint=(\S+)")


def index(listing: Listing):
    mount = None
    entries = {}
    in_root = False
    for entry in listing.entries:
        if (entry.name == "Root-dirent" and entry.offset is None
                and entry.size is None and entry.link_target is None):
            if in_root or mount is None:
                raise ValueError("Expected one Root-dirent boundary after the image header")
            in_root = True
            continue
        if not in_root:
            if entry.name.split(maxsplit=1)[0] == "Image-header":
                found = HEADER.findall(entry.name)
                if mount is not None or len(found) != 1:
                    raise ValueError("Expected exactly one image mountpoint")
                mount = found[0]
            continue
        if entry.name in entries:
            raise ValueError(f"Duplicate path: {entry.name}")
        entries[entry.name] = (entry.size, entry.link_target)
    if not in_root:
        raise ValueError("Root-dirent is required to identify the file inventory")
    return mount, entries


def compare(before: Listing, after: Listing):
    old_mount, old = index(before)
    new_mount, new = index(after)
    if old_mount != new_mount:
        raise ValueError(f"Mountpoints differ: {old_mount} versus {new_mount}")
    return {
        "mountpoint": old_mount,
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "size_or_link_changed": sorted(path for path in old.keys() & new.keys() if old[path] != new[path]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(*(decode_listing(p.read_text(encoding="utf-8-sig"))
                           for p in (args.before, args.after)))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
