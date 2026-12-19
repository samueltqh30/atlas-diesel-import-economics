"""Thin dispatcher over the existing entry points. No logic lives here.

    python -m src.cli {rebuild|demo|docs|checks|gate|crosscheck} [args]
"""
import subprocess
import sys

COMMANDS = {
    'rebuild': [sys.executable, '-B', '-m', 'src.rebuild_all'],
    'demo': [sys.executable, '-B', '-m', 'demo.run_demo'],
    'docs': [sys.executable, '-B', 'tools/render_docs.py'],
    'checks': [sys.executable, '-B', 'tools/run_checks.py'],
    'gate': [sys.executable, '-B', 'tools/release_gate.py'],
    'crosscheck': [sys.executable, '-B', 'tools/cross_check.py'],
}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in COMMANDS:
        print(__doc__); return 2
    return subprocess.call(COMMANDS[argv[0]] + argv[1:])


if __name__ == '__main__':
    raise SystemExit(main())
