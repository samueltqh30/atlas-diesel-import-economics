"""Release gate: exits non-zero with a clear message if a required file or check is missing.

    python tools/release_gate.py            (private tree)
    python tools/release_gate.py --public   (public tree: also checks withheld data and the manifest)
"""
import hashlib, json, shutil, sys
from pathlib import Path

sys.dont_write_bytecode = True      # the gate must not create the bytecode its own scanner rejects

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
errors = []
GENERATED = ('__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', 'demo_output', 'build_output')
if '--public' in sys.argv:
    # Idempotent: ordinary commands (unit tests without -B, the demo, the example generator) leave regenerable caches or output folders.
    # Remove only those known generated folders before scanning, and say so. Anything else unexpected is still reported by the scanner.
    import public_scan
    n_removed = public_scan.clean_generated(ROOT)
    if n_removed:
        print(f'cleaned {n_removed} regenerable cache/output folder(s) before scanning')


def need(path):
    if not (ROOT / path).exists():
        errors.append(f'missing required file: {path}')


REQUIRED = ['docs/PAPER.md', 'docs/PAPER.pdf', 'docs/MEMO.html', 'docs/MEMO.pdf', 'docs/FACTSHEET.pdf', 'docs/PAPER.tpl.md', 'docs/MEMO.tpl.html',
            'docs/figures/fig1_observed_vs_required_spread.png', 'docs/figures/fig1_observed_vs_required_spread.pdf',
            'data/processed/headline_numbers.json', 'config/assumptions.json', 'config/named_scenarios.json', 'config/acc_quarterly_gasoil.csv',
            'DECISIONS.md', 'README.md', 'requirements.lock.txt', 'release/test_summary.json', 'demo/run_demo.py',
            'docs/ATLAS_Deck.pptx', 'docs/ATLAS_Deck.pdf', 'docs/WORKFLOW.md', 'config/release.json', 'tools/cross_check.py', 'tools/build_deck.js',
            'app/streamlit_app.py', 'src/dashboard_service.py', 'config/dashboard_scenarios.json', 'docs/M3_VALIDATION_REPORT.md',
            'docs/DATA_RIGHTS_REGISTER.md', 'docs/DEMO_SCRIPT.md', 'docs/QA_REPORT_M3.md']
PUBLIC = '--public' in sys.argv
if PUBLIC:     # code-only public package: documents and results built on AIP data are withheld by design
    REQUIRED = ['README.md', 'LICENSE', 'NOTICE', 'THIRD_PARTY_NOTICES.md', 'DECISIONS.md', 'requirements.lock.txt', 'release/test_summary.json',
                'demo/run_demo.py', 'config/assumptions.json', 'config/named_scenarios.json', 'config/acc_quarterly_gasoil.csv', 'config/release.json',
                'app/streamlit_app.py', 'src/dashboard_service.py', 'config/dashboard_scenarios.json', 'docs/DATA_RIGHTS_AND_LIMITATIONS.md',
                'docs/examples/synthetic_cargo_example.md', 'tools/verify_synthetic_example.py', 'tools/synthetic_example.py', 'docs/examples/fig_synthetic_decision_boundary.png', 'docs/examples/dashboard_synthetic_example.png',
                'docs/METHODOLOGY_AND_LIMITATIONS.md', 'docs/LEGAL_EVIDENCE_STATUS.md', 'tools/public_scan.py']
_results = PUBLIC and (ROOT / 'release/PROFILE').exists() and (ROOT / 'release/PROFILE').read_text().strip() == 'results'
if _results:     # results edition: the research documents must be present and carry this release's stamp
    REQUIRED = REQUIRED + ['docs/PAPER.pdf', 'docs/PAPER.md', 'docs/MEMO.pdf', 'docs/FACTSHEET.pdf', 'docs/ATLAS_Deck.pdf', 'docs/ATLAS_Deck.pptx',
                           'data/processed/headline_numbers.json', 'docs/figures/fig1_observed_vs_required_spread.png']
for f in REQUIRED:
    need(f)
