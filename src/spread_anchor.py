"""Observed wholesale-spread anchors (audit milestone 1).

Computes, for sourced anchor periods, the spread between Australian diesel TGP
(ex-GST, ex-excise/duty) and Singapore Gasoil 10 ppm, and compares it with the
all-in bundle implied by the ATLAS bridge scenario (everything between FOB and
TGP-ex-duty, including required contribution and financing).

No valuation formula is duplicated: duty comes from diesel_duty.lookup,
scenario defaults from BridgeScenario, and TGP from market_data.load_prices.
Anchors are Level-B evidence with n=2; they are NOT a calibrated series.
"""
import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path

from .diesel_duty import lookup
from .market_data import clean, load_prices
from .wholesale_bridge import BridgeScenario

DEFAULT_ANCHORS = 'config/observed_spread_anchors.csv'
DEFAULT_PRICES = 'data/raw/AIP_TGP_Data_11-Dec-2026.xlsx'
GST = 1.10


def load_anchors(path=DEFAULT_ANCHORS):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def observed_spread_cpl(anchor, prices):
    """TGP (ex GST, ex duty) minus gasoil, cents/litre. Duty taken at period end date."""
    start, end = anchor['period_start'], anchor['period_end']
    gasoil = float(anchor['gasoil10ppm_cpl_aud'])
    duty_cpl = float(lookup(end).rate_aud_per_litre) * 100
    if anchor['tgp_cpl_incl_gst']:
        tgp = float(anchor['tgp_cpl_incl_gst'])
        tgp_ex = tgp / GST - duty_cpl
        n = None
    else:
        sub = prices[(prices['date'] >= start) & (prices['date'] <= end)]
        if sub.empty:
            raise ValueError(f'no AIP observations for {anchor["anchor_id"]}')
        # per-day duty so a mid-period indexation step is respected
        ex = [p / GST - float(lookup(d.date()).rate_aud_per_litre) * 100
              for d, p in zip(sub['date'], sub['sydney_aud_cents_per_litre'])]
        tgp_ex = sum(ex) / len(ex)
        n = len(ex)
    return {'tgp_ex_gst_ex_duty_cpl': tgp_ex, 'gasoil_cpl': gasoil,
            'spread_cpl': tgp_ex - gasoil, 'observations': n}


def model_bundle_cpl(fx_usd_per_aud, scenario=None, density=0.835):
    """All-in USD/MT bundle (costs + financing + required contribution) the bridge
    assumes between FOB and TGP-ex-duty, expressed in cents/litre. Analytic restatement
    of wholesale_bridge defaults (delivered basis, interest on FOB only)."""
    s = scenario or BridgeScenario(name='defaults')
    loaded, delivered = s.loaded_mt, s.loaded_mt * (1 - s.loss_fraction)
    # fixed per-delivered-MT items + per-loaded items + voyage fixed + discount + target
    per_deliv = s.port_usd_per_delivered_mt + s.terminal_usd_per_delivered_mt + s.wholesale_discount_usd_per_delivered_mt
    per_load = s.freight_usd_per_loaded_mt + s.insurance_usd_per_loaded_mt + s.other_usd_per_loaded_mt + s.required_contribution_usd_per_loaded_mt
    total = delivered * per_deliv + loaded * per_load + s.fixed_voyage_usd
    usd_mt_delivered = float(total / delivered)
    cpl = usd_mt_delivered / (1000 / density * fx_usd_per_aud) * 100
    return {'usd_per_delivered_mt_excl_loss_and_interest': usd_mt_delivered, 'cpl_excl_loss_and_interest': cpl}


# ---------------------------------------------------------------------------
# Quarterly framework: observed spread vs required commercial spread
# ---------------------------------------------------------------------------
DEFAULT_QUARTERLY = 'config/acc_quarterly_gasoil.csv'
DEFAULT_REFERENCE = 'data/processed/d2_duty_annotated_reference.csv'
DENSITY = 0.835
SCHEDULE_END = '2025-12-31'   # last date covered by config/diesel_duty_2023_2025.csv


