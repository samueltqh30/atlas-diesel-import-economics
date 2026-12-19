"""Content-based safety scan for a PUBLIC tree or a PUBLIC ZIP archive.

    python tools/public_scan.py DIR_OR_ZIP

Returns a list of problems (empty = clean). Used by tools/release_gate.py and tests/test_public_scan.py.
It checks names AND content, so a renamed restricted file is still caught:
  1. forbidden folders / files (.git, .venv, .env, keys, secrets, spreadsheets, raw-data folders)
  2. weekly-series signature: a CSV/JSON/text file with many distinct 2023-2025 dates (AIP/RBA weekly data and anything derived from it)
  3. credentials (cloud keys, tokens, private keys, assignments of long secrets)
  4. private paths (container paths, user home directories) and author metadata in Office/PDF files
  5. ZIP-only: absolute paths, '..' traversal, symlinks, duplicate names, members not in MANIFEST.sha256 or with a wrong hash
"""
from __future__ import annotations

import sys as _sys
_sys.dont_write_bytecode = True
import hashlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

FORBIDDEN_DIRS = {'.git', '.venv', 'venv', '.ssh', '.aws', '.idea', '.vscode', 'node_modules', 'secrets'}
# Generated artefacts must never ship (compiled bytecode embeds build paths; caches and demo output are run products).
GENERATED_DIRS = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', '.ipynb_checkpoints', 'demo_output', 'build_output'}
GENERATED_SUFFIXES = {'.pyc', '.pyo', '.pyd', '.log', '.tmp', '.bak', '.swp'}
GENERATED_NAMES = {'.DS_Store', 'Thumbs.db'}
FORBIDDEN_RAW_PREFIXES = ('data/raw', 'evidence/aip', 'evidence/rba', 'evidence/nyfed', 'evidence/ato', 'evidence/abf',
                          'evidence/baltic', 'evidence/legislation', 'evidence/port',
                          'docs/history')   # internal drafts, audits and data-request emails stay private
FORBIDDEN_NAMES = {'.env', 'credentials.json', 'secrets.toml', 'id_rsa', 'id_ed25519', '.netrc', '.pypirc', '.npmrc'}
FORBIDDEN_SUFFIXES = {'.pem', '.key', '.p12', '.pfx', '.xlsx', '.xlsm', '.xls', '.sqlite', '.db'}
WITHHELD_NAMES = {'sydney_diesel_daily.csv', 'sydney_diesel_weekly.csv', 'd1_sydney_weekly_reference.csv', 'd2_duty_annotated_reference.csv',
                  'd3_weekly_research.csv', 'd2_fob_thresholds.csv', 'e33_financing_thresholds.csv', 'e32_sofr_weekly_publication_conservative.csv',
                  'e1_weekly_robustness.csv', 'duty_entry_lag_weekly.csv', 'd2_cost_decomposition.csv',
                  'AIP_PERMISSION_REQUEST.md', 'DATA_REQUEST_EMAILS.md'}
# Legitimate small date tables (12 quarters, 15 duty periods, 52-point synthetic demo are well under the weekly threshold).
# AIP permission has not been obtained (2026-12-15, owner report; no written reply on file): outputs derived from AIP data, including aggregates and the
# documents built on them, are private-only. Everything in data/processed except an audited allowlist is rejected.
AIP_DERIVED_PATHS = {
    'config/observed_spread_anchors.csv', 'docs/PAPER.md', 'docs/PAPER.pdf', 'docs/PAPER.tpl.md', 'docs/MEMO.html', 'docs/MEMO.pdf', 'docs/MEMO.tpl.html',
    'docs/FACTSHEET.html', 'docs/FACTSHEET.pdf', 'docs/FACTSHEET.tpl.html', 'docs/ATLAS_Deck.pptx', 'docs/ATLAS_Deck.pdf',
    'docs/figures/fig1_observed_vs_required_spread.png', 'docs/figures/fig1_observed_vs_required_spread.pdf',
    'docs/figures/fig2_required_spread_range_by_item.png', 'docs/figures/fig2_required_spread_range_by_item.pdf',
    'docs/figures/fig3_peak_funding.png', 'docs/figures/fig3_peak_funding.pdf',
    'docs/figures/fig4_duty_indexation_exposure.png', 'docs/figures/fig4_duty_indexation_exposure.pdf',
    'data/processed/headline_numbers.json'}
