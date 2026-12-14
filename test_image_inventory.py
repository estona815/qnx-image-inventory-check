import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from image_inventory import check_inventory, parse_buildfile
from listing_probe import decode_listing


HERE = Path(__file__).resolve().parent
EXCERPT = HERE / "third_party" / "qnx-rpi5" / "rpi5-placement-excerpt.build"
MOCK = HERE / "rpi5-excerpt.synthetic.dumpifs.txt"


class InventoryTest(unittest.TestCase):
    def test_zero_supported_declarations_can_only_be_scanned(self):
        command = [sys.executable, "-B", str(HERE / "image_inventory.py"), "-", "--summary"]
        for text, skipped in [("", {}), ("# comment\n\n", {}),
                              ("[type=dir] /tmp\n[+script] /init=host\n",
                               {"directory": 1, "unsupported_attributes": 1})]:
            with self.subTest(text=text):
                scan = subprocess.run(command, input=text, text=True, capture_output=True, check=True)
                self.assertEqual(json.loads(scan.stdout)["declarations"], {})
                self.assertEqual(json.loads(scan.stdout)["skipped"], skipped)
                comparison = subprocess.run(command + ["--listing", str(MOCK), "--listing-origin", "synthetic"],
                                            input=text, text=True, capture_output=True)
                self.assertEqual(comparison.returncode, 2)
                self.assertIn("No supported target declarations to compare", comparison.stderr)
                self.assertEqual(comparison.stdout, "")

    def test_pinned_upstream_excerpt_against_synthetic_inventory(self):
        raw = EXCERPT.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "ad51ea5cf24006ed588f98cb348fa3cfed4b6dda4ea3eb50010128d4f23fd52e")
        places, skipped = parse_buildfile(raw.decode())
        self.assertFalse(skipped)
        self.assertEqual(sum(p.kind == "link" for p in places.values()), 5)
        self.assertEqual(sum(p.kind == "file" for p in places.values()), 6)
        self.assertEqual(places["/tmp"].source, "/dev/shmem")
        self.assertEqual(places["/etc/hosts"].source, "${QNX_TARGET}/etc/hosts")
        result = check_inventory(places, decode_listing(MOCK.read_text()))
        self.assertEqual(result["matched"], 8)
        self.assertEqual([(r["target"], r["status"]) for r in result["differences"]],
                         [("/dev/console", "different_link_target"), ("/var/log", "not_link"),
                          ("/etc/pf.os", "absent")])
        corrected = (MOCK.read_text().replace("/dev/mock-uart", "/dev/ser10")
                     .replace(" 100 1 var/log", " ---- 4 var/log -> /tmp")
                     .replace("Checksums:", " 160 10 etc/pf.os\nChecksums:"))
        result = check_inventory(places, decode_listing(corrected))
        self.assertEqual((result["matched"], result["differences"]), (11, []))

    def test_blocks_are_opaque_and_scoped_attributes_do_not_leak(self):
        text = """[virtual=aarch64le,raw -compress] boot = {
/not-a-file=host
}
[+script] init = {
[type=link] /also-not-a-file=/tmp
}
/etc/profile = {
\\}
/not-a-file=data
}
[uid=0] [gid=0]
ld.so=ld.so
[type=dir] /bin
[+optional] /lib/library=library
"""
        places, skipped = parse_buildfile(text)
        self.assertEqual(list(places), ["/proc/boot/ld.so", "/lib/library"])
        self.assertTrue(places["/lib/library"].optional)
        self.assertFalse(places["/proc/boot/ld.so"].optional)
        self.assertEqual([kind for _, kind in skipped],
                         ["bootstrap", "script", "inline_body", "global_attributes", "directory"])

    def test_literal_targets_global_settings_and_unsupported_items(self):
        p, skipped = parse_buildfile("""[type=link] [+optional]
[prefix=bin]
here=../lib/target
[type=file -optional] /etc/config = ${QNX_TARGET}/etc/config  # comment
[+script] /x=data
[type=file] /tree=host/
one-implicit-path
""")
        link = p["/bin/here"]
        self.assertEqual((link.source, link.kind, link.optional), ("../lib/target", "link", True))
        self.assertEqual((p["/etc/config"].kind, p["/etc/config"].optional), ("file", False))
        self.assertEqual([why for _, why in skipped][-3:],
                         ["unsupported_attributes", "unsupported_source", "implicit_source"])

    def test_optional_is_separate_and_regular_declaration_only_checks_presence(self):
        p, _ = parse_buildfile("[+optional] /lib/extra=extra\n/bin/sh=ksh\n")
        r = check_inventory(p, decode_listing(MOCK.read_text()))
        self.assertEqual(r["matched"], 1)  # /bin/sh happens to be a link in this mock
        self.assertEqual(r["differences"], [])
        self.assertEqual([x["target"] for x in r["optional_absent"]], ["/lib/extra"])

    def test_inventory_requires_a_single_root_boundary_after_the_image_header(self):
        placements, _ = parse_buildfile("/etc/hosts=hosts")
        listing = MOCK.read_text()
        boundary = " ---- ---- Root-dirent\n"
        heading = " 30 10 Image-header mountpoint=/\n"
        cases = {
            "missing boundary": listing.replace(boundary, ""),
            "duplicate boundary": listing.replace(boundary, boundary * 2),
            "boundary before image header": listing.replace(boundary, "").replace(heading, boundary + heading),
        }
        for label, malformed in cases.items():
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "Root-dirent"):
                check_inventory(placements, decode_listing(malformed))

    def test_path_before_root_boundary_cannot_match_a_declaration(self):
        placements, _ = parse_buildfile("/etc/hosts=hosts")
        listing = MOCK.read_text()
        row = " 120 10 etc/hosts\n"
        shifted = listing.replace(row, "").replace(" ---- ---- Root-dirent", row + " ---- ---- Root-dirent")
        report = check_inventory(placements, decode_listing(shifted))
        self.assertEqual(report["matched"], 0)
        self.assertEqual(report["differences"], [{"target": "/etc/hosts", "line": 1, "status": "absent"}])

    def test_do_not_silently_accept_ambiguous_inputs(self):
        for s in ("/a=x\n/a=y", "/etc/inline={\n/x=y", "[type=fifo]\n/etc/x=y",
                  "[mount=/other]\n/tmp=a", "tool=tool\n[virtual=x] boot = {\n}"):
            with self.subTest(s=s), self.assertRaises(ValueError):
                parse_buildfile(s)
        p, _ = parse_buildfile("[type=link] /tmp=/dev/shmem")
        raw = MOCK.read_text()
        for s in (raw.replace("mountpoint=/", "mountpoint=/mnt"),
                  raw.replace(" ---- ---- Root-dirent\n", ""),
                  raw.replace(" ---- 9 tmp -> /dev/shmem", " ---- 9 tmp -> /dev/shmem\n ---- 2 tmp -> /x")):
            with self.subTest(s=s), self.assertRaises(ValueError):
                check_inventory(p, decode_listing(s))


if __name__ == "__main__":
    unittest.main()
