"""Run the unit-test suite and report exact counts, with every skip classified.

    python tools/run_checks.py            # prints the summary; writes build_output/test_summary_local.json (ignored, never in the manifest)
    python tools/run_checks.py --record   # also (re)writes release/test_summary.json (done by the release builders only)
    python tools/run_checks.py --require-deps   # also FAIL if any test was skipped for a missing optional dependency (use for a full, reproducible run)

Skips are classified so counts are reproducible and explainable:
  * data_withheld_by_design: tests that need private data (AIP/RBA files, private evidence). Fixed for a given tree: 39 in the public package.
  * optional_dependency_missing: tests that need an optional package (Streamlit's AppTest). 0 with `pip install -r requirements.lock.txt`;
    5 more skips if Streamlit is absent or too old, which is why a run can show 44 skipped instead of 39.
No bytecode is written (the child process runs with -B and PYTHONDONTWRITEBYTECODE=1) and any cache left by the tests is removed.
"""
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1]
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
r = subprocess.run([sys.executable, '-B', '-W', 'default', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=root, capture_output=True, text=True, env=env)
out = r.stderr + r.stdout
m = re.search(r'Ran (\d+) tests', out)
sk = re.search(r'skipped=(\d+)', out)
reasons = {}
for line in out.splitlines():
    s = re.search(r"\.\.\. skipped '(.*)'$", line)
    if s:
        reasons[s.group(1)] = reasons.get(s.group(1), 0) + 1
optional = sum(n for k, n in reasons.items() if re.search(r'not installed|unavailable|optional', k, re.I))
summary = {'date': datetime.date.today().isoformat(), 'python': platform.python_version(), 'tests_run': int(m.group(1)) if m else 0,
           'skipped': int(sk.group(1)) if sk else 0, 'skipped_data_withheld_by_design': (int(sk.group(1)) if sk else 0) - optional,
           'skipped_optional_dependency_missing': optional, 'ok': r.returncode == 0 and bool(m), 'warnings': len(re.findall(r'Warning', out)),
           'tree': 'public' if not (root / 'data/raw').exists() else 'private'}
if '--record' in sys.argv:
    (root / 'release').mkdir(exist_ok=True)
    (root / 'release/test_summary.json').write_text(json.dumps(summary, indent=2))
else:
    (root / 'build_output').mkdir(exist_ok=True)
    (root / 'build_output/test_summary_local.json').write_text(json.dumps(summary, indent=2))
for junk in list(root.rglob('__pycache__')) + list(root.rglob('.pytest_cache')):
    shutil.rmtree(junk, ignore_errors=True)
print(summary)
rec = root / 'release/test_summary.json'
if rec.exists() and '--record' not in sys.argv:
    old = json.loads(rec.read_text())
    if old.get('tree') == summary['tree'] and (old.get('tests_run'), old.get('skipped_data_withheld_by_design')) != (summary['tests_run'], summary['skipped_data_withheld_by_design']):
        print(f"NOTE: this run differs from the recorded release run (tests {summary['tests_run']} vs {old.get('tests_run')}, by-design skips "
              f"{summary['skipped_data_withheld_by_design']} vs {old.get('skipped_data_withheld_by_design')}).")
if optional:
    print(f'NOTE: {optional} test(s) skipped because an optional dependency is missing; install requirements.lock.txt for the full run.')
if not summary['ok']:
    print(out[-3000:])
if '--require-deps' in sys.argv and optional:
    print('FAILED: --require-deps and optional-dependency tests were skipped')
    sys.exit(2)
sys.exit(0 if summary['ok'] else 1)