PRIVATE_ONLY_DOCS = {'docs/RELEASE_READINESS_ASSESSMENT.md', 'docs/PUBLICATION_CHECKLIST.md', 'docs/DATA_RIGHTS_REGISTER.md', 'docs/RELEASE_HARDENING_REPORT.md',
                     'docs/RBA_TERMS_ANALYSIS.md', 'docs/LICENCE_RECOMMENDATION.md', 'docs/RELEASE_HISTORY.md', 'docs/AIP_PERMISSION_REQUEST.md'}
# RESULTS edition (owner decision, 2026-12-19): the owner chose to publish results computed from AIP data, with AIP credited as the source.
# Permission has still not been obtained. This profile lets exactly these derived files through; AIP/RBA raw files, weekly or daily series and
# Argus-derived series stay blocked, and the profile is only active when the tree itself carries release/PROFILE = results.
RESULTS_ALLOWED = {
    'docs/PAPER.md', 'docs/PAPER.pdf', 'docs/MEMO.pdf', 'docs/FACTSHEET.pdf', 'docs/ATLAS_Deck.pptx', 'docs/ATLAS_Deck.pdf',
    'docs/figures/fig1_observed_vs_required_spread.png', 'docs/figures/fig1_observed_vs_required_spread.pdf',
    'docs/figures/fig2_required_spread_range_by_item.png', 'docs/figures/fig2_required_spread_range_by_item.pdf',
    'docs/figures/fig3_peak_funding.png', 'docs/figures/fig3_peak_funding.pdf',
    'docs/figures/fig4_duty_indexation_exposure.png', 'docs/figures/fig4_duty_indexation_exposure.pdf',
    'data/processed/headline_numbers.json'}
RESULTS = False          # set per scan from the tree's own release/PROFILE file
PROCESSED_ALLOWLIST = {'duty_indexation_exposure.json', 'd44d_cashflow_example.json', 'e32_sofr_audit.json', 'rba_source_audit.json',
                       'port_terminal_bottom_up.json', 'README.md', '.gitkeep'}
_MARKER_FILE = Path(__file__).resolve().parent / 'private' / 'aip_markers.txt'   # private-only: listing the numbers would itself publish them


def _load_markers():
    if not _MARKER_FILE.exists():
        return None
    pats = [l.strip() for l in _MARKER_FILE.read_text().splitlines() if l.strip()]
    return re.compile('|'.join(pats))


AIP_RESULT_RX = _load_markers()
WEEKLY_DATE_THRESHOLD = 60
DATE_RE = re.compile(r'\b20(?:2[2-6])-\d{2}-\d{2}\b')
TEXT_SUFFIXES = {'.csv', '.json', '.md', '.txt', '.py', '.js', '.html', '.toml', '.cfg', '.ini', '.yml', '.yaml', '.tpl', '.sha256', '.lock'}
CRED_PATTERNS = {
    'aws access key': re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
    'private key block': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY'),
    'github token': re.compile(r'\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}'),
    'anthropic/openai key': re.compile(r'\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}'),
    'slack token': re.compile(r'\bxox[abprs]-[A-Za-z0-9-]{10,}'),
    'secret assignment': re.compile(r'(?i)\b(?:api[_-]?key|secret|passwd|password|token|bearer)\b["\']?\s*[:=]\s*["\'][A-Za-z0-9_\-/+=.]{12,}["\']'),
}
PATH_PATTERNS = {
    'container path /home/': re.compile(r'/home/(?!runner/work)[A-Za-z0-9_.-]+/'),
    'container path /mnt/user-data': re.compile(r'/mnt/user-data'),
    'root home path': re.compile(r'(?<![A-Za-z0-9_.])/root/(?:\.|[A-Za-z])'),
    'macOS home path': re.compile(r'/Users/[A-Za-z0-9_.-]+/'),
    'Windows user path': re.compile(r'[A-Za-z]:\\+Users\\+[A-Za-z0-9_. -]+'),
}
# Files that must contain the patterns above as literals (this scanner and its tests) are exempt from content scanning only.
CONTENT_EXEMPT = {'tools/public_scan.py', 'tests/test_public_scan.py', 'tools/build_public.py'}


def _scan_text(rel, text, problems):
    if rel in CONTENT_EXEMPT:
        return
    for label, rx in CRED_PATTERNS.items():
        if rx.search(text):
            problems.append(f'credential-like content ({label}): {rel}')
    for label, rx in PATH_PATTERNS.items():
        m = rx.search(text)
        if m:
            problems.append(f'private path ({label}: {m.group(0)[:40]}): {rel}')
    m = AIP_RESULT_RX.search(text) if (AIP_RESULT_RX and not RESULTS) else None
    if m:
        problems.append(f'AIP-derived result in public text ({m.group(0)}): {rel}')
    if len(set(DATE_RE.findall(text))) > WEEKLY_DATE_THRESHOLD:
        problems.append(f'weekly-series signature (>{WEEKLY_DATE_THRESHOLD} distinct dates): {rel}')