# the employer PDF is a rendered file: its stamped release must match config/release.json
import shutil, subprocess
_pdf = ROOT / 'docs/examples/ATLAS_Illustrative_Cargo_Demonstration.pdf'
if _pdf.exists() and shutil.which('pdftotext'):
    _rel = json.loads((ROOT / 'config/release.json').read_text())['portfolio_release']
    _txt = subprocess.run(['pdftotext', str(_pdf), '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
    if f'portfolio release {_rel}' not in ' '.join(_txt.split()):
        errors.append(f'docs/examples PDF does not carry portfolio release {_rel}: re-run tools/render_example_pdf.py')
elif _pdf.exists():
    print('NOTE: pdftotext not found; the PDF release stamp was not checked')
if _results and shutil.which('pdftotext'):
    _rel2 = json.loads((ROOT / 'config/release.json').read_text())['portfolio_release']
    _pt = ' '.join(subprocess.run(['pdftotext', str(ROOT / 'docs/PAPER.pdf'), '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.split())
    if f'portfolio release v{_rel2}' not in _pt:
        errors.append(f'docs/PAPER.pdf does not carry portfolio release v{_rel2}: re-run tools/render_docs.py')
if PUBLIC:
    cfg = json.loads((ROOT / 'config/assumptions.json').read_text())
    ts = json.loads((ROOT / 'release/test_summary.json').read_text())
    if not ts['ok'] or ts['tests_run'] < 100:
        errors.append(f'test summary not clean: {ts}')
    if ts.get('skipped_optional_dependency_missing'):
        print('WARNING: the recorded test run skipped optional-dependency tests; rerun with requirements.lock.txt installed')
    if '[OWNER LEGAL NAME' in (ROOT / 'NOTICE').read_text():
        errors.append('NOTICE still has the owner-name placeholder')
elif not errors:
    import render_docs as rd
    paper = rd.fill((ROOT / 'docs/PAPER.tpl.md').read_text()).replace('__ACCC_TABLE__', rd.accc_table()).replace('__STACK_TABLE__', rd.stack_table())
    if paper != (ROOT / 'docs/PAPER.md').read_text():
        errors.append('docs/PAPER.md is stale: re-run tools/render_docs.py')
    if rd.fill((ROOT / 'docs/FACTSHEET.tpl.html').read_text().replace('\\$', '$')) != (ROOT / 'docs/FACTSHEET.html').read_text():
        errors.append('docs/FACTSHEET.html is stale: re-run tools/render_docs.py')
    if rd.fill((ROOT / 'docs/MEMO.tpl.html').read_text()) != (ROOT / 'docs/MEMO.html').read_text():
        errors.append('docs/MEMO.html is stale: re-run tools/render_docs.py')
    h = json.loads((ROOT / 'data/processed/headline_numbers.json').read_text())
    cfg = json.loads((ROOT / 'config/assumptions.json').read_text())
    if h['model_version'] != cfg['version']:
        errors.append(f"headline_numbers model_version {h['model_version']} != assumptions {cfg['version']}")
    ts = json.loads((ROOT / 'release/test_summary.json').read_text())
    if not ts['ok'] or ts['tests_run'] < 100:
        errors.append(f'test summary not clean: {ts}')
    if (ROOT / 'docs/PAPER.pdf').stat().st_mtime < (ROOT / 'docs/PAPER.md').stat().st_mtime - 5:
        errors.append('PAPER.pdf older than PAPER.md')
if '--public' in sys.argv:
    sys.path.insert(0, str(ROOT / 'tools'))
    import public_scan
    errors.extend('public scan: ' + f for f in public_scan.scan_dir(ROOT))
    man = ROOT / 'MANIFEST.sha256'
    if not man.exists():
        errors.append('MANIFEST.sha256 missing')
    else:
        for line in man.read_text().splitlines():
            digest, name = line.split('  ', 1)
            f = ROOT / name
            if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
                errors.append(f'manifest mismatch: {name}')
if '--public' in sys.argv:
    for _bad in ('.git', '.venv'):
        if (ROOT / _bad).exists():
            errors.append(f'{_bad} present in public tree (history may hold withheld data)')
import subprocess as _sp
if '--public' not in sys.argv and (ROOT / 'evidence/legislation/primary_text').exists():
    _l = _sp.run([sys.executable, '-B', str(ROOT / 'tools/verify_legal_text.py')], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if _l.returncode:
        errors.append('legal text archive check failed: ' + _l.stdout.strip().replace('\n', ' | '))
if not errors and not PUBLIC:
    _r = _sp.run([sys.executable, '-B', str(ROOT / 'tools/cross_check.py')], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if _r.returncode:
        errors.append('cross_check failed: ' + _r.stdout.strip().replace('\n', ' | '))
if errors:
    print('RELEASE GATE FAILED:'); [print(' -', e) for e in errors]; sys.exit(1)
print('RELEASE GATE PASSED')
