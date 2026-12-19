"""Duty-rate timing exposure between the pricing week and customs entry (audit F4).

Weekly reference rows apply the duty in force on the pricing Friday. Customs duty is
payable at the rate in force when goods are entered for home consumption (ACN 2022/41
wording; Customs Act s 132 text not verified here), which is later. This module re-runs the
validated bridge engine with the rate at (pricing Friday + entry lag) via the engine's own
override, and reports the difference. No valuation formula is added.

HYPOTHESIS ONLY: whether an importer can time entry (or use warehousing) around an
indexation step is a customs-broker question, not a verified opportunity.
"""
import argparse
import csv
import json
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from . import model_config as mc
from .diesel_duty import lookup
from .wholesale_bridge import compute

DEFAULT_REFERENCE = 'data/processed/d2_duty_annotated_reference.csv'
DEFAULT_LAGS = (0, 7, 14, 21)
DENSITY = Decimal('0.835')


def duty_at(day):
    """Statutory rate in force on `day`; None when outside the verified schedule."""
    try:
        return lookup(day).rate_aud_per_litre
    except Exception:
        return None


def weekly_exposure(reference_rows, scenario, lags=DEFAULT_LAGS):
    out = []
    delivered = scenario.loaded_mt * (1 - scenario.loss_fraction)
    for r in reference_rows:
        friday = date.fromisoformat(r['week_ending_friday'])
        base = compute(r, scenario)
        d0 = Decimal(str(duty_at(friday)))
        for lag in lags:
            entry = friday + timedelta(days=lag)
            d1 = duty_at(entry)
            if d1 is None:
                out.append({'week_ending_friday': r['week_ending_friday'], 'entry_lag_days': lag, 'status': 'ENTRY_BEYOND_VERIFIED_SCHEDULE'})
                continue
            d1 = Decimal(str(d1))
            if lag == 0 or d1 == d0:
                fob1 = Decimal(base['max_fob_usd_per_loaded_mt_scenario'])
            else:
                fob1 = Decimal(compute(r, replace(scenario, customs_entry_date=entry.isoformat(),
                                                   customs_duty_aud_per_litre_override=str(d1)))['max_fob_usd_per_loaded_mt_scenario'])
            fx = Decimal(r['audusd_usd_per_aud'])
            d_usd_dmt = (d1 - d0) * 1000 / DENSITY * fx
            out.append({'week_ending_friday': r['week_ending_friday'], 'entry_lag_days': lag, 'status': 'OK',
                        'duty_at_pricing_aud_per_litre': str(d0), 'duty_at_entry_aud_per_litre': str(d1),
                        'duty_step_cpl': float((d1 - d0) * 100), 'duty_step_usd_per_delivered_mt': float(d_usd_dmt),
                        'extra_duty_per_cargo_usd': float(d_usd_dmt * delivered),
                        'max_fob_at_pricing_duty': float(Decimal(base['max_fob_usd_per_loaded_mt_scenario'])),
                        'max_fob_at_entry_duty': float(fob1),
                        'max_fob_shift_usd_per_loaded_mt': float(fob1 - Decimal(base['max_fob_usd_per_loaded_mt_scenario']))})
    return out


def summarise(rows, lags=DEFAULT_LAGS):
    s = {}
    for lag in lags:
        ok = [r for r in rows if r['entry_lag_days'] == lag and r['status'] == 'OK']
        hit = [r for r in ok if abs(r['duty_step_cpl']) > 0]
        s[f'lag_{lag}d'] = {'weeks_evaluated': len(ok), 'weeks_with_step': len(hit),
                             'share_of_weeks': (len(hit) / len(ok)) if ok else None,
                             'mean_extra_duty_per_cargo_usd_when_hit': (sum(r['extra_duty_per_cargo_usd'] for r in hit) / len(hit)) if hit else 0.0,
                             'max_extra_duty_per_cargo_usd': max((r['extra_duty_per_cargo_usd'] for r in hit), default=0.0),
                             'max_ceiling_shift_usd_per_loaded_mt': min((r['max_fob_shift_usd_per_loaded_mt'] for r in hit), default=0.0),
                             'all_steps_are_increases': all(r['duty_step_cpl'] > 0 for r in hit)}
    return s


