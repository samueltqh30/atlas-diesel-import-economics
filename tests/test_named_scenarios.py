import json, unittest
from pathlib import Path
from src import model_config as mc
from src.named_scenarios import scenario_from, NAMED


class TestScenarioConstruction(unittest.TestCase):
    def setUp(self):
        self.cfg = mc.load()

    def test_empty_override_equals_base_stack(self):
        a = scenario_from(self.cfg, {}); b = mc.bridge_scenario(self.cfg, 'base')
        for f in ('freight_usd_per_loaded_mt', 'terminal_usd_per_delivered_mt', 'wholesale_discount_usd_per_delivered_mt', 'other_usd_per_loaded_mt'):
            self.assertEqual(getattr(a, f), getattr(b, f))

    def test_override_applies_only_to_named_item(self):
        a = scenario_from(self.cfg, {'freight': 40}); b = mc.bridge_scenario(self.cfg, 'base')
        self.assertEqual(a.freight_usd_per_loaded_mt, 40)
        self.assertEqual(a.terminal_usd_per_delivered_mt, b.terminal_usd_per_delivered_mt)

    def test_override_outside_range_or_unknown_is_rejected(self):
        with self.assertRaises(ValueError): scenario_from(self.cfg, {'freight': 61})
        with self.assertRaises(KeyError): scenario_from(self.cfg, {'balancing_item': 5})

    def test_every_named_override_is_inside_its_documented_range(self):
        for sc in json.loads(Path(NAMED).read_text())['scenarios']:
            scenario_from(self.cfg, sc['overrides'])


OUT = Path('data/processed/named_scenarios.json')


@unittest.skipUnless(OUT.exists(), 'named_scenarios.json not present')
class TestOutputs(unittest.TestCase):
    def test_required_spread_rises_with_added_costs_in_every_quarter(self):
        sc = {s['id']: {q['quarter']: q['required_cpl'] for q in s['quarters']} for s in json.loads(OUT.read_text())['scenarios']}
        for q, v in sc['S_base'].items():
            self.assertLess(v, sc['S_freight_port'][q]); self.assertLess(sc['S_freight_port'][q], sc['S_full_cost'][q])
            self.assertLess(v, sc['S_weak_offtake'][q])

    def test_no_balancing_item_in_any_scenario(self):
        for s in json.loads(Path(NAMED).read_text())['scenarios']:
            self.assertNotIn('balancing', ' '.join(s['overrides']).lower())
            self.assertNotIn('other_unallocated', s['overrides'])


if __name__ == '__main__':
    unittest.main()
