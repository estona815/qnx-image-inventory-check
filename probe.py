"""Decode a plain QNX SDP 8.0 dumpifs listing for local feasibility review."""
from __future__ import annotations
from dataclasses import dataclass
import re

ROW = re.compile(r"^\s*([\da-fA-F]+|----)\s+([\da-fA-F]+|----)\s+(\S.*)$")


@dataclass(frozen=True)
class Entry:
    offset: int | None
    size: int | None
    name: str
    link_target: str | None


def decode_hex(value: str) -> int | None:
    return None if value == "----" else int(value, 16)


def decode_line(line: str) -> Entry:
    match = ROW.fullmatch(line)
    if match is None:
        raise ValueError("Unrecognized dumpifs entry")
    offset, size, label = match.groups()
    offset_value = decode_hex(offset)
    name, separator, target = label.partition(" -> ") if offset_value is None else (label, "", "")
    return Entry(offset_value, decode_hex(size), name, target if separator else None)


def self_check() -> None:
    assert decode_line("   01af  2a  proc/boot/demo log") == Entry(431, 42, "proc/boot/demo log", None)
    assert decode_line("   ----  10  proc/boot/tool -> /sbin/tool") == Entry(None, 16, "proc/boot/tool", "/sbin/tool")
    assert decode_line("   ----  ----  Root-dirent") == Entry(None, None, "Root-dirent", None)
    assert decode_line("   01da  0  empty") == Entry(474, 0, "empty", None)
    assert decode_line("   0200  1  report -> draft") == Entry(512, 1, "report -> draft", None)
    try:
        decode_line("   xxx  14  invalid")
    except ValueError:
        pass
    else:
        raise AssertionError("Malformed offset was accepted")
    print("6 synthetic checks passed")


if __name__ == "__main__":
    self_check()
