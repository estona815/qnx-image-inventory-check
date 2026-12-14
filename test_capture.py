import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from capture import collect

ROOT = Path(__file__).resolve().parent
IMAGE = ROOT / "corrected.synthetic.txt"
TOOL = ROOT / "dumpifs"
BUILD = ROOT / "third_party/qnx-rpi5/rpi5-placement-excerpt.build"


class TestCapture(unittest.TestCase):
    def setUp(self):
        regular = patch.object(Path, "is_file", return_value=True)
        resolved = patch.object(Path, "resolve", lambda p, **kw: p)
        hashes = patch("capture.digest", return_value="mock")
        for mock in (regular, resolved, hashes):
            mock.start()
            self.addCleanup(mock.stop)

    def launch(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "image_inventory.py"),
                               str(BUILD), *map(str, args)], capture_output=True)

    def test_invalid_combinations(self):
        for opts in [("--image", IMAGE), ("--dumpifs", TOOL),
                     ("--image", IMAGE, "--dumpifs", TOOL, "--listing", IMAGE,
                      "--listing-origin", "synthetic")]:
            p = self.launch(*opts)
            self.assertEqual((p.returncode, p.stdout), (2, b""))

    def test_no_path_search(self):
        with self.assertRaises(ValueError):
            collect(Path("dumpifs"), IMAGE)

    def test_timeout(self):
        with patch("capture.subprocess.run", side_effect=subprocess.TimeoutExpired("stub", 1)):
            with self.assertRaisesRegex(ValueError, "timed out"):
                collect(TOOL, IMAGE)

    def test_input_hash_mismatch(self):
        for hashes in [("a","b","c"), ("a","b","a","d")]:
            with patch("capture.digest", side_effect=hashes), patch("capture.subprocess.run", return_value=subprocess.CompletedProcess([],0,b"",b"")):
                with self.assertRaisesRegex(ValueError, "changed"):
                    collect(TOOL, IMAGE)


if __name__ == "__main__":
    unittest.main()
