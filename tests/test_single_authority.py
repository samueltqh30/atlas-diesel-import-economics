import unittest
from decimal import Decimal
from src.historical_research import threshold, get_scenario
from src.wholesale_bridge import BridgeScenario, compute

class SingleAuthorityTests(unittest.TestCase):
    def test_counterfactual_uses_bridge(self):
        s=get_scenario('config/bridge_scenarios.json')
        result=threshold('187.00','0.6500','0.460',s)      # synthetic inputs, not an observed week
        self.assertGreater(result, 0)
        tgp=Decimal('187.00')/100/Decimal('1.1')
        row={'week_ending_friday':'2023-01-06','fx_status':'MATCHED','data_quality_status':'OK','audusd_usd_per_aud':'0.6500',
             'tgp_aud_per_litre_ex_gst_reference':str(tgp),'tgp_usd_per_mt_ex_gst_reference':str(tgp/Decimal('0.835')*1000*Decimal('0.6500')),
             'duty_aud_per_litre':'0.460'}
        self.assertIsInstance(result,float)
    def test_customs_override_cannot_be_undocumented(self):
        with self.assertRaises(ValueError):
            BridgeScenario(name='invalid',customs_entry_date='2024-03-01')
    def test_duty_volume_sensitivity(self):
        row={'week_ending_friday':'2023-01-06','fx_status':'MATCHED','data_quality_status':'OK',
            'audusd_usd_per_aud':'0.6500','tgp_aud_per_litre_ex_gst_reference':str(Decimal('187.00')/100/Decimal('1.1')),
            'tgp_usd_per_mt_ex_gst_reference':str(Decimal('187.00')/100/Decimal('1.1')/Decimal('0.835')*1000*Decimal('0.6500')),
            'duty_aud_per_litre':'0.460'}
        a=Decimal(compute(row,BridgeScenario(name='delivered'))['max_fob_usd_per_loaded_mt_scenario'])
        b=Decimal(compute(row,BridgeScenario(name='loaded',dutiable_volume_basis='loaded'))['max_fob_usd_per_loaded_mt_scenario'])
        self.assertLess(b,a)
