import unittest
from dataclasses import replace
from decimal import Decimal
from src.cargo_decision import boundary, evaluate_decision, outcome, historical_sale_scenario
from src.integrated_transaction import Transaction

class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.t = Transaction(sale_usd_per_delivered_mt='1250', import_gst_usd='0')
    def test_three_boundaries_reconcile(self):
        target = Decimal('10') * Decimal(self.t.loaded_mt)
        for key in ('fob_usd_per_loaded_mt', 'freight_usd_per_loaded_mt', 'sale_usd_per_delivered_mt'):
            val = boundary(self.t, key)
            self.assertIsNotNone(val)
            score, _ = outcome(replace(self.t, **{key: str(val)}))
            self.assertLess(abs(score - target), Decimal('2'))
    def test_more_delay_reduces_affordable_fob(self):
        later = replace(self.t, sale_receipt_day=75)
        self.assertLess(boundary(later, 'fob_usd_per_loaded_mt'), boundary(self.t, 'fob_usd_per_loaded_mt'))
    def test_higher_freight_reduces_fob(self):
        dearer = replace(self.t, freight_usd_per_loaded_mt='40')
        self.assertLess(boundary(dearer, 'fob_usd_per_loaded_mt'), boundary(self.t, 'fob_usd_per_loaded_mt'))
    def test_unaffordable_freight_returns_none(self):
        bad = replace(self.t, fob_usd_per_loaded_mt='2000')
        self.assertIsNone(boundary(bad, 'freight_usd_per_loaded_mt'))
    def test_no_double_financing(self):
        output = evaluate_decision(self.t)
        self.assertIn('base_funding_cost_usd', output)
        self.assertEqual(output['classification'], 'CONDITIONAL_DECISION_BOUNDARIES_NOT_EXECUTABLE')
    def test_negative_target_rejected(self):
        with self.assertRaises(ValueError): boundary(self.t, 'fob_usd_per_loaded_mt', '-1')
    @unittest.skipUnless(__import__("pathlib").Path("data/processed/d2_duty_annotated_reference.csv").is_file(), "Private dataset absent")
    def test_historical_linkage_rejects_missing(self):
        with self.assertRaises(ValueError): historical_sale_scenario(self.t, 'data/processed/d2_duty_annotated_reference.csv', '2001-01-01')

if __name__ == '__main__': unittest.main()
