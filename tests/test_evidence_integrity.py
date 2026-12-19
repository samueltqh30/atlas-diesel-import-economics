import unittest
from pathlib import Path
from src.evidence_integrity import verify_register

@unittest.skipUnless(Path('evidence/ato/ATO historical-excise-rates-1-september-2026.xlsx').is_file(), 'Private evidence archive not present')
class EvidenceIntegrityTests(unittest.TestCase):
    def test_archived_source_checksums(self):
        result=verify_register()
        self.assertGreaterEqual(result['archived_verified'],17)
        self.assertGreaterEqual(result['not_archived'],1)
