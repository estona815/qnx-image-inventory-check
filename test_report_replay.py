from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock
import json
from migration import audit
from replay_report import replay

ROOT = Path(__file__).parent


class ReportReplay(TestCase):
    def inputs(self, outcome="matches_after", prefix="demo"):
        return (ROOT / (prefix+"-a.build"), ROOT / (prefix+"-b.build"),
                ROOT / ("migration-"+outcome+".synthetic.txt"), "synthetic")

    def saved(self, data):
        return Mock(read_text=Mock(return_value=json.dumps(data, sort_keys=True)))

    def test_reproducible_does_not_mean_match(self):
        for result in ("matches_after", "matches_before", "absent", "other_destination"):
            args = self.inputs(result)
            self.assertEqual(replay(self.saved(audit(*args)), *args), result == "matches_after")

    def test_same_findings_different_bytes(self):
        a, b, listing, origin = self.inputs()
        report = self.saved(audit(a,b,listing,origin))
        copy = Mock(read_bytes=Mock(return_value=listing.read_bytes().replace(b"\n", b"\r\n")))
        with self.assertRaisesRegex(ValueError, "listing_sha256"):
            replay(report,a,b,copy,origin)

    def test_changed_verdict(self):
        args = self.inputs("matches_before")
        data = audit(*args)
        data["checks"][0]["outcome"] = "matches_after"
        with self.assertRaisesRegex(ValueError, "checks"):
            replay(self.saved(data),*args)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            replay(Mock(read_text=Mock(return_value='{"a":{"x":1,"x":2}}')), *self.inputs())

    def test_policy_from_reviewer(self):
        args = self.inputs(prefix="partial")
        report = self.saved(audit(*args))
        with self.assertRaisesRegex(ValueError, "coverage"):
            replay(report,*args,strict=True)
        with self.assertRaisesRegex(ValueError, "outside"):
            replay(report,*args,required=["/demo/audio"])
