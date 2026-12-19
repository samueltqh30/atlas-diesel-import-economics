from pathlib import Path
import unittest
from dataclasses import replace
from datetime import date
from src.time_aware import Timeline, select_reference, analyze, load_history
from src.integrated_transaction import Transaction

@unittest.skipUnless(Path("data/processed/d2_duty_annotated_reference.csv").is_file(), "Historical private dataset not present")
class TimeAwareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=load_history('data/processed/d2_duty_annotated_reference.csv')
        cls.t=Transaction()
    def test_no_future_reference(self):
        r=select_reference(self.rows,date(2025,2,5),14)
        self.assertLessEqual(r['week_ending_friday'],'2025-01-29')
    def test_stale_rejected(self):
        with self.assertRaises(ValueError): select_reference(self.rows,date(2025,2,6),2)
    def test_timeline_order(self):
        with self.assertRaises(ValueError): Timeline('2025-02-07',arrival_lag_days=1)
    def test_no_lookahead_in_decision(self):
        x=analyze(self.rows,Timeline('2025-02-07'),self.t)
        future=[dict(r) for r in self.rows]
        for r in future:
            if r['week_ending_friday']>'2025-02-07':
                r['tgp_aud_per_litre_ex_gst_reference']='999'
        y=analyze(future,Timeline('2025-02-07'),self.t)
        self.assertEqual(x['decision_information'],y['decision_information'])
    def test_expected_change_moves_revenue(self):
        x=analyze(self.rows,Timeline('2025-02-07'),self.t)
        y=analyze(self.rows,Timeline('2025-02-07',expected_sale_change_fraction='0.02'),self.t)
        self.assertGreater(float(y['decision_information']['decision_time_transaction']['scenario_sale_ex_gst_usd_per_delivered_mt']),float(x['decision_information']['decision_time_transaction']['scenario_sale_ex_gst_usd_per_delivered_mt']))
    def test_expost_not_executable(self):
        x=analyze(self.rows,Timeline('2025-02-07'),self.t)
        self.assertIn('NOT_EXECUTABLE',x['classification'])
        self.assertGreater(x['ex_post_evaluation']['reference_date'],'2025-02-07')

if __name__=='__main__':unittest.main()
