import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from src.robustness import run,CASES
from src.wholesale_bridge import compute,BridgeScenario
from src.historical_research import load_rows
@unittest.skipUnless(Path("data/processed/d2_duty_annotated_reference.csv").is_file(), "Historical private dataset not present")
class RobustnessTests(unittest.TestCase):
 def test_density_changes_threshold(self):
  row=load_rows('data/processed/d2_duty_annotated_reference.csv')[0]
  a=compute(row,BridgeScenario('a'),density_kg_per_litre='0.820')
  b=compute(row,BridgeScenario('b'),density_kg_per_litre='0.850')
  self.assertNotEqual(a['max_fob_usd_per_loaded_mt_scenario'],b['max_fob_usd_per_loaded_mt_scenario'])
 def test_complete_reconciliation_and_direction(self):
  with TemporaryDirectory() as d:
   annual=run(output_dir=d)
   self.assertEqual(len(annual),len(CASES))
   self.assertTrue(all(x['direction_declined'] for x in annual))
   self.assertTrue((Path(d)/'e1_robustness_audit.json').exists())
