"""Negative tests: the public-release scan must reject unsafe public trees AND zip archives.
Fixtures are built in temp dirs with pathlib only."""
import datetime as dt
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import public_scan  # noqa: E402


def _manifest(root: Path):
    lines = []
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.name != 'MANIFEST.sha256':
            lines.append(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}')
    (root / 'MANIFEST.sha256').write_text('\n'.join(lines) + '\n')


def _make_clean(tmp: Path) -> Path:
    r = tmp / 'atlas'
    (r / 'src').mkdir(parents=True)
    (r / 'README.md').write_text('# ATLAS\nHypothetical study.\n')
    (r / 'src' / 'a.py').write_text('X = 1\n')
    (r / 'data' / 'processed').mkdir(parents=True)
    (r / 'data' / 'processed' / 'duty_indexation_exposure.json').write_text('{"a": 1}\n')
    _manifest(r)
    return r


def _zip(root: Path, out: Path):
    with zipfile.ZipFile(out, 'w') as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():
                z.write(p, 'atlas/' + p.relative_to(root).as_posix())
    return out


def _weekly(path: Path):
    d0 = dt.date(2023, 1, 2)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('date,price\n' + ''.join(f'{d0 + dt.timedelta(days=7 * i)},{100 + i}\n' for i in range(150)))


def _inject_git(r): (r / '.git').mkdir(); (r / '.git' / 'HEAD').write_text('ref: refs/heads/main\n')
def _inject_venv(r): (r / '.venv' / 'bin').mkdir(parents=True); (r / '.venv' / 'bin' / 'python').write_text('x')
def _inject_raw(r): (r / 'data' / 'raw').mkdir(); (r / 'data' / 'raw' / 'x.csv').write_text('a\n1\n')
def _inject_evidence(r): (r / 'evidence' / 'aip').mkdir(parents=True); (r / 'evidence' / 'aip' / 'n.txt').write_text('x')
def _inject_port_pdf(r): (r / 'evidence' / 'port').mkdir(parents=True); (r / 'evidence' / 'port' / 'x.pdf').write_bytes(b'%PDF-1.4')
def _inject_pycache(r): (r / 'src' / '__pycache__').mkdir(); (r / 'src' / '__pycache__' / 'a.cpython-313.pyc').write_bytes(b'\x00\x01compiled')
def _inject_pyc_path(r): (r / 'src' / 'a.bin').write_bytes(b'\x00\x01/home/claude/atlas/build/src/a.py\x00')
def _inject_pytest_cache(r): (r / '.pytest_cache').mkdir(); (r / '.pytest_cache' / 'x').write_text('x')
def _inject_demo_output(r): (r / 'demo_output').mkdir(); (r / 'demo_output' / 'o.csv').write_text('a\n1\n')
def _inject_history(r): (r / 'docs' / 'history').mkdir(parents=True); (r / 'docs' / 'history' / 'notes.md').write_text('internal')
def _inject_request_draft(r): (r / 'docs').mkdir(exist_ok=True); (r / 'docs' / 'AIP_PERMISSION_REQUEST.md').write_text('draft')
def _inject_weekly_renamed(r): _weekly(r / 'data' / 'processed' / 'harmless_name.csv')
def _inject_credential(r): (r / 'src' / 'c.py').write_text('KEY = "AKIA' + 'ABCDEFGHIJKLMNOP"\n')
def _inject_token(r): (r / 'src' / 'c.py').write_text('t = "ghp_' + 'a' * 36 + '"\n')
def _inject_privkey(r): (r / 'src' / 'k.txt').write_text('-----BEGIN ' + 'RSA PRIVATE KEY-----\nabc\n')
def _inject_env(r): (r / '.env').write_text('TOKEN=abc\n')
def _inject_private_path(r): (r / 'src' / 'p.py').write_text("ROOT = '/home/claude/atlas/ATLAS/'\n")
def _inject_user_path(r): (r / 'src' / 'p.py').write_text("P = 'C:\\Users\\someone\\Desktop'\n")
def _inject_aip_processed(r): (r / 'data' / 'processed' / 'annual_summary.csv').write_text('year,mean\n2024,1\n')
def _inject_aip_paper(r): (r / 'docs').mkdir(exist_ok=True); (r / 'docs' / 'PAPER.pdf').write_bytes(b'%PDF-1.4')
def _inject_anchor(r): (r / 'config').mkdir(exist_ok=True); (r / 'config' / 'observed_spread_anchors.csv').write_text('anchor_id\nx\n')
def _inject_headline_text(r): (r / 'README.md').write_text('Observed spread averages ' + public_scan.AIP_RESULT_RX.pattern.split('|')[1].replace('\\', '').replace(' ?', ' ') + '.\n')
def _inject_internal_doc(r): (r / 'docs').mkdir(exist_ok=True); (r / 'docs' / 'RELEASE_READINESS_ASSESSMENT.md').write_text('internal')
def _inject_xlsx(r): (r / 'data' / 'processed' / 'x.xlsx').write_bytes(b'PK\x03\x04')


