from pathlib import Path
import unittest
from migration import audit

class OptionalLink(unittest.TestCase):
    def test_optional_absence(self):
        p=Path(__file__).resolve().parent
        row,=audit(p/'demo-a.build',p/'optional.build',p/'migration-absent.synthetic.txt','synthetic')['checks']
        self.assertEqual(row['outcome'],'optional_absent')
