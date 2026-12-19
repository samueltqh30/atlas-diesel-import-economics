import tempfile
import unittest
from pathlib import Path
from src.sofr_e32 import parse_export, align_weekly

class E32Tests(unittest.TestCase):
    def test_friday_effective_not_used(self):
        from decimal import Decimal
        from datetime import date
        a=align_weekly({date(2025,1,9):Decimal('4.3'),date(2025,1,10):Decimal('4.4')},['2025-01-10'])
        self.assertEqual(a[0]['sofr_effective_date'],'2025-01-09')
    def test_missing(self):
        self.assertEqual(align_weekly({},['2025-01-10'])[0]['status'],'MISSING')
    def test_wrong_type_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'s.csv';p.write_text('Effective Date,Rate Type,Rate (%)\n01/09/2025,EFFR,4.3\n')
            with self.assertRaises(ValueError):parse_export(p)
    def test_duplicates_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'s.csv';p.write_text('Effective Date,Rate Type,Rate (%)\n01/09/2025,SOFR,4.3\n01/09/2025,SOFR,4.3\n')
            with self.assertRaises(ValueError):parse_export(p)
