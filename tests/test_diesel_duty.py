import unittest
from datetime import date, timedelta
from decimal import Decimal
from src.diesel_duty import load_schedule, lookup

class TestDieselDuty(unittest.TestCase):
    def test_schedule_contiguous(self):
        p = load_schedule()
        self.assertEqual(len(p), 7)
        self.assertEqual(p[0].start, date(2023,1,1))
        self.assertEqual(p[-1].end, date(2025,12,31))
        for a,b in zip(p,p[1:]):
            self.assertEqual(a.end+timedelta(days=1),b.start)
    def test_each_boundary(self):
        p=load_schedule()
        for period in p:
            self.assertEqual(lookup(period.start,p),period)
            self.assertEqual(lookup(period.end,p),period)
    def test_rates(self):
        self.assertEqual(lookup('2023-01-06').rate_aud_per_litre,Decimal('0.460'))
        self.assertEqual(lookup('2024-08-09').rate_aud_per_litre,Decimal('0.506'))
        self.assertEqual(lookup('2025-12-26').rate_aud_per_litre,Decimal('0.516'))
    def test_outside_range_rejected(self):
        with self.assertRaises(ValueError):
            lookup('2026-01-01')

if __name__ == '__main__': unittest.main()
