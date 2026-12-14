"""Verify the full plain-text format described by the QNX 8.0 documentation."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

from probe import Entry, decode_line

CHECKSUMS = re.compile(r"Checksums:\s+image=(0x[0-9a-fA-F]+)\s+startup=(0x[0-9a-fA-F]+)")


@dataclass(frozen=True)
class Listing:
    entries: tuple[Entry, ...]
    image_checksum: str
    startup_checksum: str


def decode_listing(text: str) -> Listing:
    # Preserve the last field verbatim, including trailing spaces in paths.
    lines = [(number, line) for number, line in enumerate(text.splitlines(), 1) if line.strip()]
    if len(lines) < 3 or lines[0][1].split() != ["Offset", "Size", "Name"]:
        raise ValueError("Expected Offset Size Name header and at least one row")
    footer = CHECKSUMS.fullmatch(lines[-1][1].strip())
    if footer is None:
        raise ValueError("Expected final image and startup checksums")
    entries = []
    for number, line in lines[1:-1]:
        try:
            entries.append(decode_line(line))
        except ValueError as error:
            raise ValueError(f"Invalid entry on line {number}") from error
    return Listing(tuple(entries), *footer.groups())


if __name__ == "__main__":
    listing = decode_listing(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps({
        "rows": len(listing.entries),
        "symbolic_links": sum(entry.link_target is not None for entry in listing.entries),
        "image_checksum": listing.image_checksum,
        "startup_checksum": listing.startup_checksum,
    }))