def _scan_name(rel, problems, is_dir=False):
    parts = PurePosixPath(rel).parts
    name = parts[-1] if parts else ''
    for p in parts:
        if p in FORBIDDEN_DIRS:
            problems.append(f'forbidden folder {p!r}: {rel}')
            break
    low = rel.lower()
    if any(low == pre or low.startswith(pre + '/') for pre in FORBIDDEN_RAW_PREFIXES):
        problems.append(f'restricted raw-data location: {rel}')
    for p in parts:
        if p in GENERATED_DIRS or p.endswith('.egg-info'):
            problems.append(f'generated artefact folder {p!r}: {rel}')
            break
    if PurePosixPath(name).suffix.lower() in GENERATED_SUFFIXES or name in GENERATED_NAMES:
        problems.append(f'generated artefact file: {rel}')
    if name in FORBIDDEN_NAMES or name.startswith('.env'):
        problems.append(f'forbidden file name: {rel}')
    if PurePosixPath(name).suffix.lower() in FORBIDDEN_SUFFIXES:
        problems.append(f'forbidden file type: {rel}')
    if (rel in AIP_DERIVED_PATHS and not (RESULTS and rel in RESULTS_ALLOWED)) or rel.startswith('tools/private/'):
        problems.append(f'AIP-derived output or document (permission not obtained): {rel}')
    if rel in PRIVATE_ONLY_DOCS:
        problems.append(f'private-only internal document: {rel}')
    if len(parts) >= 3 and parts[0] == 'data' and parts[1] == 'processed' and name not in PROCESSED_ALLOWLIST and not (RESULTS and rel in RESULTS_ALLOWED):
        problems.append(f'data/processed file not on the audited allowlist: {rel}')
    if name in WITHHELD_NAMES:
        problems.append(f'withheld AIP/RBA-derived series: {rel}')


