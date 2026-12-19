import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.rba_source import verify, read_sources, csv_bytes

@unittest.skipUnless(Path("evidence/rba/2018-2022.xlsx").is_file() and Path("evidence/rba/2023-current.xlsx").is_file(), "Original RBA XLSX archives not included")
class RbaSourceTests(unittest.TestCase):
    def test_originals_match_cleaned_csv(self):
        self.assertEqual(verify()['status'], 'PASS')

    def test_one_changed_rate_fails(self):
        observations, _ = read_sources(['evidence/rba/2018-2022.xlsx', 'evidence/rba/2023-current.xlsx'])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'fx.csv'
            p.write_bytes(csv_bytes(observations))
            with p.open(newline='') as fh:
                rows = list(csv.reader(fh))
            rows[1][1] = '0.9999'
            with p.open('w', newline='') as f:
                csv.writer(f).writerows(rows)
            with self.assertRaisesRegex(ValueError, 'value_mismatches'):
                verify(target=p)

    def test_missing_observation_fails(self):
        observations, _ = read_sources(['evidence/rba/2018-2022.xlsx', 'evidence/rba/2023-current.xlsx'])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'fx.csv'
            observations.pop(next(iter(observations)))
            p.write_bytes(csv_bytes(observations))
            with self.assertRaisesRegex(ValueError, 'missing_dates'):
                verify(target=p)
