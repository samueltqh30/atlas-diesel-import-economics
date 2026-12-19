import json
import re
import unittest
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import synthetic_example as se  # noqa: E402


class SyntheticExampleTests(unittest.TestCase):
    def test_committed_example_matches_engine(self):
        _, data = se.build()
        committed = json.loads((ROOT / 'docs/examples/synthetic_cargo_example.json').read_text())
        self.assertEqual(json.loads(json.dumps(data, sort_keys=True, default=str)), committed)

    def test_every_input_is_labelled_synthetic(self):
        _, data = se.build()
        self.assertTrue(data['LABEL'].startswith('ILLUSTRATIVE CARGO EXAMPLE'))
        self.assertTrue(all(('ILLUSTRATIVE' in i['label']) or i['label'].startswith('AUTHENTIC STATUTORY') for i in data['inputs']))
        self.assertEqual([i['field'] for i in data['inputs'] if i['label'].startswith('AUTHENTIC')], ['customs_duty_rate_aud_per_litre'])

    def test_boundaries_are_consistent_with_the_engine(self):
        r, data = se.build()
        o = data['outputs']
        from src import dashboard_service as ds
        tgt = float(r.required_contribution_usd_per_loaded_mt)
        at = float(ds.contribution_per_mt(r, fob_benchmark_usd_per_mt=str(o['max_fob_usd_per_loaded_mt'])))
        self.assertAlmostEqual(at, tgt, delta=0.01)
        self.assertTrue(o['target_cleared'])
        self.assertLess(float(r.fob_benchmark_usd_per_mt), o['max_fob_usd_per_loaded_mt'])

    def test_wording_separates_illustrative_inputs_from_authentic_duty(self):
        text = (ROOT / 'docs/examples/synthetic_cargo_example.md').read_text()
        self.assertIn('authentic', text.lower())
        self.assertIn('2025/02', text)
        self.assertNotIn('fully synthetic', text.lower())

    def test_default_run_writes_only_to_scratch(self):
        import subprocess
        before = (ROOT / 'docs/examples/synthetic_cargo_example.json').read_bytes()
        r = subprocess.run([sys.executable, '-B', str(ROOT / 'tools/synthetic_example.py')], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('identical to committed docs/examples JSON: YES', r.stdout)
        self.assertEqual(before, (ROOT / 'docs/examples/synthetic_cargo_example.json').read_bytes())
        self.assertTrue((ROOT / 'build_output/synthetic_example/synthetic_cargo_example.json').exists())

    def test_independent_verifier_agrees(self):
        import subprocess
        r = subprocess.run([sys.executable, '-B', '-I', str(ROOT / 'tools/verify_synthetic_example.py')], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-1500:])
        self.assertIn('ALL AGREE', r.stdout)

    def test_documents_name_no_market_data_source(self):
        text = (ROOT / 'docs/examples/synthetic_cargo_example.md').read_text()
        self.assertIn('no AIP', text)
        self.assertNotRegex(text, r'(?i)week ending|AIP_WK|observed spread')


if __name__ == '__main__':
    unittest.main()
