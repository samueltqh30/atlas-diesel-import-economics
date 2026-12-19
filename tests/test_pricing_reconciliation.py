import unittest
from dataclasses import replace
from decimal import Decimal
from src.integrated_transaction import Transaction
from src.pricing_reconciliation import PricingBridge, reconcile


def row():
    return {'week_ending_friday':'2025-02-07', 'fx_status':'MATCHED',
            'data_quality_status':'OK','audusd_usd_per_aud':'0.66',
            'tgp_aud_per_litre_ex_gst_reference':'2.0',
            'tgp_usd_per_mt_ex_gst_reference':str(Decimal('2')*1000*Decimal('.66')/Decimal('.835')),
            'duty_aud_per_litre':'0.508'}

class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.t = Transaction(import_gst_usd='0')
        self.b = PricingBridge('2025-02-07')
    def test_reference_sale_excludes_gst_but_not_duty(self):
        out = reconcile(row(),self.t,self.b)
        self.assertEqual(Decimal(out['scenario_sale_ex_gst_usd_per_delivered_mt']),Decimal('2')*1000*Decimal('.66')/Decimal('.835')-8)
        self.assertGreater(Decimal(out['transaction']['cargo']['customs_duty_cost_usd']),0)
    def test_discount_reduces_contribution(self):
        a=reconcile(row(),self.t,self.b)
        b=reconcile(row(),self.t,PricingBridge('2025-02-07','20','12'))
        self.assertLess(Decimal(b['transaction']['cash']['operating_contribution_usd']),Decimal(a['transaction']['cash']['operating_contribution_usd']))
    def test_terminal_cost_reduces_contribution(self):
        a=reconcile(row(),self.t,self.b)
        b=reconcile(row(),self.t,PricingBridge('2025-02-07','8','25'))
        self.assertLess(Decimal(b['transaction']['cash']['operating_contribution_usd']),Decimal(a['transaction']['cash']['operating_contribution_usd']))
    def test_date_mismatch_rejected(self):
        with self.assertRaises(ValueError): reconcile(row(),self.t,PricingBridge('2025-02-14'))
    def test_invalid_discount_rejected(self):
        with self.assertRaises(ValueError): reconcile(row(),self.t,PricingBridge('2025-02-07','-1'))
    def test_customs_rate_not_inferred_from_reference(self):
        out=reconcile(row(),replace(self.t,customs_rate_aud_per_litre='0.506'),self.b)
        self.assertEqual(out['transaction_customs_rate_aud_per_litre'],'0.506')
        self.assertEqual(out['historical_reference_duty_aud_per_litre'],'0.508')
    def test_density_changes_reference_conversion(self):
        out=reconcile(row(),replace(self.t,density_15_kg_per_litre='0.82'),self.b)
        self.assertGreater(Decimal(out['reference_tgp_ex_gst_usd_per_delivered_mt']),Decimal('1580'))

if __name__=='__main__': unittest.main()
