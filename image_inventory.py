"""Compare explicit QNX buildfile placements with a plain dumpifs listing."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import sys

from capture import collect
from compare_probe import index
from listing_probe import Listing, decode_listing


PATH = re.compile(r"[A-Za-z0-9_./+~-]+")
HOST = re.compile(r"(?:[A-Za-z0-9_./+~-]|\$\{[A-Za-z_][A-Za-z0-9_]*\})+")
ATTRS = re.compile(r"\[([^\[\]]*)\]\s*")
NEUTRAL = {"uid", "gid", "perms", "dperms", "search", "image", "+keeplinked", "-keeplinked"}


@dataclass(frozen=True)
class Placement:
    line: int
    target: str
    kind: str
    source: str
    optional: bool


def clean_target(path):
    if not PATH.fullmatch(path) or any(s in ("", ".", "..") for s in path.lstrip("/").split("/")) or path.startswith("//"):
        raise ValueError("Target must use literal, canonical path components")
    return path


def parse_buildfile(text):
    placements, skipped = {}, []
    defaults = {"type": "file", "optional": False}
    block = None
    bootable = False
    used_default_relative = False
    for line_no, raw in enumerate(text.splitlines(), 1):
        if block is not None:
            if raw.strip() == "}":
                block = None
            continue
        line = re.split(r"(?:^|\s)#", raw, maxsplit=1)[0].strip()
        if not line:
            continue
        if line.endswith("\\"):
            raise ValueError(f"Line {line_no}: continuation outside an inline block is unsupported")
        attrs = []
        while line.startswith("["):
            match = ATTRS.match(line)
            if not match:
                raise ValueError(f"Line {line_no}: malformed attributes")
            attrs.extend(match[1].split())
            line = line[match.end():]
        if re.search(r"=\s*\{$", line):
            block = line_no
            # mkifs uses the image attribute, not the name of the inline body.
            modes = [a for a in attrs if a.startswith(("virtual=", "physical="))]
            is_boot = bool(modes)
            if is_boot:
                if len(modes) != 1 or not modes[0].split("=", 1)[1] or bootable:
                    raise ValueError(f"Line {line_no}: ambiguous bootstrap attributes")
                if used_default_relative:
                    raise ValueError(f"Line {line_no}: boot image declared after a target with an implicit prefix")
                bootable = True
            reason = "bootstrap" if is_boot else "script" if "+script" in attrs else "inline_body"
            skipped.append((line_no, reason))
            continue
        if line == "}" or line.endswith("{") or line.endswith("="):
            raise ValueError(f"Line {line_no}: ambiguous or malformed block or assignment")

        settings = defaults.copy()
        unsupported = []
        for attr in attrs:
            key, sep, value = attr.partition("=")
            if key in NEUTRAL:
                continue
            if key in ("+optional", "-optional") and not sep:
                settings["optional"] = key == "+optional"
            elif key == "type" and value in ("file", "link", "dir"):
                settings["type"] = value
            elif key == "prefix" and sep:
                if value == '""' or not value:
                    settings["prefix"] = ""
                else:
                    settings["prefix"] = clean_target(value).strip("/")
            elif key == "mount" and value == "/":
                continue
            else:
                unsupported.append(key)
        if not line:
            if unsupported:
                raise ValueError(f"Line {line_no}: unsupported global attributes {unsupported}")
            defaults = settings
            skipped.append((line_no, "global_attributes"))
            continue
        if unsupported or settings["type"] == "dir" or "=" not in line:
            reason = "unsupported_attributes" if unsupported else "directory" if settings["type"] == "dir" else "implicit_source"
            skipped.append((line_no, reason))
            continue
        target, source = (v.strip() for v in line.split("=", 1))
        kind = settings["type"]
        try:
            clean_target(target)
        except ValueError:
            skipped.append((line_no, "unsupported_target"))
            continue
        if not (PATH if kind == "link" else HOST).fullmatch(source) or (kind == "file" and source.endswith("/")):
            skipped.append((line_no, "unsupported_source"))
            continue
        if not target.startswith("/"):
            used_default_relative |= "prefix" not in settings
            prefix = settings.get("prefix", "proc/boot" if bootable else "")
            target = "/" + "/".join(part for part in (prefix, target) if part)
        if target in placements:
            raise ValueError(f"Line {line_no}: duplicate target {target} (first declared on line {placements[target].line})")
        placements[target] = Placement(line_no, target, kind, source, settings["optional"])
    if block is not None:
        raise ValueError(f"Unclosed inline block starting on line {block}")
    return placements, skipped


def check_inventory(placements, listing: Listing, require_nonlink=()):
    restricted = set(require_nonlink)
    for path in sorted(restricted):
        p = placements.get(path)
        if p is None or p.kind != "file" or p.optional:
            raise ValueError(f"Expected a required file declaration for --require-nonlink {path}")
    if not placements:
        raise ValueError("No supported target declarations to compare")
    mount, entries = index(listing)
    if mount != "/":
        raise ValueError(f"Only image mountpoint / is supported; supplied listing uses {mount}")
    problems, optional_absent, matched = [], [], 0
    for target, p in placements.items():
        row = entries.get(target[1:])
        if row is None:
            (optional_absent if p.optional else problems).append({"target": target, "line": p.line, "status": "absent"})
        elif target in restricted and row[1] is not None:
            problems.append({"target": target, "line": p.line, "status": "unexpected_link",
                             "observed": row[1]})
        elif p.kind == "link" and row[1] != p.source:
            problems.append({"target": target, "line": p.line, "status": "not_link" if row[1] is None else "different_link_target",
                             "expected": p.source, "observed": row[1]})
        else:
            matched += 1
    return {"mountpoint": mount, "matched": matched, "differences": problems, "optional_absent": optional_absent}


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("buildfile", help="buildfile path, or - for standard input")
    arg.add_argument("--listing", type=Path, help="existing text output of dumpifs for the intended image")
    arg.add_argument("--listing-origin", choices=("synthetic", "operator-supplied"))
    arg.add_argument("--summary", action="store_true", help="omit per-line declaration and skip lists")
    arg.add_argument("--reject-skips", action="store_true",
                     help="return 2 without a verdict if any non-global statement is skipped")
    arg.add_argument("--require-nonlink", action="append", default=[], metavar="PATH",
                     help="reject a listed symbolic link for this required absolute file target (repeatable)")
    arg.add_argument("--image", type=Path, help="image to list directly with trusted dumpifs")
    arg.add_argument("--dumpifs", type=Path, help="absolute path to trusted QNX host utility")
    args = arg.parse_args()
    if bool(args.image) != bool(args.dumpifs):
        arg.error("--image and --dumpifs must be supplied together")
    if args.image and (args.listing or args.listing_origin):
        arg.error("choose either direct image capture or a saved listing")
    if args.require_nonlink and not (args.listing or args.image):
        arg.error("--require-nonlink needs a listing")
    if bool(args.listing) != bool(args.listing_origin):
        arg.error("--listing and --listing-origin must be supplied together")
    try:
        raw = sys.stdin.buffer.read() if args.buildfile == "-" else Path(args.buildfile).read_bytes()
        places, skipped = parse_buildfile(raw.decode("utf-8-sig"))
        if args.reject_skips:
            omitted = [(n, why) for n, why in skipped if why != "global_attributes"]
            if omitted:
                n, why = omitted[0]
                raise ValueError(f"Line {n}: {why}. Skipped statements: {len(omitted)}. "
                                 "No verdict under --reject-skips.")
        report = {"buildfile_sha256": hashlib.sha256(raw).hexdigest(),
                  "declarations": dict(Counter(p.kind for p in places.values())),
                  "optional_declarations": sum(p.optional for p in places.values()),
                  "skipped": dict(Counter(reason for _, reason in skipped))}
        if not args.summary:
            report["placements"] = [asdict(p) for p in places.values()]
            report["skipped_lines"] = [{"line": n, "reason": reason} for n, reason in skipped]
        if args.listing or args.image:
            if args.image:
                inventory, report["capture"] = collect(args.dumpifs, args.image)
            else:
                inventory = args.listing.read_bytes()
            result = check_inventory(places, decode_listing(inventory.decode("utf-8-sig")), args.require_nonlink)
            if args.require_nonlink:
                result["require_nonlink"] = sorted(set(args.require_nonlink))
            report["listing"] = {"origin": "local-command" if args.image else args.listing_origin, "sha256": hashlib.sha256(inventory).hexdigest(), **result}
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return int(bool((args.listing or args.image) and result["differences"]))
    except (OSError, UnicodeError, ValueError) as error:
        arg.exit(2, f"{arg.prog}: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
