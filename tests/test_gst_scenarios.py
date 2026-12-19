import json, unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from src.cargo_economics import D
from src.integrated_transaction import Transaction, evaluate_integrated
from src import gst_scenarios as g

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / 'config' / 'integrated_transaction_example.json'
REF = ROOT / 'data' / 'processed' / 'd2_duty_annotated_reference.csv'


def coherent_tx():
    """Example config with a duty-paid sale price on the same basis as ATLAS reference weeks."""
    t = Transaction(**json.loads(CFG.read_text()))
    return replace(t, sale_usd_per_delivered_mt='1197.90')


class TestValuation(unittest.TestCase):
    def test_voti_is_sum_of_components_and_gst_is_ten_percent(self):
        voti = g.value_of_taxable_importation(24_500_000, 13_360_709.67, 752_500)
        self.assertEqual(voti, D('38613209.67'))
        self.assertEqual(voti * g.GST_RATE, D('3861320.967'))

    def test_duty_is_inside_the_gst_base(self):
        t = coherent_tx()
        comp = g._components(t)
        self.assertGreater(comp['voti'], D(t.loaded_mt) * D(t.fob_usd_per_loaded_mt) + D(t.loaded_mt) * D('21.5'))


class TestScenarioInvariants(unittest.TestCase):
    def setUp(self):
        self.res = g.run(coherent_tx())
        self.sc = list(self.res['scenarios'].values())

    def test_gst_is_pass_through_closing_cash_equals_contribution(self):
        for s in self.sc:
            self.assertAlmostEqual(float(s['closing_cash_usd']), float(s['operating_contribution_usd']), places=4)

    def test_deferral_never_increases_liquidity_or_cost(self):
        s0, s1, s2 = self.sc
        self.assertLessEqual(s2['peak_funding_usd'], s1['peak_funding_usd'])
        self.assertLessEqual(s2['funding_cost_usd'], s1['funding_cost_usd'])

    def test_peak_increment_equals_import_gst_when_peak_precedes_receipt(self):
        s = self.res['summary']
        self.assertEqual(s['incremental_peak_liquidity_gst_paid_at_entry_vs_legacy_usd'], s['import_gst_usd'])

    def test_unrecoverable_gst_zero_and_cost_difference_is_small_vs_liquidity(self):
        s = self.res['summary']
        self.assertEqual(s['unrecoverable_gst_usd'], D(0))
        self.assertLess(s['funding_cost_saved_by_deferral_usd'], s['liquidity_saved_by_deferral_usd'] / 100)

    def test_legacy_scenario_matches_existing_engine(self):
        t = coherent_tx()
        legacy = evaluate_integrated(t)
        s0 = self.sc[0]
        self.assertAlmostEqual(float(s0['peak_funding_usd']), float(legacy['cash']['peak_funding_usd']), places=2)
        self.assertAlmostEqual(float(s0['funding_cost_usd']), float(legacy['cash']['funding_cost_usd']), places=2)

    def test_timing_guards(self):
        t = coherent_tx()
        with self.assertRaises(ValueError):
            g.run(t, import_credit_day=5)
        with self.assertRaises(ValueError):
            g.run(t, sales_gst_remit_day=10)


class TestPricingBasisGuard(unittest.TestCase):
    """A-21: legacy $745 placeholder (duty-exclusive era) silently produced a large negative contribution."""
    def test_legacy_placeholder_triggers_warning(self):
        t = Transaction(**json.loads(CFG.read_text()))
        self.assertEqual(t.sale_usd_per_delivered_mt, '745')
        res = evaluate_integrated(t)
        self.assertTrue(any('PRICING_BASIS_WARNING' in w for w in res['warnings']))

    def test_coherent_price_has_no_warning(self):
        self.assertEqual(evaluate_integrated(coherent_tx())['warnings'], [])


if __name__ == '__main__':
    unittest.main()
