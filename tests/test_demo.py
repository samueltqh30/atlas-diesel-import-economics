import unittest, subprocess, sys, tempfile, os
from pathlib import Path
from demo import run_demo


class TestDemo(unittest.TestCase):
    def test_demo_is_deterministic_and_labelled(self):
        a, b = run_demo.synthetic_reference(), run_demo.synthetic_reference()
        self.assertEqual(a, b)
        src = Path(run_demo.__file__).read_text()
        self.assertIn('SYNTHETIC', src.split('"""')[1])

    def test_demo_runs_and_engine_responds_to_costs(self):
        r = subprocess.run([sys.executable, '-B', '-m', 'demo.run_demo'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('SYNTHETIC DEMO', r.stdout)
        import csv
        with open('build_output/demo/synthetic_thresholds.csv') as fh:
            rows = list(csv.DictReader(fh))
        for x in rows:
            self.assertGreater(float(x['max_fob_usd_per_mt_base']), float(x['max_fob_usd_per_mt_full_cost_stress']))


if __name__ == '__main__':
    unittest.main()