def _scan_office(rel, data, problems):
    """pptx/docx/xlsx: scan XML parts as text and flag author/last-modified-by metadata that looks personal or path-like."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        problems.append(f'corrupt office file: {rel}')
        return
    for n in zf.namelist():
        if n.endswith(('.xml', '.rels')):
            _scan_text(f'{rel}!{n}', zf.read(n).decode('utf-8', 'replace'), problems)
    if 'docProps/core.xml' in zf.namelist():
        core = zf.read('docProps/core.xml').decode('utf-8', 'replace')
        for tag in ('dc:creator', 'cp:lastModifiedBy'):
            m = re.search(rf'<{tag}>([^<]*)</{tag}>', core)
            if m and re.search(r'[/\\@]', m.group(1)):
                problems.append(f'path/email-like {tag} metadata ({m.group(1)[:40]}): {rel}')


def _scan_pdf(rel, data, problems):
    if not shutil.which('pdftotext'):
        problems.append(f'cannot scan PDF (pdftotext missing): {rel}')
        return
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / 'x.pdf'
        f.write_bytes(data)
        txt = subprocess.run(['pdftotext', '-q', str(f), '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout or ''
        info = subprocess.run(['pdfinfo', str(f)], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
    _scan_text(rel + '!text', txt, problems)
    _scan_text(rel + '!info', info, problems)


def _scan_blob(rel, data, problems):
    suffix = PurePosixPath(rel).suffix.lower()
    if suffix in {'.pptx', '.docx'}:
        _scan_office(rel, data, problems)
    elif suffix == '.pdf':
        _scan_pdf(rel, data, problems)
    elif suffix in TEXT_SUFFIXES or suffix == '':
        _scan_text(rel, data.decode('utf-8', 'replace'), problems)
    else:   # images, bytecode and any other binary: look for private paths in the raw bytes
        for label, rx in PATH_PATTERNS.items():
            if rx.search(data.decode('latin-1')):
                problems.append(f'private path in binary file ({label}): {rel}')


def clean_generated(root) -> int:
    """Remove regenerable cache/output folders (bytecode, test caches, demo/example scratch) from a tree; returns how many were removed.
    Nothing else is touched: unexpected files are still reported by the scan."""
    root = Path(root)
    found = [p for p in root.rglob('*') if p.is_dir() and p.name in GENERATED_DIRS and '.git' not in p.parts and '.venv' not in p.parts]
    n = 0
    for p in sorted(found, key=lambda q: len(q.parts)):
        if p.exists():
            shutil.rmtree(p, ignore_errors=True); n += 1
    return n


def _results_rules(read, problems):
    """Extra requirements for the results edition: AIP must be credited, and the rights note must say permission has not been obtained."""
    readme, rights, notices = read('README.md'), read('docs/DATA_RIGHTS_AND_LIMITATIONS.md'), read('THIRD_PARTY_NOTICES.md')
    if 'Australian Institute of Petroleum' not in readme:
        problems.append('results edition: README does not credit the Australian Institute of Petroleum')
    for label, text in (('rights note', rights), ('third-party notices', notices)):
        if 'permission' not in text.lower() or 'not been obtained' not in text.lower():
            problems.append(f'results edition: {label} must state that permission has not been obtained')
        if re.search(r'(?i)written refusal|refused', text):
            problems.append(f'results edition: {label} must not describe the missing permission as a refusal')


def scan_dir(root) -> list:
    global RESULTS
    root = Path(root)
    problems = []
    pf = root / 'release' / 'PROFILE'
    RESULTS = pf.exists() and pf.read_text().strip() == 'results'
    if RESULTS:
        _results_rules(lambda r: (root / r).read_text() if (root / r).exists() else '', problems)
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            problems.append(f'symlink in tree: {rel}')
            continue
        _scan_name(rel, problems)
        if p.is_file():
            _scan_blob(rel, p.read_bytes(), problems)
    problems += _manifest_check_dir(root)
    return problems


def _manifest_lines(text):
    out = {}
    for line in text.splitlines():
        if line.strip():
            digest, name = line.split('  ', 1)
            out[name] = digest
    return out


def _manifest_check_dir(root):
    man = root / 'MANIFEST.sha256'
    if not man.exists():
        return ['MANIFEST.sha256 missing']
    listed = _manifest_lines(man.read_text())
    problems = []
    actual = {p.relative_to(root).as_posix(): p for p in root.rglob('*') if p.is_file() and p.name != 'MANIFEST.sha256'
}
    for name, digest in listed.items():
        f = root / name
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            problems.append(f'manifest mismatch: {name}')
    for name in sorted(set(actual) - set(listed)):
        problems.append(f'file not in manifest: {name}')
    return problems


def scan_zip(zip_path) -> list:
    global RESULTS
    problems = []
    zf = zipfile.ZipFile(zip_path)
    names = [i.filename for i in zf.infolist()]
    if len(names) != len(set(names)):
        problems.append('duplicate member names in zip')
    top = {PurePosixPath(n).parts[0] for n in names if n}
    prefix = ''
    if len(top) == 1 and not (PurePosixPath(sorted(top)[0]).suffix):
        prefix = sorted(top)[0] + '/'
    manifest = None
    members = {}
    RESULTS = (prefix + 'release/PROFILE') in names and zf.read(prefix + 'release/PROFILE').decode().strip() == 'results'   # decide the profile before scanning anything
    for info in zf.infolist():
        n = info.filename
        if n.startswith('/') or '..' in PurePosixPath(n).parts or re.match(r'^[A-Za-z]:', n):
            problems.append(f'unsafe member path: {n}')
            continue
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            problems.append(f'symlink member: {n}')
            continue
        rel = n[len(prefix):] if prefix and n.startswith(prefix) else n
        if not rel:
            continue
        _scan_name(rel.rstrip('/'), problems)
        if info.is_dir():
            continue
        data = zf.read(info)
        members[rel] = data
        if rel == 'MANIFEST.sha256':
            manifest = data.decode()
        _scan_blob(rel, data, problems)
    if RESULTS:
        _results_rules(lambda r: members.get(r, b'').decode('utf-8', 'replace'), problems)
    if manifest is None:
        problems.append('MANIFEST.sha256 missing from zip')
    else:
        listed = _manifest_lines(manifest)
        for name, digest in listed.items():
            if name not in members or hashlib.sha256(members[name]).hexdigest() != digest:
                problems.append(f'manifest mismatch in zip: {name}')
        for name in sorted(set(members) - set(listed) - {'MANIFEST.sha256'}):
            problems.append(f'zip member not in manifest: {name}')
    return problems


def scan(target) -> list:
    t = Path(target)
    return scan_zip(t) if t.is_file() and t.suffix == '.zip' else scan_dir(t)


if __name__ == '__main__':
    issues = scan(sys.argv[1])
    if issues:
        print('PUBLIC SCAN FAILED:')
        for i in issues:
            print(' -', i)
        sys.exit(1)
    print('PUBLIC SCAN CLEAN:', sys.argv[1])
