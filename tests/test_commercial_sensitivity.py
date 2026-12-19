import unittest
from decimal import Decimal
from src.commercial_sensitivity import run, two_way, change
from src.wholesale_bridge import BridgeScenario

ROW={'week_ending_friday':'2023-01-06','fx_status':'MATCHED','data_quality_status':'OK','audusd_usd_per_aud':'0.6769','tgp_aud_per_litre_ex_gst_reference':str(Decimal('187.00')/Decimal('110')),'duty_aud_per_litre':'0.46'}
ROW['tgp_usd_per_mt_ex_gst_reference']=str(Decimal(ROW['tgp_aud_per_litre_ex_gst_reference'])*Decimal(1000)/Decimal('0.835')*Decimal('0.6769'))
class SensitivityTests(unittest.TestCase):
    def test_freight_exact_exposure(self):
        a=run([ROW],grids={'freight_usd_per_loaded_mt':['20','30']})
        self.assertAlmostEqual(float(a[1]['delta_fob_usd_per_mt']),-10/(1+.06*30/365),places=8)
    def test_discount_decreases_threshold(self):
        a=run([ROW],grids={'wholesale_discount_usd_per_delivered_mt':['8','20']})
        self.assertLess(Decimal(a[1]['delta_fob_usd_per_mt']),0)
    def test_more_financing_reduces_threshold(self):
        a=run([ROW],grids={'financed_days':[30,60]})
        self.assertLess(Decimal(a[1]['delta_fob_usd_per_mt']),0)
    def test_two_way_counts(self):
        self.assertEqual(len(two_way([ROW],freight_values=['10','20'],discount_values=['0','8'])),4)
    def test_duplicate_dates_rejected(self):
        with self.assertRaises(ValueError): run([ROW,ROW])
    def test_invalid_sensitivity_rejected(self):
        with self.assertRaises(ValueError): change(BridgeScenario(name='base'),'fake',10)
if __name__=='__main__': unittest.main()
