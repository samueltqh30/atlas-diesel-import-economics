"""Single source of every number quoted in the paper, memo, README and factsheet.

Reads validated outputs (and calls the bridge engine for elasticities), writes
data/processed/headline_numbers.json. Documents are rendered from that file by
tools/render_docs.py, so a number cannot differ between paper, memo and model.

    python -m src.headline_numbers
"""
import csv
import json
import statistics as st
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from . import model_config as mc
from .wholesale_bridge import compute

P = Path('data/processed')
REF = P / 'd2_duty_annotated_reference.csv'


def _spread():
    q = sorted(json.loads(Path(P / 'observed_vs_required_spread.json').read_text())['quarterly'], key=lambda r: r['quarter'])
    h = {'n_quarters': len(q), 'n_direct': sum(r['gasoil_obs_type'] == 'direct' for r in q),
         'n_derived': sum(r['gasoil_obs_type'] != 'direct' for r in q)}
    gas = [r['gasoil10ppm_cpl'] for r in q]
    dg = [gas[i] - gas[i - 1] for i in range(1, len(q))]
    for lag in ('lag_0d', 'lag_7d', 'lag_11d'):
        o = [r['observed'][lag]['spread_cpl'] for r in q]
        h[lag] = {'mean': st.mean(o), 'sd': st.stdev(o), 'min': min(o), 'max': max(o), 'corr_dgasoil': st.correlation(o[1:], dg)}
    o0 = [r['observed']['lag_0d']['spread_cpl'] for r in q]
    idx = [i for i, r in enumerate(q) if r['gasoil_obs_type'] == 'direct']
    h['direct_only_lag0_mean'] = st.mean(o0[i] for i in idx)
    h['derived_only_lag0_mean'] = st.mean(o0[i] for i in range(len(q)) if i not in idx)
    rb = [r['required_commercial_spread_cpl'] for r in q]
    h['required_base'] = {'min': min(r['base'] for r in rb), 'max': max(r['base'] for r in rb), 'mean': st.mean(r['base'] for r in rb)}
    h['envelope'] = {'min': min(r['low'] for r in rb), 'max': max(r['high'] for r in rb)}
    h['inside_envelope_lag0'] = sum(r['required_commercial_spread_cpl']['low'] <= r['observed']['lag_0d']['spread_cpl'] <= r['required_commercial_spread_cpl']['high'] for r in q)
    c = [r['cushion_cpl']['lag_0d']['base'] for r in q]
    h['cushion_base_lag0'] = {'mean': st.mean(c), 'sd': st.stdev(c), 'min': min(c), 'max': max(c)}
    return h


def _named():
    return {s['id']: {'mean_required': s['mean_required_cpl'], 'mean_cushion': s['mean_cushion_lag0_cpl'],
                      'min_cushion': s['min_cushion_lag0_cpl'], 'max_cushion': s['max_cushion_lag0_cpl']}
            for s in json.loads(Path(P / 'named_scenarios.json').read_text())['scenarios']}


def _gearing():
    cfg = mc.load(); s = mc.bridge_scenario(cfg, 'base')
    by = defaultdict(list)
    with open(REF, newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['fx_status'] == 'MATCHED' and r['data_quality_status'] == 'OK']
    for r in rows:
        out = compute(r, s)
        P0 = float(out['sydney_tgp_usd_per_delivered_mt_ex_gst_reference']); du = float(out['duty_usd_per_delivered_mt_assumed'])
        fob = float(out['max_fob_usd_per_loaded_mt_scenario'])
        r2 = dict(r)  # +1% TGP with duty, FX and every cost unchanged
        r2['tgp_aud_per_litre_ex_gst_reference'] = str(Decimal(r['tgp_aud_per_litre_ex_gst_reference']) * Decimal('1.01'))
        r2['tgp_usd_per_mt_ex_gst_reference'] = str(Decimal(r['tgp_usd_per_mt_ex_gst_reference']) * Decimal('1.01'))
        fob2 = float(compute(r2, s)['max_fob_usd_per_loaded_mt_scenario'])
        by[r['week_ending_friday'][:4]].append((P0, du, fob, (fob2 / fob - 1) * 100))
    res = {}
    for y, v in by.items():
        P0, du, fob, eps = (st.mean(c) for c in zip(*v))
        res[y] = {'tgp_usd_mt': P0, 'duty_usd_mt': du, 'duty_share': du / P0, 'eps_simple': 1 / (1 - du / P0),
                  'eps_full': eps, 'mean_max_fob': fob, 'weeks': len(v)}
    a, b = res['2023'], res['2025']
    k = (b['mean_max_fob'] - a['mean_max_fob'])
    res['change_2023_2025'] = {'tgp_pct': 100 * (b['tgp_usd_mt'] / a['tgp_usd_mt'] - 1), 'fob_pct': 100 * (b['mean_max_fob'] / a['mean_max_fob'] - 1),
                               'fob_usd_mt': k, 'duty_usd_mt_change': b['duty_usd_mt'] - a['duty_usd_mt'],
                               'tgp_fall_pct': -100 * (b['tgp_usd_mt'] / a['tgp_usd_mt'] - 1), 'fob_fall_pct': -100 * (b['mean_max_fob'] / a['mean_max_fob'] - 1), 'fob_fall_usd_mt': -k,
                               'ratio_of_pct_moves': (b['mean_max_fob'] / a['mean_max_fob'] - 1) / (b['tgp_usd_mt'] / a['tgp_usd_mt'] - 1)}
    return res


