"""One command to regenerate every output in data/processed from raw inputs and config.

    python -m src.rebuild_all

Order matters: the weekly reference file feeds every later stage. Fails fast on the
first non-zero exit. (Audit A-06: outputs previously needed 8+ separate commands.)
"""
import subprocess
import sys

STEPS = [
    ('core pipeline (7 stages)', ['-m', 'src.pipeline']),
    ('SOFR alignment', ['-m', 'src.sofr_e32']),
    ('SOFR-linked financing sensitivity', ['-m', 'src.e33_financing']),
    ('integrated transaction (reference week)', ['-m', 'src.integrated_transaction']),
    ('working-capital ledger', ['-m', 'src.working_capital']),
    ('pricing reconciliation', ['-m', 'src.pricing_reconciliation']),
    ('cargo decision boundaries', ['-m', 'src.cargo_decision', '--week', '2025-02-07']),
    ('consistency audit', ['-m', 'src.e36_consistency', '--week', '2025-02-07']),
    ('GST-funded vs deferred scenarios', ['-m', 'src.gst_scenarios']),
    ('observed vs required spread', ['-m', 'src.spread_anchor']),
    ('named scenarios', ['-m', 'src.named_scenarios']),
    ('required-spread sensitivity', ['-m', 'src.spread_sensitivity']),
    ('duty entry-lag exposure', ['-m', 'src.duty_entry_lag']),
    ('headline numbers', ['-m', 'src.headline_numbers']),
    ('figures', ['-m', 'src.figures']),
    ('release audit', ['-m', 'src.f0_release_audit']),
]


def main():
    for label, args in STEPS:
        print(f'== {label}', flush=True)
        r = subprocess.run([sys.executable, '-B'] + args, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-2000:]); print(r.stderr[-2000:])
            raise SystemExit(f'FAILED: {label}')
    print('All steps completed.')


if __name__ == '__main__':
    main()
