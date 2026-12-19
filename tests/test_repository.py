import unittest
from pathlib import Path
from src.assumptions import FIELDS
from src.cargo_economics import CargoInputs
from src.pipeline import sha256

class RepositoryTests(unittest.TestCase):
    def test_original_fields_remain_required(self):
        self.assertIn('financed_days',FIELDS)
        self.assertNotIn('customs_duty_usd',FIELDS)
    def test_source_hash_is_deterministic(self):
        p=Path('config/bridge_scenarios.json')
        self.assertEqual(sha256(p),sha256(p))
        self.assertEqual(len(sha256(p)),64)