def _gst():
    g = json.loads(Path(P / 'gst_scenarios.json').read_text())
    s0, s1, s2 = list(g['scenarios'].values())
    sav = [float(x['funding_cost_saved_by_deferral_usd']) for x in g['sensitivity_credit_day']]
    return {'voti': float(g['summary']['voti_usd']), 'import_gst': float(g['summary']['import_gst_usd']),
            'peak_deferred': float(s2['peak_funding_usd']), 'peak_at_entry': float(s1['peak_funding_usd']),
            'peak_increase_pct': 100 * (float(s1['peak_funding_usd']) / float(s0['peak_funding_usd']) - 1),
            'funding_cost_deferred': float(s2['funding_cost_usd']), 'funding_cost_at_entry': float(s1['funding_cost_usd']),
            'saving_min': min(sav), 'saving_max': max(sav),
            'duty_at_peak': -float(s0['cumulative_cash_by_category_at_peak_usd']['duty']),
            'duty_share_of_peak': -float(s0['cumulative_cash_by_category_at_peak_usd']['duty']) / float(s0['peak_funding_usd'])}


def _indexation():
    e = json.loads(Path(P / 'duty_indexation_exposure.json').read_text())
    steps = e['indexation_steps']
    return {'n_steps': len(steps), 'cargo_min': min(s['extra_duty_per_35kt_cargo_usd'] for s in steps), 'cargo_max': max(s['extra_duty_per_35kt_cargo_usd'] for s in steps),
            'cpl_min': min(s['step_cpl'] for s in steps), 'cpl_max': max(s['step_cpl'] for s in steps),
            'usd_dmt_min': min(s['usd_per_delivered_mt'] for s in steps), 'usd_dmt_max': max(s['usd_per_delivered_mt'] for s in steps),
            'weeks_lag7': e['summary_by_lag']['lag_7d']['weeks_with_step'], 'weeks_lag7_total': e['summary_by_lag']['lag_7d']['weeks_evaluated'],
            'weeks_lag14': e['summary_by_lag']['lag_14d']['weeks_with_step'], 'weeks_lag14_total': e['summary_by_lag']['lag_14d']['weeks_evaluated']}


def _sens():
    t = json.loads(Path(P / 'required_spread_tornado.json').read_text())
    it = {i['item']: i for i in t['items']}
    def slope(k):  # cpl per +10 units of the item, from its low-to-high bounds
        i = it[k]; return (i['required_cpl_at_high'] - i['required_cpl_at_low']) / (i['high'] - i['low']) * 10
    q = sorted(json.loads(Path(P / 'observed_vs_required_spread.json').read_text())['quarterly'], key=lambda r: r['quarter'])[-1]
    return {'base_required_2025Q3': t['base_required_cpl'], 'cpl_per_10_freight': slope('freight'), 'cpl_per_10_discount': slope('wholesale_discount'),
            'usd_per_dmt_per_cpl': q['required_commercial_spread_usd_per_dmt']['base'] / q['required_commercial_spread_cpl']['base']}


def build():
    cfg = mc.load()
    return {'model_version': cfg['version'], 'portfolio_release': json.loads(Path('config/release.json').read_text())['portfolio_release'], 'spread': _spread(), 'named': _named(), 'gearing': _gearing(), 'gst': _gst(), 'indexation': _indexation(), 'sens': _sens()}


def main():
    h = build()
    (P / 'headline_numbers.json').write_text(json.dumps(h, indent=2, default=float))
    print('headline_numbers.json written; lag0 mean %.2f, eps_full 2023-25 %s' % (h['spread']['lag_0d']['mean'], [round(h['gearing'][y]['eps_full'], 2) for y in ('2023', '2024', '2025')]))


if __name__ == '__main__':
    main()