CASES = {
    '.git': (_inject_git, '.git'),
    '.venv': (_inject_venv, '.venv'),
    'data/raw': (_inject_raw, 'data/raw'),
    'evidence/aip': (_inject_evidence, 'evidence/aip'),
    'evidence/port': (_inject_port_pdf, 'evidence/port'),
    '__pycache__': (_inject_pycache, 'generated artefact'),
    'private path inside a binary file': (_inject_pyc_path, 'private path in binary'),
    '.pytest_cache': (_inject_pytest_cache, 'generated artefact'),
    'demo_output': (_inject_demo_output, 'generated artefact'),
    'docs/history': (_inject_history, 'docs/history'),
    'request draft': (_inject_request_draft, 'withheld'),
    'weekly series under harmless name': (_inject_weekly_renamed, 'weekly'),
    'aws key': (_inject_credential, 'credential'),
    'github token': (_inject_token, 'credential'),
    'private key': (_inject_privkey, 'credential'),
    '.env': (_inject_env, '.env'),
    'container path': (_inject_private_path, 'private path'),
    'windows user path': (_inject_user_path, 'private path'),
    'spreadsheet': (_inject_xlsx, '.xlsx'),
    'internal release-readiness document': (_inject_internal_doc, 'private-only'),
    'AIP-derived processed file not on allowlist': (_inject_aip_processed, 'allowlist'),
    'paper (AIP-derived results)': (_inject_aip_paper, 'permission not obtained'),
    'observed-spread anchor file': (_inject_anchor, 'permission not obtained'),

}



if public_scan.AIP_RESULT_RX is not None:     # marker list exists only in the private tree
    CASES['headline result quoted in text'] = (_inject_headline_text, 'AIP-derived result')


class PublicScanNegativeTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.addCleanup(self._td.cleanup)

    def test_clean_tree_and_zip_pass(self):
        clean = _make_clean(self.tmp)
        self.assertEqual(public_scan.scan_dir(clean), [])
        self.assertEqual(public_scan.scan_zip(_zip(clean, self.tmp / 'ok.zip')), [])

    def test_directory_and_zip_reject_each_unsafe_case(self):
        for name, (inject, needle) in CASES.items():
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as t:
                    t = Path(t)
                    clean = _make_clean(t)
                    inject(clean)
                    probs = public_scan.scan_dir(clean)
                    self.assertTrue(probs and any(needle.lower() in x.lower() for x in probs), ('dir', probs))
                    probs = public_scan.scan_zip(_zip(clean, t / 'bad.zip'))
                    self.assertTrue(probs and any(needle.lower() in x.lower() for x in probs), ('zip', probs))

    def test_zip_unsafe_members(self):
        z = self.tmp / 'u.zip'
        with zipfile.ZipFile(z, 'w') as zf:
            zf.writestr('atlas/README.md', 'x')
            zf.writestr('../evil.txt', 'x')
            zf.writestr('/abs/evil.txt', 'x')
        probs = public_scan.scan_zip(z)
        self.assertTrue(any('..' in p or 'unsafe' in p.lower() for p in probs), probs)
        self.assertGreaterEqual(len(probs), 2)

    def test_zip_manifest_mismatch_and_extra(self):
        clean = _make_clean(self.tmp)
        (clean / 'src' / 'a.py').write_text('X = 2\n')
        (clean / 'src' / 'extra.py').write_text('Y = 1\n')
        probs = public_scan.scan_zip(_zip(clean, self.tmp / 'm.zip'))
        self.assertTrue(any('manifest' in p.lower() for p in probs), probs)
        self.assertTrue(any('extra.py' in p for p in probs), probs)

    def test_scan_entrypoint_rejects_git_tree(self):
        tree = self.tmp / 'atlas'
        (tree / '.git').mkdir(parents=True)
        (tree / '.git' / 'HEAD').write_text('x')
        self.assertTrue(public_scan.scan(str(tree)))

    def test_cli_exit_code(self):
        tree = self.tmp / 'atlas'
        (tree / '.venv').mkdir(parents=True)
        (tree / '.venv' / 'x').write_text('x')
        r = subprocess.run([sys.executable, '-B', '-I', str(ROOT / 'tools' / 'public_scan.py'), str(tree)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_cleanup_is_idempotent_and_removes_only_generated_folders(self):
        tree = _make_clean(self.tmp)
        for d in ('src/__pycache__', '.pytest_cache', 'build_output/demo', 'demo_output'):
            (tree / d).mkdir(parents=True); (tree / d / 'x.pyc').write_bytes(b'x')
        self.assertTrue(any('generated artefact' in p for p in public_scan.scan_dir(tree)))
        self.assertEqual(public_scan.clean_generated(tree), 4)
        self.assertEqual(public_scan.clean_generated(tree), 0)
        self.assertFalse(any('generated artefact' in p for p in public_scan.scan_dir(tree)))
        self.assertTrue((tree / 'src' / 'a.py').exists())

    def test_real_private_tree_is_not_public_clean(self):
        if not (ROOT / 'data' / 'raw').exists():
            self.skipTest('public tree')
        self.assertTrue(public_scan.scan_dir(ROOT))


if __name__ == '__main__':
    unittest.main()


class ResultsProfileTests(unittest.TestCase):
    """The results edition lets computed results through, and nothing else that is AIP-derived."""

    def _results_tree(self, tmp: Path) -> Path:
        r = _make_clean(tmp)
        (r / 'release').mkdir()
        (r / 'release' / 'PROFILE').write_text('results\n')
        (r / 'README.md').write_text('# ATLAS\nSydney prices from the Australian Institute of Petroleum (AIP).\n')
        (r / 'THIRD_PARTY_NOTICES.md').write_text('AIP: permission has not been obtained.\n')
        (r / 'docs').mkdir()
        (r / 'docs' / 'DATA_RIGHTS_AND_LIMITATIONS.md').write_text('Permission has not been obtained.\n')
        (r / 'data' / 'processed' / 'headline_numbers.json').write_text('{"a": 1}\n')
        (r / 'docs' / 'PAPER.md').write_text('# Paper\n')
        _manifest(r)
        return r

    def test_results_tree_is_clean_but_code_profile_rejects_the_same_files(self):
        with tempfile.TemporaryDirectory() as t:
            r = self._results_tree(Path(t))
            self.assertEqual(public_scan.scan_dir(r), [])
            self.assertEqual(public_scan.scan_zip(_zip(r, Path(t) / 'r.zip')), [])
            (r / 'release' / 'PROFILE').write_text('code\n')
            _manifest(r)
            probs = public_scan.scan_dir(r)
            self.assertTrue(any('permission not obtained' in p for p in probs), probs)
            self.assertTrue(any('allowlist' in p for p in probs), probs)
        public_scan.RESULTS = False     # the profile is per scan; do not leak it into other tests

    def test_results_profile_still_blocks_series_anchors_and_raw_data(self):
        injections = {
            'weekly series': lambda r: _weekly(r / 'data' / 'processed' / 'x.csv'),
            'withheld series name': lambda r: (r / 'data' / 'processed' / 'sydney_diesel_weekly.csv').write_text('a\n1\n'),
            'anchor file': lambda r: (r / 'config').mkdir() or (r / 'config' / 'observed_spread_anchors.csv').write_text('a\n1\n'),
            'raw folder': lambda r: (r / 'data' / 'raw').mkdir() or (r / 'data' / 'raw' / 'x.csv').write_text('a\n1\n'),
            'spreadsheet': lambda r: (r / 'AIP.xlsx').write_bytes(b'PK'),
            'other processed file': lambda r: (r / 'data' / 'processed' / 'e1_annual_robustness.csv').write_text('a\n1\n'),
        }
        for name, inject in injections.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as t:
                r = self._results_tree(Path(t))
                inject(r)
                _manifest(r)
                self.assertTrue(public_scan.scan_dir(r), name)
                self.assertTrue(public_scan.scan_zip(_zip(r, Path(t) / 'b.zip')), name)

    def test_results_profile_requires_credit_and_plain_rights_wording(self):
        for name, (path, text, needle) in {
            'no AIP credit': ('README.md', '# ATLAS\nNo credit.\n', 'credit'),
            'no permission statement': ('docs/DATA_RIGHTS_AND_LIMITATIONS.md', 'All fine.\n', 'permission has not been obtained'),
            'described as refusal': ('THIRD_PARTY_NOTICES.md', 'Permission has not been obtained; AIP refused.\n', 'refusal'),
        }.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as t:
                r = self._results_tree(Path(t))
                (r / path).write_text(text)
                _manifest(r)
                probs = public_scan.scan_dir(r)
                self.assertTrue(any(needle in p.lower() for p in probs), probs)
        public_scan.RESULTS = False
