import unittest
import pandas as pd
from src.market_integration import integrate,read_fx
from tempfile import TemporaryDirectory
from pathlib import Path

class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.tgp=pd.DataFrame({'week_ending_friday':pd.to_datetime(['2025-01-03','2025-01-10']),'sydney_mean_aud_cents_per_litre':[220.,230.],'observations':[5,5],'quality_flag':['OK','OK']})
    def test_without_fx_does_not_invent_rates(self):
        x=integrate(self.tgp)
        self.assertTrue(x.tgp_usd_per_mt_ex_gst_reference.isna().all())
        self.assertTrue((x.fx_status=='NO_FX_DATA').all())
    def test_with_fx_and_lookback(self):
        fx=pd.DataFrame({'date':pd.to_datetime(['2025-01-02','2025-01-06']),'audusd_usd_per_aud':[0.65,0.66]})
        x=integrate(self.tgp,fx)
        self.assertEqual(x.fx_status.tolist(),['MATCHED','MISSING_OR_STALE_FX'])
        self.assertAlmostEqual(x.iloc[0].tgp_usd_per_mt_ex_gst_reference,2/0.835*1000*0.65)
    def test_no_future_fx(self):
        fx=pd.DataFrame({'date':pd.to_datetime(['2025-01-04']),'audusd_usd_per_aud':[0.7]})
        x=integrate(self.tgp.iloc[:1],fx)
        self.assertTrue(x.audusd_usd_per_aud.isna().all())
    def test_invalid_assumptions(self):
        with self.assertRaises(ValueError): integrate(self.tgp,density=0)
        with self.assertRaises(ValueError): integrate(self.tgp,gst=1)
    def test_fx_duplicate_rejected(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'fx.csv'
            path.write_text('date,audusd_usd_per_aud\n2025-01-02,0.65\n2025-01-02,0.66\n')
            with self.assertRaises(ValueError): read_fx(path)

if __name__=='__main__': unittest.main()
