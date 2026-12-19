import csv, unittest
from pathlib import Path
from src import model_config as mc
from src import spread_sensitivity as ss
from src.spread_anchor import DEFAULT_QUARTERLY, DEFAULT_REFERENCE, load_quarterly

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / DEFAULT_REFERENCE


@unittest.skipUnless(REF.is_file(), 'private processed data not present')
class TestTornado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = mc.load()
        cls.q = next(x for x in load_quarterly(str(ROOT / DEFAULT_QUARTERLY)) if x['quarter'] == '2025Q3')
        with open(REF, newline='') as f:
            cls.ref = list(csv.DictReader(f))
        cls.base, cls.rows = ss.tornado(cls.cfg, cls.q, cls.ref)

    def test_every_cost_increase_raises_required_spread(self):
        for r in self.rows:
            self.assertGreaterEqual(r['required_cpl_at_high'], r['required_cpl_at_low'], r['item'])
            self.assertLessEqual(r['required_cpl_at_low'], self.base + 1e-9)
            self.assertGreaterEqual(r['required_cpl_at_high'], self.base - 1e-9)

    def test_sorted_by_swing_and_decision_parameter_excluded(self):
        sw = [r['swing_cpl'] for r in self.rows]
        self.assertEqual(sw, sorted(sw, reverse=True))
        self.assertNotIn('required_contribution', [r['item'] for r in self.rows])

    def test_freight_is_largest_single_uncertainty_at_current_ranges(self):
        self.assertEqual(self.rows[0]['item'], 'freight')

    def test_no_single_item_closes_observed_gap(self):
        """Documented finding: at 2025Q3 the observed spread (~16 cpl) exceeds the required spread with any ONE item at its bound."""
        for r in self.rows:
            self.assertLess(r['required_cpl_at_high'], 16.0, r['item'])


if __name__ == '__main__':
    unittest.main()
