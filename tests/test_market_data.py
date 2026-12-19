import unittest
import pandas as pd
from src.market_data import audit, clean, weekly

class MarketDataTests(unittest.TestCase):
    def test_weekly_mean(self):
        d = pd.DataFrame({'date': pd.to_datetime(['2025-01-06','2025-01-07','2025-01-08']), 'sydney_aud_cents_per_litre':[100,110,120]})
        w = weekly(clean(d))
        self.assertEqual(w.iloc[0]['sydney_mean_aud_cents_per_litre'], 110)
        self.assertEqual(w.iloc[0]['quality_flag'], 'OK')
    def test_duplicate_rejected(self):
        d = pd.DataFrame({'date':pd.to_datetime(['2025-01-01','2025-01-01']), 'sydney_aud_cents_per_litre':[100,101]})
        with self.assertRaises(ValueError): clean(d)
    def test_missing_detected(self):
        d = pd.DataFrame({'date':pd.to_datetime(['2025-01-01']), 'sydney_aud_cents_per_litre':[None]})
        self.assertEqual(audit(d)['missing_prices'], 1)
if __name__ == '__main__': unittest.main()
