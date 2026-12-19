"""Build the public tree from the private tree (deterministic). Usage: python tools/build_public.py OUTDIR"""
import hashlib, shutil, subprocess, sys
sys.dont_write_bytecode = True
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
RESULTS = '--results' in sys.argv          # results edition: owner-approved publication of computed results (AIP credited); see tools/public_scan.py
dst = Path([a for a in sys.argv[1:] if not a.startswith('--')][0]).resolve()
if dst.exists():
    shutil.rmtree(dst)
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'demo_output', 'build_output', '.git', '.venv', 'secrets.toml', '.pytest_cache', '.mypy_cache', '.ruff_cache', '*.egg-info', '.DS_Store'))
for f in ['src/atlas_audit.py', 'src/atlas_collect.py', 'src/atlas_discover.py', 'src/atlas_extract.py', 'src/atlas_seed.py', 'src/sofr_calibration.py',
          'src/tc7_calibration.py', 'src/gst_cashflow.py', 'tests/test_audit.py', 'tests/test_discovery.py', 'tests/test_extraction.py', 'tests/test_seed.py',
          'tests/test_sofr_calibration.py', 'tests/test_tc7_calibration.py', 'tests/test_d41.py']:
    (dst / f).unlink(missing_ok=True)
for d in ['data/raw', 'evidence/aip', 'evidence/ato', 'evidence/abf', 'evidence/baltic', 'evidence/legislation', 'evidence/nyfed', 'evidence/rba', 'evidence/port']:
    shutil.rmtree(dst / d, ignore_errors=True)
for f in ['sydney_diesel_daily.csv', 'sydney_diesel_weekly.csv', 'd1_sydney_weekly_reference.csv', 'd2_duty_annotated_reference.csv', 'd3_weekly_research.csv',
          'e1_weekly_robustness.csv', 'e32_sofr_weekly_publication_conservative.csv', 'duty_entry_lag_weekly.csv', 'sydney_diesel_history.png',
          'd1_sydney_weekly_reference.png', 'd2_fob_thresholds.csv', 'd2_cost_decomposition.csv', 'e33_financing_thresholds.csv']:
    (dst / 'data/processed' / f).unlink(missing_ok=True)
(dst / 'docs/history').mkdir(exist_ok=True)
keep = {'DATA_INVENTORY.md', 'METHODOLOGY_AND_LIMITATIONS.md', 'RELEASE_GATES.md', 'SOURCES_AND_VERIFICATION.md', 'TRANSACTION_MAP.md', 'ISSUE_REGISTER_M2.md',
        'EVIDENCE_REGISTER.md', 'WORKFLOW.md', 'M3_VALIDATION_REPORT.md', 'DEMO_SCRIPT.md', 'QA_REPORT_M3.md', 'LEGAL_EVIDENCE_STATUS.md', 'PORT_TERMINAL_COST_COMPARISON.md', 'QA_REPORT_M2.md', 'figures', 'examples', 'history'}
if RESULTS:
    keep |= {'PAPER.md', 'PAPER.pdf', 'MEMO.pdf', 'FACTSHEET.pdf', 'ATLAS_Deck.pptx', 'ATLAS_Deck.pdf'}
keep.discard('history')
for p in list((dst / 'docs').iterdir()):      # internal drafts, audits and request emails are NOT published (they stay in the private archive)
    if p.name not in keep:
        shutil.rmtree(p) if p.is_dir() else p.unlink()
# --- code-only profile (AIP permission not obtained, 2026-12-15): withhold everything derived from AIP data ---
import re
sys.path.insert(0, str(SRC / 'tools'))
import public_scan
for f in public_scan.AIP_DERIVED_PATHS - (public_scan.RESULTS_ALLOWED if RESULTS else set()):
    (dst / f).unlink(missing_ok=True)
for p in list((dst / 'data/processed').iterdir()):
    if p.name not in public_scan.PROCESSED_ALLOWLIST and not (RESULTS and p.name == 'headline_numbers.json'):
        p.unlink()
for f in ['tests/test_spread_anchor.py', 'tests/test_historical_research.py', 'tools/render_docs.py', 'tools/cross_check.py', 'tools/build_deck.js', 'release/e2e_browser_summary.json']:
    (dst / f).unlink(missing_ok=True)
if RESULTS:
    shutil.copy(SRC / 'docs/public/README_RESULTS.md', dst / 'README.md')
    shutil.copy(SRC / 'docs/public/DATA_RIGHTS_RESULTS.md', dst / 'docs/DATA_RIGHTS_AND_LIMITATIONS.md')
    shutil.copy(SRC / 'docs/public/THIRD_PARTY_NOTICES_RESULTS.md', dst / 'THIRD_PARTY_NOTICES.md')
    shutil.copy(SRC / 'docs/public/NOTICE_RESULTS', dst / 'NOTICE')
    (dst / 'release/PROFILE').write_text('results\n')
else:
    shutil.copy(SRC / 'docs/public/README_PUBLIC.md', dst / 'README.md')
    shutil.copy(SRC / 'docs/public/DATA_RIGHTS_AND_LIMITATIONS.md', dst / 'docs/DATA_RIGHTS_AND_LIMITATIONS.md')
shutil.rmtree(dst / 'docs/public', ignore_errors=True)
REDACT = None if RESULTS else public_scan.AIP_RESULT_RX
shutil.rmtree(dst / 'tools/private', ignore_errors=True)
n_red = 0
for md in list(dst.rglob('*.md')):
    if md.name == 'MANIFEST.sha256' or md.parent == dst and md.name == 'README.md':
        continue
    lines = md.read_text().split('\n')
    if REDACT is None:
        break
    new = ['[line withheld from the public build: it quotes results derived from AIP data]' if REDACT.search(l) else l for l in lines]
    if new != lines:
        n_red += sum(a != b for a, b in zip(lines, new)); md.write_text('\n'.join(new))
print('redacted lines', n_red)
import os
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')      # tests must not leave compiled bytecode (it embeds build paths)
r = subprocess.run([sys.executable, '-B', 'tools/run_checks.py', '--record', '--require-deps'], cwd=dst, capture_output=True, text=True, env=env)
print(r.stdout.strip() or r.stderr[-500:])
if r.returncode:
    raise SystemExit('public tests failed')
for junk in list(dst.rglob('__pycache__')) + list(dst.rglob('.pytest_cache')) + [dst / 'demo_output', dst / 'build_output']:
    shutil.rmtree(junk, ignore_errors=True)
for pyc in list(dst.rglob('*.pyc')):
    pyc.unlink()
lines = []
for p in sorted(dst.rglob('*')):
    if p.is_file() and p.name != 'MANIFEST.sha256':
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(dst).as_posix()}")
(dst / 'MANIFEST.sha256').write_text('\n'.join(lines) + '\n')
print('manifest entries', len(lines))
