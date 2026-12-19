"""Required commercial spread under a few named, economically coherent scenarios.

Replaces reliance on the all-items-low / all-items-high envelope, whose corners are
not coherent commercial states. Values come from config/named_scenarios.json
(overrides on assumptions.json items); no pricing formula is duplicated: the
validated bridge engine is called through spread_anchor.required_spread_quarter.

    python -m src.named_scenarios  ->  data/processed/named_scenarios.json
"""
import csv
import json
from decimal import Decimal
from pathlib import Path

from . import model_config as mc
from .spread_anchor import DEFAULT_REFERENCE, load_quarterly, required_spread_quarter, DEFAULT_QUARTERLY
from .wholesale_bridge import BridgeScenario

NAMED = Path(__file__).resolve().parents[1] / 'config' / 'named_scenarios.json'


def scenario_from(cfg, overrides):
    """BridgeScenario from the base stack with item-id overrides (must lie within [low, high])."""
    items = {i['id']: dict(i) for i in cfg['cost_stack']}
    for k, v in overrides.items():
        if k not in items:
            raise KeyError(f'unknown cost-stack item {k}')
        if not (items[k]['low'] <= v <= items[k]['high']):
            raise ValueError(f'{k}={v} outside [{items[k]["low"]}, {items[k]["high"]}]')
        items[k]['base'] = v
    cfg2 = dict(cfg); cfg2['cost_stack'] = list(items.values())
    return BridgeScenario(name='named', **mc.engine_params(cfg2, 'base'))


def run(reference_path=DEFAULT_REFERENCE, quarterly_path=DEFAULT_QUARTERLY, observed_path='data/processed/observed_vs_required_spread.json'):
    cfg = mc.load()
    spec = json.loads(NAMED.read_text(encoding='utf-8'))
    with open(reference_path, newline='', encoding='utf-8') as f:
        ref = list(csv.DictReader(f))
    obs = {r['quarter']: r for r in json.loads(Path(observed_path).read_text())['quarterly']}
    out = {'status': spec['status'], 'primary_lag': 'lag_0d', 'scenarios': []}
    for sc in spec['scenarios']:
        s = scenario_from(cfg, sc['overrides'])
        qs = []
        for q in load_quarterly(quarterly_path):
            if q['quarter'] not in obs:
                continue
            req = required_spread_quarter(q, s, ref)['required_cpl']
            o0 = obs[q['quarter']]['observed']['lag_0d']['spread_cpl']
            qs.append({'quarter': q['quarter'], 'required_cpl': req, 'observed_lag0_cpl': o0, 'cushion_lag0_cpl': o0 - req})
        cush = [x['cushion_lag0_cpl'] for x in qs]
        out['scenarios'].append({**{k: sc[k] for k in ('id', 'label', 'overrides', 'narrative')},
                                 'mean_required_cpl': sum(x['required_cpl'] for x in qs) / len(qs),
                                 'mean_cushion_lag0_cpl': sum(cush) / len(cush), 'min_cushion_lag0_cpl': min(cush), 'max_cushion_lag0_cpl': max(cush),
                                 'quarters': qs})
    return out


def main():
    res = run()
    Path('data/processed/named_scenarios.json').write_text(json.dumps(res, indent=2))
    for s in res['scenarios']:
        print(f"{s['id']:16s} required {s['mean_required_cpl']:5.1f}  cushion(lag0) mean {s['mean_cushion_lag0_cpl']:5.1f} [{s['min_cushion_lag0_cpl']:.1f}, {s['max_cushion_lag0_cpl']:.1f}]")


if __name__ == '__main__':
    main()
