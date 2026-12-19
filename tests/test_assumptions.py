import json
import unittest
from pathlib import Path
from src.assumptions import cargo_from_register, validate_register, run
from src.cargo_economics import evaluate

ROOT=Path(__file__).resolve().parents[1]

class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.rows=json.loads((ROOT/'config/cargo_assumptions.json').read_text())
    def test_valid(self):
        self.assertTrue(validate_register(self.rows))
    def test_missing_field(self):
        with self.assertRaises(ValueError): validate_register(self.rows[:-1])
    def test_missing_source(self):
        self.rows[0]['source']=''
        with self.assertRaises(ValueError): validate_register(self.rows)
    def test_observed_needs_provenance(self):
        self.rows[0]['kind']='OBSERVED'
        with self.assertRaises(ValueError): validate_register(self.rows)
    def test_economics_compatibility(self):
        result=evaluate(cargo_from_register(self.rows))
        self.assertGreater(result['contribution_usd'],0)
    def test_non_executable_label(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            result=run(ROOT/'config/cargo_assumptions.json',Path(d)/'out.json')
            self.assertEqual(result['classification'],'SCENARIO_NOT_EXECUTABLE')
            self.assertTrue(result['all_inputs_hypothetical'])

if __name__=='__main__': unittest.main()
