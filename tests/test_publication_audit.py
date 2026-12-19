import unittest
from src.publication_audit import audit

class PublicationAuditTests(unittest.TestCase):
    @unittest.skipUnless(__import__("pathlib").Path("evidence/aip/AIP_TGP_Data_11-Dec-2026.xlsx").is_file(), "Private evidence archive absent")
    def test_unarchived_notices_block_release(self):
        result=audit()
        self.assertFalse(result["publication_ready"])
        ids={x["source_id"] for x in result["pending_documentary_evidence"]}
        self.assertNotIn("ABF_ACN_2023_03",ids)
        self.assertIn("EXCISE_TEMP_2016",ids)
