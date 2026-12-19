import unittest
from dataclasses import replace
from decimal import Decimal
from src.wholesale_bridge import BridgeScenario, compute

class FinancingTests(unittest.TestCase):
    def setUp(self):
        self.row={'week_ending_friday':'2025-02-07','fx_status':'MATCHED','data_quality_status':'OK','audusd_usd_per_aud':'0.64','tgp_aud_per_litre_ex_gst_reference':'1.75','duty_aud_per_litre':'0.508','tgp_usd_per_mt_ex_gst_reference':str(Decimal('1.75')*1000/Decimal('0.835')*Decimal('0.64'))}
    def test_higher_rate_reduces_threshold(self):
        s=BridgeScenario(name='x')
        low=compute(self.row,replace(s,annual_interest_fraction=Decimal('0.04')))
        high=compute(self.row,replace(s,annual_interest_fraction=Decimal('0.09')))
        self.assertGreater(Decimal(low['max_fob_usd_per_loaded_mt_scenario']),Decimal(high['max_fob_usd_per_loaded_mt_scenario']))
    def test_zero_days_rate_invariant(self):
        s=BridgeScenario(name='x',financed_days=0)
        a=compute(self.row,replace(s,annual_interest_fraction=Decimal('0.04')))
        b=compute(self.row,replace(s,annual_interest_fraction=Decimal('0.09')))
        self.assertEqual(a['max_fob_usd_per_loaded_mt_scenario'],b['max_fob_usd_per_loaded_mt_scenario'])
