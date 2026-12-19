import unittest
from decimal import Decimal
from src.wholesale_bridge import BridgeScenario, compute

# Synthetic round inputs (not an observed week).
_TGP, _FX = Decimal('1.70'), Decimal('0.65')
ROW = dict(week_ending_friday='2023-01-06',fx_status='MATCHED',data_quality_status='OK',audusd_usd_per_aud=str(_FX),tgp_aud_per_litre_ex_gst_reference=str(_TGP),duty_aud_per_litre='0.460',tgp_usd_per_mt_ex_gst_reference=str(_TGP*1000/Decimal('0.835')*_FX))

class TestBridge(unittest.TestCase):
    def test_reconciles_target(self):
        r = compute(ROW, BridgeScenario('base'))
        self.assertAlmostEqual(float(r['reconciled_contribution_usd']), 350000, places=5)
    def test_freight_lowers_threshold(self):
        base = compute(ROW, BridgeScenario('base'))
        high = compute(ROW, BridgeScenario('high', freight_usd_per_loaded_mt='35'))
        self.assertLess(Decimal(high['max_fob_usd_per_loaded_mt_scenario']), Decimal(base['max_fob_usd_per_loaded_mt_scenario']))
    def test_wholesale_discount_lowers_threshold(self):
        base = compute(ROW, BridgeScenario('base'))
        high = compute(ROW, BridgeScenario('high', wholesale_discount_usd_per_delivered_mt='20'))
        self.assertLess(Decimal(high['max_fob_usd_per_loaded_mt_scenario']), Decimal(base['max_fob_usd_per_loaded_mt_scenario']))
    def test_rejects_unmatched_fx(self):
        with self.assertRaises(ValueError): compute({**ROW,'fx_status':'MISSING'}, BridgeScenario('base'))
    def test_rejects_bad_reference(self):
        with self.assertRaises(ValueError): compute({**ROW,'tgp_usd_per_mt_ex_gst_reference':'900'}, BridgeScenario('base'))
    def test_rejects_invalid_scenario(self):
        with self.assertRaises(ValueError): BridgeScenario('invalid', loss_fraction='1')

if __name__ == '__main__': unittest.main()
