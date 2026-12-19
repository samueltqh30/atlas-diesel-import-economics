import unittest
from dataclasses import replace
from decimal import Decimal as D
from src.cargo_economics import evaluate
from src.scenario_analysis import analyze, base_case, break_even_freight, make_scenarios, price_exposure


class ScenarioTests(unittest.TestCase):
    def test_break_even_freight_zero_contribution(self):
        c = base_case()
        r = evaluate(replace(c, freight_usd_per_loaded_mt=break_even_freight(c)))
        self.assertEqual(r['contribution_usd'], D('0'))

    def test_sale_exposure_exact(self):
        c = base_case()
        expected = price_exposure(c)['sale_plus_1_usd_per_delivered_mt']
        actual = evaluate(replace(c, sale_usd_per_delivered_mt=c.sale_usd_per_delivered_mt+D('1')))['contribution_usd']-evaluate(c)['contribution_usd']
        self.assertEqual(actual, expected)

    def test_fob_exposure_includes_financing(self):
        c = base_case()
        expected = price_exposure(c)['fob_plus_1_usd_per_loaded_mt']
        actual = evaluate(replace(c, fob_usd_per_loaded_mt=c.fob_usd_per_loaded_mt+D('1')))['contribution_usd']-evaluate(c)['contribution_usd']
        self.assertLess(abs(actual-expected), D('0.00000001'))

    def test_freight_exposure_exact(self):
        c = base_case()
        expected = price_exposure(c)['freight_plus_1_usd_per_loaded_mt']
        actual = evaluate(replace(c, freight_usd_per_loaded_mt=c.freight_usd_per_loaded_mt+D('1')))['contribution_usd']-evaluate(c)['contribution_usd']
        self.assertEqual(actual, expected)

    def test_delay_increases_finance_and_reduces_contribution(self):
        c = base_case()
        rows = {name: case for name, case in make_scenarios(c)}
        base = evaluate(c)
        delayed = evaluate(rows['delay_plus_10_days'])
        expected = c.loaded_mt*c.fob_usd_per_loaded_mt*c.annual_interest_fraction*D('10')/D('365')
        self.assertLess(abs(base['contribution_usd']-delayed['contribution_usd']-expected), D('0.00000001'))

    def test_combined_downside_worse_than_base(self):
        r = analyze(base_case())
        rows = {x['scenario']: x for x in r['scenarios']}
        self.assertLess(rows['combined_downside']['contribution_usd'], rows['base']['contribution_usd'])

    def test_no_mutation(self):
        c = base_case()
        original = evaluate(c)
        analyze(c)
        self.assertEqual(evaluate(c), original)


if __name__ == '__main__':
    unittest.main()
