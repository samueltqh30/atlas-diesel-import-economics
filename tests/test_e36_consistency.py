import unittest
from dataclasses import replace
from src.integrated_transaction import Transaction
from src.e36_consistency import audit_context

ROW = {'week_ending_friday':'2025-02-07','fx_status':'MATCHED','data_quality_status':'OK',
       'audusd_usd_per_aud':'0.66','duty_aud_per_litre':'0.508',
       'fx_observation_date':'2025-02-07','duty_effective_from':'2025-02-03',
       'duty_source_url':'https://example.org','tgp_usd_per_mt_ex_gst_reference':'1200'}
class ContextAuditTests(unittest.TestCase):
    def test_mismatched_week_rejected(self):
        with self.assertRaises(ValueError): audit_context(Transaction(), ROW, '2025-02-14')
    def test_quality_rejected(self):
        with self.assertRaises(ValueError): audit_context(Transaction(), {**ROW,'fx_status':'MISSING'}, '2025-02-07')
    def test_date_flag(self):
        r = audit_context(Transaction(), ROW, '2025-02-07')
        self.assertIn('CUSTOMS_ENTRY_DATE_DIFFERS_FROM_REFERENCE_WEEK',r['flags'])
        self.assertFalse(r['historical_transaction_verified'])
    def test_duty_fx_flags(self):
        t = replace(Transaction(), audusd_usd_per_aud='0.70', customs_rate_aud_per_litre='0.516')
        r = audit_context(t, ROW, '2025-02-07')
        self.assertIn('SCENARIO_FX_DIFFERS_FROM_REFERENCE_WEEK',r['flags'])
        self.assertIn('SCENARIO_DUTY_DIFFERS_FROM_REFERENCE_WEEK',r['flags'])
    def test_matched_still_not_executable(self):
        t = replace(Transaction(), customs_entry_date='2025-02-07')
        r = audit_context(t, ROW, '2025-02-07')
        self.assertFalse(r['historical_transaction_verified'])
        self.assertNotIn('SCENARIO_FX_DIFFERS_FROM_REFERENCE_WEEK',r['flags'])
