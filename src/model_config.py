"""Single authoritative assumptions loader (audit milestone 2).

config/assumptions.json is the source of truth for the cost stack, timing, GST timing
and financing. Engines keep their own dataclass defaults only for backwards
compatibility; tests/test_model_config.py fails if they drift from this file.
"""
import json
from decimal import Decimal
from pathlib import Path

from .wholesale_bridge import BridgeScenario

DEFAULT_PATH = Path(__file__).resolve().parents[1] / 'config' / 'assumptions.json'
BOUNDS = ('base', 'low', 'high')


def load(path=DEFAULT_PATH):
    cfg = json.loads(Path(path).read_text(encoding='utf-8'))
    ids = [i['id'] for i in cfg['cost_stack']]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate cost-stack ids')
    for i in cfg['cost_stack']:
        if not (i['low'] <= i['base'] <= i['high']):
            raise ValueError(f"{i['id']}: require low <= base <= high")
        if i['evidence_level'] not in 'ABCDE' or len(i['evidence_level']) != 1:
            raise ValueError(f"{i['id']}: invalid evidence level")
    return cfg


def engine_params(cfg, bound='base'):
    """Aggregate itemised stack into BridgeScenario fields. Items sharing an engine field are summed."""
    if bound not in BOUNDS:
        raise ValueError(bound)
    out = {}
    for i in cfg['cost_stack']:
        f = i['engine_field']
        if f == 'loss_fraction':
            out[f] = Decimal(str(i[bound]))
        else:
            out[f] = out.get(f, Decimal(0)) + Decimal(str(i[bound]))
    out['loaded_mt'] = Decimal(str(cfg['cargo']['loaded_mt']))
    out['annual_interest_fraction'] = Decimal(str(cfg['finance']['funding_rate']))
    out['financed_days'] = int(cfg['finance']['bridge_financed_days'])
    return out


def bridge_scenario(cfg, bound='base'):
    return BridgeScenario(name=f'assumptions_{bound}', **engine_params(cfg, bound))


def stack_table(cfg):
    return [{k: i[k] for k in ('id', 'label', 'unit', 'base', 'low', 'high', 'evidence_level', 'classification')} for i in cfg['cost_stack']]
