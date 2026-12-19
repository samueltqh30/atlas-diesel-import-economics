"""Cross-module economic invariants, not merely unit tests."""
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from src.integrated_transaction import Transaction
from src.pricing_reconciliation import PricingBridge, load_reference, reconcile
from src.cargo_decision import historical_sale_scenario, evaluate_decision, boundary, outcome
from src.diesel_duty import lookup
from src.time_aware import load_history, select_reference
from datetime import date

PATH='data/processed/d2_duty_annotated_reference.csv'
@unittest.skipUnless(Path(PATH).is_file(), 'Private dataset required')
class EconomicInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row=load_reference(PATH,'2025-02-07')
        cls.t=Transaction()

    def test_shared_pricing_bridge_same_transaction(self):
        t,meta=historical_sale_scenario(self.t,PATH,'2025-02-07')
        direct=reconcile(self.row,replace(self.t,
            audusd_usd_per_aud=self.row['audusd_usd_per_aud'],
            customs_rate_aud_per_litre=str(lookup(self.t.customs_entry_date).rate_aud_per_litre),
            customs_rate_effective_date=lookup(self.t.customs_entry_date).start.isoformat()),
            PricingBridge('2025-02-07'))
        self.assertEqual(t.port_usd_per_delivered_mt,direct['combined_port_terminal_cost_usd_per_delivered_mt'])
        self.assertEqual(t.sale_usd_per_delivered_mt,direct['scenario_sale_ex_gst_usd_per_delivered_mt'])
        self.assertEqual(t.audusd_usd_per_aud,self.row['audusd_usd_per_aud'])
        self.assertEqual(t.customs_rate_aud_per_litre,'0.508')
        self.assertEqual(meta['terminal_cost_usd_per_delivered_mt'],'12')

    def test_terminal_cost_changes_threshold(self):
        low,_=historical_sale_scenario(self.t,PATH,'2025-02-07',terminal_cost='0')
        high,_=historical_sale_scenario(self.t,PATH,'2025-02-07',terminal_cost='12')
        self.assertLess(boundary(high,'fob_usd_per_loaded_mt'),boundary(low,'fob_usd_per_loaded_mt'))
        self.assertLess(boundary(high,'freight_usd_per_loaded_mt'),boundary(low,'freight_usd_per_loaded_mt'))
        self.assertGreater(boundary(high,'sale_usd_per_delivered_mt'),boundary(low,'sale_usd_per_delivered_mt'))

    def test_boundary_reconciles_with_full_cash_engine(self):
        t,_=historical_sale_scenario(self.t,PATH,'2025-02-07')
        target=Decimal('10')*Decimal(t.loaded_mt)
        for field in ('fob_usd_per_loaded_mt','freight_usd_per_loaded_mt','sale_usd_per_delivered_mt'):
            value=boundary(t,field)
            self.assertIsNotNone(value)
            contribution,_=outcome(replace(t,**{field:str(value)}))
            self.assertLess(abs(contribution-target),Decimal('2'))

    def test_reference_is_not_same_day_available(self):
        rows=load_history(PATH)
        chosen=select_reference(rows,date(2025,2,7),14)
        self.assertLessEqual(date.fromisoformat(chosen['week_ending_friday']),date(2025,1,31))

    def test_no_unverified_gst_exemption(self):
        t,meta=historical_sale_scenario(self.t,PATH,'2025-02-07')
        self.assertIn('NOT_TAX_EXEMPTION',meta['gst_basis'])
        self.assertTrue(any('GST' in x for x in evaluate_decision(t)['limitations']))

if __name__=='__main__':unittest.main()
