import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APACHE_2_0_SHA256 = 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'   # apache.org/licenses/LICENSE-2.0.txt, retrieved 2026-12-15


class LicencePackTests(unittest.TestCase):
    def test_license_is_unmodified_apache_2_0(self):
        self.assertEqual(hashlib.sha256((ROOT / 'LICENSE').read_bytes()).hexdigest(), APACHE_2_0_SHA256)

    def test_notice_limits_scope_of_code_licence(self):
        n = (ROOT / 'NOTICE').read_text()
        for phrase in ('licensed under the Apache License, Version 2.0', 'applies ONLY to that original source code', 'all rights reserved', 'are NOT included in this repository'):
            self.assertIn(phrase, n)

    def test_third_party_notice_names_every_data_source_and_licence(self):
        t = (ROOT / 'THIRD_PARTY_NOTICES.md').read_text()
        for phrase in ('CC BY 4.0', 'AIP', 'RBA', 'Not included', 'Argus'):
            self.assertIn(phrase, t)

    def test_readme_states_scope(self):
        r = (ROOT / 'README.md').read_text()
        self.assertIn('Apache License 2.0', r)
        self.assertIn('all rights reserved by the author', r)


if __name__ == '__main__':
    unittest.main()
