import csv, unittest
from decimal import Decimal
from pathlib import Path
from src import duty_entry_lag as de
from src import model_config as mc

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / de.DEFAULT_REFERENCE


@unittest.skipUnless(REF.is_file(), 'private processed data not present')
class TestEntryLag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(REF, newline='') as f:
            cls.ref = list(csv.DictReader(f))
        cls.s = mc.bridge_scenario(mc.load(), 'base')
        cls.rows = de.weekly_exposure(cls.ref, cls.s)
        cls.sum = de.summarise(cls.rows)

    def test_lag_zero_has_no_exposure(self):
        self.assertEqual(self.sum['lag_0d']['weeks_with_step'], 0)

    def test_exposed_weeks_monotone_in_lag_and_counts(self):
        a = [self.sum[f'lag_{l}d']['weeks_with_step'] for l in (0, 7, 14, 21)]
        self.assertEqual(a, sorted(a))
        self.assertEqual(self.sum['lag_14d']['weeks_with_step'], 12)   # 6 steps x 2 Fridays
        self.assertEqual(self.sum['lag_7d']['weeks_with_step'], 6)

    def test_all_steps_in_window_are_increases_and_ceiling_falls(self):
        for k, v in self.sum.items():
            self.assertTrue(v['all_steps_are_increases'], k)
            self.assertLessEqual(v['max_ceiling_shift_usd_per_loaded_mt'], 0)
        self.assertAlmostEqual(self.sum['lag_14d']['max_ceiling_shift_usd_per_loaded_mt'], -14.38, delta=0.05)

    def test_ceiling_shift_matches_independent_algebra(self):
        """shift = -(delivered/loaded) * d_usd_per_dMT / (1 + r*d/365)"""
        L = float(self.s.loaded_mt); Dv = L * (1 - float(self.s.loss_fraction))
        mult = 1 + float(self.s.annual_interest_fraction) * self.s.financed_days / 365
        hit = [r for r in self.rows if r['entry_lag_days'] == 14 and r['status'] == 'OK' and r['duty_step_cpl'] > 0]
        self.assertEqual(len(hit), 12)
        for r in hit:
            expect = -(Dv / L) * r['duty_step_usd_per_delivered_mt'] / mult
            self.assertAlmostEqual(r['max_fob_shift_usd_per_loaded_mt'], expect, places=6, msg=r['week_ending_friday'])

    def test_extra_duty_per_cargo_is_delivered_mt_times_step(self):
        Dv = float(self.s.loaded_mt * (1 - self.s.loss_fraction))
        for r in self.rows:
            if r['status'] == 'OK' and r['entry_lag_days'] == 14:
                self.assertAlmostEqual(r['extra_duty_per_cargo_usd'], r['duty_step_usd_per_delivered_mt'] * Dv, places=6)

    def test_step_table_matches_abf_notices(self):
        st = de.step_table(self.ref, self.s)
        self.assertEqual([x['effective_date'] for x in st],
                         ['2023-02-01', '2023-08-01', '2024-02-05', '2024-08-05', '2025-02-03', '2025-08-04'])
        self.assertEqual([round(x['step_cpl'], 1) for x in st], [1.7, 1.1, 0.8, 1.0, 0.2, 0.8])

    def test_entry_beyond_verified_schedule_is_flagged_not_guessed(self):
        late = [r for r in self.rows if r['entry_lag_days'] == 21 and r['status'] != 'OK']
        self.assertTrue(late)
        self.assertTrue(all(r['status'] == 'ENTRY_BEYOND_VERIFIED_SCHEDULE' for r in late))


if __name__ == '__main__':
    unittest.main()
