import unittest
from decimal import Decimal
from src.cargo_economics import CargoInputs, D, evaluate
from src.working_capital import CashEvent, ledger, evaluate_transaction


def cargo():
    return CargoInputs(loaded_mt=D(100), fob_usd_per_loaded_mt=D(100),
                       sale_usd_per_delivered_mt=D(120), freight_usd_per_loaded_mt=D(5),
                       customs_duty_usd=D(500))

def run(c=None, **overrides):
    kwargs=dict(product_payment_day=0, freight_payment_day=1,
                customs_payment_day=3, sale_receipt_day=30,
                annual_funding_rate=D('0.06'))
    kwargs.update(overrides)
    return evaluate_transaction(c or cargo(), **kwargs)

class CashLedgerTests(unittest.TestCase):
    def test_zero_rate(self):
        r=run(annual_funding_rate=0)
        self.assertEqual(r['funding_cost_usd'],0)
        self.assertEqual(r['financing_adjusted_contribution_usd'],evaluate(cargo())['contribution_usd'])
    def test_delay_increases_funding(self):
        self.assertGreater(run(sale_receipt_day=60)['funding_cost_usd'],run()['funding_cost_usd'])
    def test_peak_funding(self):
        self.assertEqual(run()['peak_funding_usd'],D(11000))
    def test_recoverable_gst_timing(self):
        a=run(import_gst_paid_usd=2000,gst_payment_day=3,import_gst_recovery_day=45)
        b=run(import_gst_paid_usd=2000,gst_payment_day=3,import_gst_recovery_day=60)
        self.assertEqual(a['operating_contribution_usd'],b['operating_contribution_usd'])
        self.assertGreater(b['funding_cost_usd'],a['funding_cost_usd'])
    def test_deferred_gst_scenario(self):
        immediate=run(import_gst_paid_usd=2000,gst_payment_day=3,import_gst_recovery_day=45)
        deferred=run(import_gst_paid_usd=0)
        self.assertGreater(immediate['peak_funding_usd'],deferred['peak_funding_usd'])
    def test_unrecoverable_gst_cost(self):
        r=run(import_gst_paid_usd=2000,recoverable_gst_fraction=0)
        self.assertEqual(r['operating_contribution_usd'],evaluate(cargo())['contribution_usd']-2000)
    def test_no_double_financing(self):
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError,'double count'):
            run(replace(cargo(),annual_interest_fraction=D('.06'),financed_days=30))
    def test_recovery_before_payment_rejected(self):
        with self.assertRaises(ValueError):
            run(import_gst_paid_usd=100,gst_payment_day=10,import_gst_recovery_day=5)
    def test_negative_balances_funded_only(self):
        r=ledger([CashEvent(0,'deposit',100),CashEvent(10,'cost',-200),CashEvent(20,'receipt',100)],D('.365'))
        self.assertEqual(r['funding_cost_usd'],D(1))
    def test_same_day_netted(self):
        r=ledger([CashEvent(0,'a',-100),CashEvent(0,'b',100)],D('.06'))
        self.assertEqual(r['peak_funding_usd'],0)
    def test_reconcile(self):
        r=run(import_gst_paid_usd=2000,recoverable_gst_fraction=D('.75'),import_gst_recovery_day=40)
        self.assertEqual(r['unrecoverable_import_gst_usd'],500)
        self.assertEqual(r['financing_adjusted_contribution_usd'],r['operating_contribution_usd']-r['funding_cost_usd'])

if __name__=='__main__': unittest.main()
