import unittest

class CoveragePolicy(unittest.TestCase):
    def test_grid(self):
        from migration import audit
        from replay_report import replay
        from test_report_replay import ReportReplay
        fixture = ReportReplay()
        for outcome in ("matches_after", "matches_before"):
            inputs = fixture.inputs(outcome)
            for capture in (False, True):
                report = audit(*inputs, reject_skips=capture)
                self.assertIs(report["reject_skips"], capture)
                for request in (False, True):
                    with self.subTest(outcome=outcome, capture=capture, request=request):
                        if request == capture:
                            self.assertEqual(replay(fixture.saved(report), *inputs, strict=request), outcome=="matches_after")
                        else:
                            with self.assertRaisesRegex(ValueError, "Coverage policy"):
                                replay(fixture.saved(report), *inputs, strict=request)
                del report["reject_skips"]
                for value in ({}, {"reject_skips":0}, {"reject_skips":"false"}):
                    with self.assertRaisesRegex(ValueError, "invalid reject_skips"):
                        replay(fixture.saved(dict(report, **value)), *inputs)
