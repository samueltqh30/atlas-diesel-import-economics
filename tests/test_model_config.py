import json, unittest
from decimal import Decimal
from pathlib import Path
from src import model_config as mc
from src.wholesale_bridge import BridgeScenario
from src.integrated_transaction import Transaction

ROOT = Path(__file__).resolve().parents[1]


class TestAssumptionsAuthority(unittest.TestCase):
    def setUp(self):
        self.cfg = mc.load()

    def test_base_stack_equals_bridge_defaults(self):
        base = mc.bridge_scenario(self.cfg, 'base')
        d = BridgeScenario(name='d')
        for f in ('loaded_mt', 'loss_fraction', 'freight_usd_per_loaded_mt', 'insurance_usd_per_loaded_mt', 'port_usd_per_delivered_mt',
                  'other_usd_per_loaded_mt', 'fixed_voyage_usd', 'terminal_usd_per_delivered_mt',
                  'wholesale_discount_usd_per_delivered_mt', 'required_contribution_usd_per_loaded_mt',
                  'annual_interest_fraction', 'financed_days'):
            self.assertEqual(getattr(base, f), getattr(d, f), f)

    def test_timing_and_finance_match_transaction_defaults(self):
        t = Transaction()
        tm = self.cfg['timing']
        self.assertEqual((t.product_payment_day, t.freight_payment_day, t.customs_payment_day, t.sale_receipt_day),
                         (tm['product_payment_day'], tm['freight_payment_day'], tm['customs_payment_day'], tm['sale_receipt_day']))
        self.assertEqual(Decimal(t.funding_rate), Decimal(str(self.cfg['finance']['funding_rate'])))
        self.assertEqual(Decimal(t.density_15_kg_per_litre), Decimal(str(self.cfg['cargo']['density_15_kg_per_litre'])))

    def test_legacy_json_configs_do_not_drift(self):
        ba = json.loads((ROOT / 'config' / 'bridge_scenarios.json').read_text())
        base = next(s for s in (ba if isinstance(ba, list) else ba.get('scenarios', ba)) if s.get('name') == 'base')
        eng = mc.engine_params(self.cfg, 'base')
        for k, v in base.items():
            if k in eng:
                self.assertEqual(Decimal(str(v)), Decimal(str(eng[k])), k)

    def test_every_item_classified_and_ordered(self):
        for i in self.cfg['cost_stack']:
            self.assertIn(i['evidence_level'], 'ABCDE')
            self.assertLessEqual(i['low'], i['base']); self.assertLessEqual(i['base'], i['high'])
            self.assertTrue(i['classification'] and i['source'] and i['note'])

    def test_no_item_is_labelled_observed_without_level_A_or_B(self):
        for i in self.cfg['cost_stack']:
            if i['classification'] == 'observed':
                self.assertIn(i['evidence_level'], 'AB')

    def test_high_stack_is_costlier_than_low_stack(self):
        lo, hi = mc.bridge_scenario(self.cfg, 'low'), mc.bridge_scenario(self.cfg, 'high')
        self.assertLess(lo.freight_usd_per_loaded_mt, hi.freight_usd_per_loaded_mt)
        self.assertLess(lo.other_usd_per_loaded_mt, hi.other_usd_per_loaded_mt)
        self.assertLess(lo.fixed_voyage_usd, hi.fixed_voyage_usd)

    def test_invalid_ordering_rejected(self):
        import tempfile
        bad = json.loads((ROOT / 'config' / 'assumptions.json').read_text())
        bad['cost_stack'][0]['low'] = bad['cost_stack'][0]['high'] + 1
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            json.dump(bad, f)
        with self.assertRaises(ValueError):
            mc.load(f.name)


if __name__ == '__main__':
    unittest.main()
