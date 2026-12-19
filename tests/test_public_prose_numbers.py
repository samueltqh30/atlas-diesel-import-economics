"""Public prose must not quote results derived from the withheld AIP-based analysis.

The release scan matches a private list of known figures; this test is a generic backstop that also runs in the public tree.
In the public documents, a line that talks about the observed spread, cushion, dispersion or elasticities must not carry a
decimal figure next to cpl, a percentage, a dollar amount or an s.d. Descriptions in words are fine.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_RESULTS = (ROOT / 'release/PROFILE').exists() and (ROOT / 'release/PROFILE').read_text().strip() == 'results'   # results edition: the README states findings on purpose
README = 'docs/public/README_PUBLIC.md' if (ROOT / 'docs/public/README_PUBLIC.md').exists() else 'README.md'   # the private README is not published
FILES = ['DECISIONS.md'] + ([] if _RESULTS else [README]) + [f'docs/{n}' for n in (
    'DATA_INVENTORY.md', 'METHODOLOGY_AND_LIMITATIONS.md', 'RELEASE_GATES.md', 'SOURCES_AND_VERIFICATION.md', 'TRANSACTION_MAP.md',
    'ISSUE_REGISTER_M2.md', 'EVIDENCE_REGISTER.md', 'WORKFLOW.md', 'M3_VALIDATION_REPORT.md', 'DEMO_SCRIPT.md', 'QA_REPORT_M2.md',
    'QA_REPORT_M3.md', 'LEGAL_EVIDENCE_STATUS.md', 'PORT_TERMINAL_COST_COMPARISON.md', 'DATA_RIGHTS_AND_LIMITATIONS.md')]
TOPIC = re.compile(r'(?i)observed|cushion|dispersion|\bs\.?d\.?\b|elasticit|lag \d|reference week|annual mean|peak (funding|liquidity)')
FIGURE = re.compile(r'(?<![\w.])[-−+]?\$?\d+\.\d+ ?(cpl|%|m\b|/MT)|\bs\.?d\.? ?\d|\(\d+\.\d+\)|\$\d[\d,]*(\.\d+)?m\b|\d+\.\d+/\d+\.\d+/\d+\.\d+|\d+\.\d+ \(\d+\.\d+\)')
# ACCC and statutory/ledger figures are public and unrelated to the AIP analysis
OK_LINE = re.compile(r'(?i)ACCC|ACN |Gasoil 10 ppm|per delivered MT = |legislation|s ?132|tariff|wharfage|navigation|pilotage|duty-exclusive|\$745|Playwright|x 0\.127')


class PublicProseNumbers(unittest.TestCase):
    def test_no_aip_derived_figures_in_public_prose(self):
        bad = []
        for rel in FILES:
            p = ROOT / rel
            if not p.exists():
                continue
            for i, line in enumerate(p.read_text(errors='ignore').splitlines(), 1):
                if TOPIC.search(line) and FIGURE.search(line) and not OK_LINE.search(line):
                    bad.append(f'{rel}:{i}: {line.strip()[:110]}')
        self.assertEqual(bad, [], 'figures that may derive from AIP data found in public prose:\n' + '\n'.join(bad))

    def test_backstop_catches_a_leak(self):
        sample = 'The observed spread averaged 12.3 cpl (s.d. 0.9) in the same quarter.'
        self.assertTrue(TOPIC.search(sample) and FIGURE.search(sample) and not OK_LINE.search(sample))
        words_only = 'The observed spread lies inside the required-spread envelope.'
        self.assertFalse(FIGURE.search(words_only))


if __name__ == '__main__':
    unittest.main()