def load_quarterly(path=DEFAULT_QUARTERLY):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def observed_quarter(q, prices, lag_days=0):
    """Observed benchmark spread (cpl): mean daily Sydney TGP ex-GST ex-duty over the
    quarter shifted forward by lag_days, minus ACCC quarterly Gasoil 10 ppm. The lag
    shifts the TGP window only; the ACCC gasoil average is not re-based."""
    from datetime import date, timedelta
    start = date.fromisoformat(q['period_start']) + timedelta(days=lag_days)
    end = min(date.fromisoformat(q['period_end']) + timedelta(days=lag_days), date.fromisoformat(SCHEDULE_END))
    sub = prices[(prices['date'] >= str(start)) & (prices['date'] <= str(end))]
    if sub.empty:
        raise ValueError(f"no AIP observations for {q['quarter']} lag {lag_days}")
    ex = [p / GST - float(lookup(d.date()).rate_aud_per_litre) * 100
          for d, p in zip(sub['date'], sub['sydney_aud_cents_per_litre'])]
    tgp_ex = sum(ex) / len(ex)
    g = float(q['gasoil10ppm_cpl_aud'])
    return {'tgp_ex_gst_ex_duty_cpl': tgp_ex, 'gasoil_cpl': g, 'spread_cpl': tgp_ex - g,
            'tgp_observations': len(ex), 'window_truncated': end < date.fromisoformat(q['period_end']) + timedelta(days=lag_days)}


def required_spread_quarter(q, scenario, reference_rows):
    """Required commercial spread over FOB, from the validated bridge engine: for each
    reference week in the quarter, TGP(ex-GST, ex-duty) minus the loaded-basis maximum
    FOB restated per delivered MT. Includes freight, terminal, discount, loss, financing
    and required contribution. Converted to cpl at the quarter's mean AUDUSD."""
    from .wholesale_bridge import compute
    rows = [r for r in reference_rows if q['period_start'] <= r['week_ending_friday'] <= q['period_end']]
    if not rows:
        raise ValueError(f"no reference weeks in {q['quarter']}")
    deliv_ratio = scenario.loaded_mt / (scenario.loaded_mt * (1 - scenario.loss_fraction))
    usd, fxs = [], []
    for r in rows:
        out = compute(r, scenario)
        tgp = float(out['sydney_tgp_usd_per_delivered_mt_ex_gst_reference'])
        duty = float(out['duty_usd_per_delivered_mt_assumed'])
        fob = float(out['max_fob_usd_per_loaded_mt_scenario'])
        usd.append(tgp - duty - fob * float(deliv_ratio))
        fxs.append(float(r['audusd_usd_per_aud']))
    mean_usd, mean_fx = sum(usd) / len(usd), sum(fxs) / len(fxs)
    return {'required_usd_per_delivered_mt': mean_usd, 'required_cpl': mean_usd / (1000 / DENSITY * mean_fx) * 100,
            'weeks': len(rows), 'mean_audusd_rba': mean_fx}


def quarterly_table(prices, reference_rows, stacks, lags=(0, 7, 11), quarterly_path=DEFAULT_QUARTERLY):
    """stacks: dict name -> BridgeScenario (e.g. low/base/high from model_config)."""
    table = []
    for q in load_quarterly(quarterly_path):
        try:
            req = {n: required_spread_quarter(q, s, reference_rows) for n, s in stacks.items()}
        except ValueError:
            continue   # quarter outside reference-week coverage
        row = {'quarter': q['quarter'], 'gasoil_obs_type': q['obs_type'], 'gasoil10ppm_cpl': float(q['gasoil10ppm_cpl_aud']),
               'audusd_accc_text': q['audusd_text'] or None,
               'required_commercial_spread_cpl': {n: v['required_cpl'] for n, v in req.items()},
               'required_commercial_spread_usd_per_dmt': {n: v['required_usd_per_delivered_mt'] for n, v in req.items()},
               'mean_audusd_rba_reference_weeks': req['base']['mean_audusd_rba'], 'observed': {}, 'cushion_cpl': {}}
        for lag in lags:
            o = observed_quarter(q, prices, lag)
            row['observed'][f'lag_{lag}d'] = o
            row['cushion_cpl'][f'lag_{lag}d'] = {n: o['spread_cpl'] - v['required_cpl'] for n, v in req.items()}
        row['executable_transaction_margin'] = None
        row['executable_transaction_margin_reason'] = ('Not computable: requires executed Singapore FOB (incl. premium), actual freight, '
                                                       'actual offtake price and contract terms; none are in the dataset.')
        table.append(row)
    return table