def step_table(reference_rows, scenario):
    """One row per indexation step inside the research window, valued at the nearest Friday's FX."""
    steps, prev = [], None
    delivered = scenario.loaded_mt * (1 - scenario.loss_fraction)
    cur = date(2023, 1, 1)
    sched = []
    while cur <= date(2025, 12, 31):
        r = duty_at(cur)
        if prev is not None and r != prev:
            sched.append((cur, Decimal(str(prev)), Decimal(str(r))))
        prev = r
        cur += timedelta(days=1)
    for eff, a, b in sched:
        row = min(reference_rows, key=lambda r: abs((date.fromisoformat(r['week_ending_friday']) - eff).days))
        fx = Decimal(row['audusd_usd_per_aud'])
        d_usd = (b - a) * 1000 / DENSITY * fx
        steps.append({'effective_date': eff.isoformat(), 'weekday': eff.strftime('%A'), 'from_aud_per_litre': str(a), 'to_aud_per_litre': str(b),
                      'step_cpl': float((b - a) * 100), 'usd_per_delivered_mt': float(d_usd),
                      'extra_duty_per_35kt_cargo_usd': float(d_usd * delivered), 'fx_used': float(fx), 'fx_week': row['week_ending_friday']})
    return steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reference', default=DEFAULT_REFERENCE)
    ap.add_argument('--out-csv', default='data/processed/duty_entry_lag_weekly.csv')
    ap.add_argument('--out-json', default='data/processed/duty_indexation_exposure.json')
    a = ap.parse_args()
    with open(a.reference, newline='', encoding='utf-8') as f:
        ref = list(csv.DictReader(f))
    scen = mc.bridge_scenario(mc.load(), 'base')
    rows = weekly_exposure(ref, scen)
    fields = ['week_ending_friday', 'entry_lag_days', 'status', 'duty_at_pricing_aud_per_litre', 'duty_at_entry_aud_per_litre', 'duty_step_cpl',
              'duty_step_usd_per_delivered_mt', 'extra_duty_per_cargo_usd', 'max_fob_at_pricing_duty', 'max_fob_at_entry_duty', 'max_fob_shift_usd_per_loaded_mt']
    Path(a.out_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    res = {'classification': 'HYPOTHESIS_TIMING_EXPOSURE_NOT_VERIFIED_OPPORTUNITY', 'scenario': 'assumptions_base',
           'summary_by_lag': summarise(rows), 'indexation_steps': step_table(ref, scen),
           'caveats': ['Rate-at-entry rule taken from ACN 2022/41 wording; Customs Act s 132 text not verified.',
                       'Whether entry can be timed (or warehousing used) is unverified; consult a licensed customs broker.',
                       'Per-cargo figures assume FOB fixed at pricing and 34,947.5 MT delivered.']}
    Path(a.out_json).write_text(json.dumps(res, indent=2))
    for k, v in res['summary_by_lag'].items():
        print(f"{k}: weeks with step {v['weeks_with_step']}/{v['weeks_evaluated']}  mean extra duty/cargo ${v['mean_extra_duty_per_cargo_usd_when_hit']:,.0f}  max ${v['max_extra_duty_per_cargo_usd']:,.0f}  ceiling shift {v['max_ceiling_shift_usd_per_loaded_mt']:.2f} USD/MT")
    print('steps:'); [print(' ', s['effective_date'], s['weekday'][:3], f"{s['step_cpl']:+.1f} cpl", f"${s['usd_per_delivered_mt']:.2f}/dMT", f"${s['extra_duty_per_35kt_cargo_usd']:,.0f}/cargo") for s in res['indexation_steps']]


if __name__ == '__main__':
    main()
