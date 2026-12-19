"""Regression tests added by the independent audit (each maps to an issue ID in the audit report)."""
import csv, json, unittest, tempfile
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from src.wholesale_bridge import BridgeScenario, compute
from src.integrated_transaction import Transaction
from src.cargo_decision import historical_sale_scenario, check_entry_consistency
from src.time_aware import Timeline, analyze, load_history
from src.diesel_duty import lookup
from src.sofr_e32 import align_weekly
from src import historical_research, market_data

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'data' / 'processed' / 'd2_duty_annotated_reference.csv'
CFG = ROOT / 'config' / 'integrated_transaction_example.json'
have_data = REF.is_file()


class TestPinnedCommercialDefaults(unittest.TestCase):
    """A-07/A-08: surviving mutants - the sale-price bridge assumptions were not pinned by any test."""
    def test_terminal_and_discount_defaults_are_pinned(self):
        s = BridgeScenario(name='x')
        self.assertEqual(s.terminal_usd_per_delivered_mt, Decimal('12'))
        self.assertEqual(s.wholesale_discount_usd_per_delivered_mt, Decimal('8'))

    def test_threshold_moves_one_for_one_with_terminal_and_discount(self):
        row = {'week_ending_friday': '2025-02-07', 'fx_status': 'MATCHED', 'data_quality_status': 'OK',
               'audusd_usd_per_aud': '0.6300', 'tgp_aud_per_litre_ex_gst_reference': '1.6000000000000',
               'duty_aud_per_litre': '0.508', 'tgp_usd_per_mt_ex_gst_reference': str(Decimal('1.6000000000000') * 1000 / Decimal('0.835') * Decimal('0.6300'))}
        base = Decimal(compute(row, BridgeScenario(name='b', financed_days=0))['max_fob_usd_per_loaded_mt_scenario'])
        up = Decimal(compute(row, BridgeScenario(name='b', financed_days=0, terminal_usd_per_delivered_mt='22'))['max_fob_usd_per_loaded_mt_scenario'])
        deliv = Decimal('35000') * (1 - Decimal('0.0015'))
        self.assertAlmostEqual(float(base - up), float(10 * deliv / 35000), places=6)


class TestHistoricalResearchDefaultsSingleAuthority(unittest.TestCase):
    """A-05: historical_research duplicated BridgeScenario defaults in a literal dict."""
    def test_defaults_equal_bridge_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 's.json'; p.write_text('[{"name":"base"}]')
            got = historical_research.get_scenario(p)
        b = BridgeScenario(name='x')
        for k, v in got.items():
            self.assertEqual(Decimal(str(v)), getattr(b, k) if k != 'financed_days' else Decimal(b.financed_days), k)


@unittest.skipUnless(have_data, 'private processed data not present')
class TestCargoDecisionEntryDateGuard(unittest.TestCase):
    """A-01: --week for another year silently reused the config's 2025 entry date / 0.508 duty."""
    def setUp(self):
        self.t = Transaction(**json.loads(CFG.read_text()))

    def test_frozen_config_entry_date_rejected_for_2023_week(self):
        with self.assertRaises(ValueError):
            historical_sale_scenario(self.t, str(REF), '2023-06-02')

    def test_explicit_entry_date_uses_that_dates_statutory_rate(self):
        t = replace(self.t, customs_entry_date='2023-06-06')
        adj, meta = historical_sale_scenario(t, str(REF), '2023-06-02')
        self.assertEqual(adj.customs_rate_aud_per_litre, '0.477')

    def test_guard_accepts_default_2025_example(self):
        check_entry_consistency('2025-02-07', '2025-02-11')


@unittest.skipUnless(have_data, 'private processed data not present')
class TestTimeAwareRateLookup(unittest.TestCase):
    """A-02: time_aware carried the config's 0.508 rate regardless of decision date."""
    def test_2023_decision_uses_2023_rate(self):
        t = Transaction(**json.loads(CFG.read_text()))
        res = analyze(load_history(str(REF)), Timeline('2023-06-09'), t)
        used = res['decision_information']['decision_time_transaction']['transaction_customs_rate_aud_per_litre']
        self.assertEqual(used, '0.477')


class TestSofrNoLookAhead(unittest.TestCase):
    """A-09: surviving mutant - Friday-effective SOFR must never be used for that Friday."""
    def test_friday_observation_excluded(self):
        rates = {date(2025, 2, 6): Decimal('4.36'), date(2025, 2, 7): Decimal('4.40')}
        out = align_weekly(rates, [date(2025, 2, 7)])[0]
        self.assertEqual(out['sofr_effective_date'], '2025-02-06')


class TestWeeklyAggregationFridayConvention(unittest.TestCase):
    """A-10: surviving mutant - week must end on Friday and use Mon-Fri mean."""
    def test_week_ending_friday_mean(self):
        import pandas as pd
        d = pd.bdate_range('2025-02-03', '2025-02-14')
        f = pd.DataFrame({'date': d, 'sydney_aud_cents_per_litre': [170, 171, 172, 173, 174, 180, 181, 182, 183, 184.0]})
        w = market_data.weekly(f)
        self.assertEqual([x.strftime('%Y-%m-%d') for x in w.week_ending_friday], ['2025-02-07', '2025-02-14'])
        self.assertAlmostEqual(float(w.sydney_mean_aud_cents_per_litre.iloc[0]), 172.0)


class TestDutyBoundaryDates(unittest.TestCase):
    """Duty steps verified against ABF notices ACN 2023/03, 2023/33, 2024/02, 2024/29, 2025/02, 2025/19."""
    def test_rate_on_each_effective_date_and_day_before(self):
        cases = [('2023-01-31', '0.460'), ('2023-02-01', '0.477'), ('2023-07-31', '0.477'), ('2023-08-01', '0.488'),
                 ('2024-02-04', '0.488'), ('2024-02-05', '0.496'), ('2024-08-04', '0.496'), ('2024-08-05', '0.506'),
                 ('2025-02-02', '0.506'), ('2025-02-03', '0.508'), ('2025-08-03', '0.508'), ('2025-08-04', '0.516')]
        for day, rate in cases:
            self.assertEqual(str(lookup(day).rate_aud_per_litre), rate, day)


if __name__ == '__main__':
    unittest.main()