def main():
    from . import model_config as mc
    ap = argparse.ArgumentParser()
    ap.add_argument('--anchors', default=DEFAULT_ANCHORS)
    ap.add_argument('--quarterly', default=DEFAULT_QUARTERLY)
    ap.add_argument('--prices', default=DEFAULT_PRICES)
    ap.add_argument('--reference', default=DEFAULT_REFERENCE)
    ap.add_argument('--fx', type=float, default=0.654, help='AUDUSD for converting the two single-period anchors only')
    ap.add_argument('--output', default='data/processed/observed_vs_required_spread.json')
    a = ap.parse_args()
    prices = clean(load_prices(a.prices))
    with open(a.reference, newline='', encoding='utf-8') as f:
        ref = list(csv.DictReader(f))
    cfg = mc.load()
    stacks = {b: mc.bridge_scenario(cfg, b) for b in mc.BOUNDS}
    anchors = []
    for anc in load_anchors(a.anchors):
        r = observed_spread_cpl(anc, prices)
        r['anchor_id'] = anc['anchor_id']
        r['spread_usd_per_mt'] = r['spread_cpl'] / 100 * 1000 / DENSITY * a.fx
        anchors.append(r)
    table = quarterly_table(prices, ref, stacks, quarterly_path=a.quarterly)
    result = {'definitions': {
                 'observed_benchmark_spread': 'Sydney TGP (ex-GST, ex-duty) minus ACCC Singapore Gasoil 10 ppm; bundles freight, quality premium, insurance/loss, wharfage, terminal, marketing margin, timing/basis effects',
                 'required_commercial_spread': 'TGP ex-duty minus maximum FOB (per delivered MT) implied by the cost stack, loss, financing and required contribution, from the validated bridge engine',
                 'indicative_spread_cushion': 'observed minus required; NOT a profit, NOT an arbitrage; depends on the unquantified quality premium and on whether TGP is realisable',
                 'executable_transaction_margin': 'not computable with available data'},
              'stacks': {b: mc.engine_params(cfg, b) for b in mc.BOUNDS},
              'single_period_anchors': anchors, 'quarterly': table,
              'caveats': ['Gasoil series are ACCC 5-city quarterly averages (Argus-derived); some quarters are derived by subtraction from published changes (flagged).',
                          'Sydney TGP vs 5-city gasoil; TGP is a posted list price and few transactions occur at it (ACCC).',
                          'Low/high stacks are a deterministic envelope, not a confidence interval.']}
    Path(a.output).write_text(json.dumps(result, indent=2, default=float))
    print(f"{'qtr':7s}{'type':26s}{'obs0':>6s}{'obs7':>6s}{'obs11':>6s}{'req base':>9s}{'req low':>8s}{'req high':>9s}{'cushion7':>9s}")
    for r in sorted(table, key=lambda x: x['quarter']):
        o = r['observed']
        print(f"{r['quarter']:7s}{r['gasoil_obs_type']:26s}{o['lag_0d']['spread_cpl']:6.1f}{o['lag_7d']['spread_cpl']:6.1f}{o['lag_11d']['spread_cpl']:6.1f}"
              f"{r['required_commercial_spread_cpl']['base']:9.1f}{r['required_commercial_spread_cpl']['low']:8.1f}{r['required_commercial_spread_cpl']['high']:9.1f}{r['cushion_cpl']['lag_7d']['base']:9.1f}")

if __name__ == '__main__':
    main()
