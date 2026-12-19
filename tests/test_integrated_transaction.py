import unittest
from dataclasses import replace
from decimal import Decimal
from src.integrated_transaction import Transaction,evaluate_integrated

class IntegratedTests(unittest.TestCase):
    def test_reconciles(self):
        r=evaluate_integrated(Transaction())
        self.assertEqual(Decimal(r['cash']['operating_contribution_usd']),Decimal(r['cargo']['contribution_usd']))
    def test_rate_changes_duty(self):
        a=evaluate_integrated(Transaction())
        b=evaluate_integrated(replace(Transaction(),customs_rate_aud_per_litre='0.516'))
        self.assertGreater(Decimal(b['duty']['duty_usd']),Decimal(a['duty']['duty_usd']))
    def test_declared_override(self):
        r=evaluate_integrated(replace(Transaction(),declared_dutiable_litres='40000000'))
        self.assertEqual(r['quantity']['declared_dutiable_litres'],'40000000')
    def test_late_customer_payment(self):
        a=evaluate_integrated(Transaction())
        b=evaluate_integrated(replace(Transaction(),sale_receipt_day=60))
        self.assertGreater(Decimal(b['cash']['funding_cost_usd']),Decimal(a['cash']['funding_cost_usd']))
    def test_recoverable_gst_funding(self):
        a=evaluate_integrated(Transaction())
        b=evaluate_integrated(replace(Transaction(),import_gst_usd='2000000'))
        self.assertGreater(Decimal(b['cash']['peak_funding_usd']),Decimal(a['cash']['peak_funding_usd']))
    def test_reject_future_rate(self):
        with self.assertRaises(ValueError):
            evaluate_integrated(replace(Transaction(),customs_rate_effective_date='2025-03-01'))
    def test_reject_fractional_declared_litres(self):
        with self.assertRaises(ValueError):
            evaluate_integrated(replace(Transaction(),declared_dutiable_litres='42.5'))

if __name__=='__main__':unittest.main()
