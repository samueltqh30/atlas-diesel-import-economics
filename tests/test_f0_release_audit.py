import unittest
from pathlib import Path
from src.f0_release_audit import audit

@unittest.skipUnless(Path('data/processed/d2_duty_annotated_reference.csv').is_file(), 'Private data absent')
class ReleaseAuditTests(unittest.TestCase):
    def test_reconciliation_passes_but_release_blocked(self):
        result=audit('config/integrated_transaction_example.json','data/processed/d2_duty_annotated_reference.csv')
        self.assertEqual(result['cross_module_reconciliation'],'PASS')
        self.assertFalse(result['publication_approved'])
        self.assertEqual(result['total_port_and_terminal_usd_per_delivered_mt'],'16')
        self.assertGreater(len(result['publication_blockers']),0)
