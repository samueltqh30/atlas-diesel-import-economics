"""One-at-a-time sensitivity of the required commercial spread to each cost-stack item.

Arithmetic on the validated bridge engine; no calibration. Items are moved between their
low and high bounds (config/assumptions.json) holding all others at base. The result says
which uncertainties could matter, NOT which values are true.
"""
import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path

from . import model_config as mc
from .spread_anchor import DEFAULT_QUARTERLY, DEFAULT_REFERENCE, load_quarterly, required_spread_quarter
from .wholesale_bridge import BridgeScenario


def scenario_with(cfg, overrides):
    """Base stack with some items set to given values (item id -> number)."""
    c = json.loads(json.dumps(cfg))
    for i in c['cost_stack']:
        if i['id'] in overrides:
            i['base'] = overrides[i['id']]
            i['low'] = min(i['low'], overrides[i['id']])
            i['high'] = max(i['high'], overrides[i['id']])
    return mc.bridge_scenario(c, 'base')


def tornado(cfg, quarter, ref):
    base = required_spread_quarter(quarter, mc.bridge_scenario(cfg, 'base'), ref)['required_cpl']
    rows = []
    for i in cfg['cost_stack']:
        if i['id'] == 'required_contribution':
            continue   # decision parameter, not a market uncertainty
        lo = required_spread_quarter(quarter, scenario_with(cfg, {i['id']: i['low']}), ref)['required_cpl']
        hi = required_spread_quarter(quarter, scenario_with(cfg, {i['id']: i['high']}), ref)['required_cpl']
        rows.append({'item': i['id'], 'evidence_level': i['evidence_level'], 'low': i['low'], 'base': i['base'], 'high': i['high'],
                     'required_cpl_at_low': lo, 'required_cpl_at_high': hi, 'swing_cpl': hi - lo})
    rows.sort(key=lambda r: -r['swing_cpl'])
    return base, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quarter', default='2025Q3')
    ap.add_argument('--output', default='data/processed/required_spread_tornado.json')
    a = ap.parse_args()
    cfg = mc.load()
    q = next(x for x in load_quarterly(DEFAULT_QUARTERLY) if x['quarter'] == a.quarter)
    with open(DEFAULT_REFERENCE, newline='', encoding='utf-8') as f:
        ref = list(csv.DictReader(f))
    base, rows = tornado(cfg, q, ref)
    Path(a.output).write_text(json.dumps({'quarter': a.quarter, 'base_required_cpl': base, 'items': rows,
                                           'warning': 'one-at-a-time; bounds are scenario spans, not calibrated'}, indent=2))
    print(f'{a.quarter} base required spread {base:.2f} cpl')
    for r in rows:
        print(f"  {r['item']:22s} L={r['evidence_level']}  {r['low']}->{r['high']}: {r['required_cpl_at_low']:.2f} .. {r['required_cpl_at_high']:.2f}  swing {r['swing_cpl']:.2f} cpl")


if __name__ == '__main__':
    main()
