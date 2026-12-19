"""GST-funded vs deferred-GST liquidity scenarios (audit milestone 2).

Separates LIQUIDITY (peak funding) from ECONOMIC COST (funding cost, unrecoverable tax).
Reuses evaluate_integrated for every cargo component and working_capital.ledger for
financing; adds only (i) the GST valuation and (ii) the tax cash legs.

Legal basis (primary/official guidance, retrieved 2026-12-13):
- Value of taxable importation = customs value + customs duty + international
  transport and insurance (GST Act 1999 s 13-20; ATO 'GST and imported goods';
  ABF ACN 2005/23). GST = 10% of that value.
- Deferred GST scheme: eligible registered importers report/pay import GST in the
  BAS instead of at entry (ATO 'What is the deferred GST scheme?').
UNVERIFIED / HYPOTHETICAL (Level D): importer is registered, makes taxable supplies,
holds full input tax entitlement, is DGST-eligible in the deferred case, and the two
settlement days below. Not tax advice.
"""
from dataclasses import replace
from decimal import Decimal
import argparse
import json
from pathlib import Path

from .cargo_economics import D
from .integrated_transaction import Transaction, evaluate_integrated
from .working_capital import CashEvent, ledger

GST_RATE = Decimal('0.10')


def value_of_taxable_importation(customs_value_usd, duty_usd, intl_freight_insurance_usd):
    return D(customs_value_usd) + D(duty_usd) + D(intl_freight_insurance_usd)


def _components(t):
    base = evaluate_integrated(replace(t, import_gst_usd='0'))
    c = base['cargo']
    duty = D(base['duty']['duty_usd'])
    loaded = D(t.loaded_mt)
    customs_value = loaded * D(t.fob_usd_per_loaded_mt)
    freight_ins = loaded * (D(t.freight_usd_per_loaded_mt) + D(t.insurance_usd_per_loaded_mt))
    voti = value_of_taxable_importation(customs_value, duty, freight_ins)
    return {'product': D(c['product_cost_usd']), 'freight_insurance': D(c['freight_cost_usd']) + D(c['insurance_cost_usd']),
            'duty': D(c['customs_duty_cost_usd']),
            'port_other_fixed': D(c['port_cost_usd']) + D(c['other_cost_usd']) + D(c['fixed_voyage_cost_usd']),
            'sales_revenue_ex_gst': D(c['sales_revenue_usd']), 'contribution': D(c['contribution_usd']),
            'voti': voti, 'import_gst': voti * GST_RATE, 'sales_gst': D(c['sales_revenue_usd']) * GST_RATE,
            'base_result': base}


def _events(t, comp, *, import_gst_at_entry, import_credit_day, sales_gst_remit_day, include_sales_gst):
    ev = [CashEvent(t.product_payment_day, 'product', -comp['product']),
          CashEvent(t.freight_payment_day, 'freight_insurance', -comp['freight_insurance']),
          CashEvent(t.customs_payment_day, 'duty', -comp['duty']),
          CashEvent(t.customs_payment_day, 'port_other_fixed', -comp['port_other_fixed']),
          CashEvent(t.sale_receipt_day, 'customer_receipt_ex_gst', comp['sales_revenue_ex_gst'])]
    if include_sales_gst:
        ev += [CashEvent(t.sale_receipt_day, 'sales_gst_collected', comp['sales_gst']),
               CashEvent(sales_gst_remit_day, 'sales_gst_remitted', -comp['sales_gst'])]
    if import_gst_at_entry:
        ev += [CashEvent(t.customs_payment_day, 'import_gst_paid', -comp['import_gst']),
               CashEvent(import_credit_day, 'import_gst_credit', comp['import_gst'])]
    return ev


def _summarise(name, events, rate, comp, horizon):
    cash = ledger(events, rate, horizon)
    peak_day = max(cash['timeline'], key=lambda r: -r['closing_balance_usd'])['day'] if cash['peak_funding_usd'] > 0 else None
    comp_at_peak = {}
    for e in events:
        if peak_day is not None and e.day <= peak_day:
            comp_at_peak[e.category] = comp_at_peak.get(e.category, D(0)) + e.amount_usd
    adjusted = comp['contribution'] - cash['funding_cost_usd']
    return {'scenario': name, 'peak_funding_usd': cash['peak_funding_usd'], 'peak_day': peak_day,
            'funding_cost_usd': cash['funding_cost_usd'], 'closing_cash_usd': cash['closing_cash_usd'],
            'operating_contribution_usd': comp['contribution'], 'financing_adjusted_contribution_usd': adjusted,
            'cumulative_cash_by_category_at_peak_usd': comp_at_peak}


def mode_ledger(t: Transaction, mode, *, import_credit_day=45, sales_gst_remit_day=60, horizon_day=None):
    """Public single-mode ledger for the dashboard: mode in EXCL_GST | GST_PAID_AT_ENTRY | GST_DEFERRED.

    Returns the same summary as run() plus the dated event list and cumulative-cash timeline."""
    flags = {'EXCL_GST': (False, False), 'GST_PAID_AT_ENTRY': (True, True), 'GST_DEFERRED': (False, True)}
    if mode not in flags:
        raise ValueError(f'unknown GST mode {mode!r}')
    if import_credit_day < t.customs_payment_day:
        raise ValueError('import credit cannot precede payment of import GST')
    if sales_gst_remit_day < t.sale_receipt_day:
        raise ValueError('sales GST cannot be remitted before it is collected in this model')
    comp = _components(t)
    horizon = horizon_day if horizon_day is not None else max(import_credit_day, sales_gst_remit_day, t.sale_receipt_day)
    at_entry, with_sales = flags[mode]
    ev = _events(t, comp, import_gst_at_entry=at_entry, import_credit_day=import_credit_day,
                 sales_gst_remit_day=sales_gst_remit_day, include_sales_gst=with_sales)
    summary = _summarise(mode, ev, t.funding_rate, comp, horizon)
    if abs(summary['closing_cash_usd'] - comp['contribution']) > D('0.000001'):
        raise AssertionError('GST ledger does not reconcile to operating contribution')
    summary['events'] = [{'day': e.day, 'category': e.category, 'amount_usd': e.amount_usd} for e in sorted(ev, key=lambda e: e.day)]
    summary['timeline'] = ledger(ev, t.funding_rate, horizon)['timeline']
    summary['components'] = {k: v for k, v in comp.items() if k != 'base_result'}
    return summary


def run(t: Transaction, *, import_credit_day=45, sales_gst_remit_day=60, horizon_day=None):
    if import_credit_day < t.customs_payment_day:
        raise ValueError('import credit cannot precede payment of import GST')
    if sales_gst_remit_day < t.sale_receipt_day:
        raise ValueError('sales GST cannot be remitted before it is collected in this model')
    comp = _components(t)
    horizon = horizon_day if horizon_day is not None else max(import_credit_day, sales_gst_remit_day, t.sale_receipt_day)
    rate = t.funding_rate
    kw = dict(import_credit_day=import_credit_day, sales_gst_remit_day=sales_gst_remit_day)
    out = {
        'S0_excl_all_gst (legacy headline)': _summarise('S0', _events(t, comp, import_gst_at_entry=False, include_sales_gst=False, **kw), rate, comp, horizon),
        'S1_import_gst_at_entry_full_tax_ledger': _summarise('S1', _events(t, comp, import_gst_at_entry=True, include_sales_gst=True, **kw), rate, comp, horizon),
        'S2_deferred_gst_full_tax_ledger': _summarise('S2', _events(t, comp, import_gst_at_entry=False, include_sales_gst=True, **kw), rate, comp, horizon),
    }
    for v in out.values():   # invariant: GST is a pass-through; closing cash must equal operating contribution
        if abs(v['closing_cash_usd'] - comp['contribution']) > D('0.000001'):
            raise AssertionError('GST scenario does not reconcile to operating contribution')
    s0, s1, s2 = (out[k] for k in out)
    summary = {
        'voti_usd': comp['voti'], 'import_gst_usd': comp['import_gst'], 'sales_gst_usd': comp['sales_gst'],
        'incremental_peak_liquidity_gst_paid_at_entry_vs_legacy_usd': s1['peak_funding_usd'] - s0['peak_funding_usd'],
        'incremental_peak_liquidity_deferred_vs_legacy_usd': s2['peak_funding_usd'] - s0['peak_funding_usd'],
        'liquidity_saved_by_deferral_usd': s1['peak_funding_usd'] - s2['peak_funding_usd'],
        'funding_cost_saved_by_deferral_usd': s1['funding_cost_usd'] - s2['funding_cost_usd'],
        'unrecoverable_gst_usd': D(0),
        'note': 'Tax is a pass-through in all three: economic cost differences are financing only; liquidity differences can be large.'}
    return {'parameters': {'import_credit_day': import_credit_day, 'sales_gst_remit_day': sales_gst_remit_day,
                           'classification': 'LEVEL_D_HYPOTHETICAL_TIMING', 'funding_rate': t.funding_rate},
            'scenarios': out, 'summary': summary}


def _to_json(o):
    if isinstance(o, Decimal):
        return str(o)
    raise TypeError(type(o))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default='config/integrated_transaction_example.json')
    ap.add_argument('--import-credit-day', type=int, default=45)
    ap.add_argument('--sales-gst-remit-day', type=int, default=60)
    ap.add_argument('--output', default='data/processed/gst_scenarios.json')
    ap.add_argument('--week', default='2025-02-07', help='reference Friday (sale price, FX, duty); "none" = raw config')
    ap.add_argument('--entry-lag-days', type=int, default=4)
    ap.add_argument('--reference-csv', default='data/processed/d2_duty_annotated_reference.csv')
    a = ap.parse_args()
    t = Transaction(**json.loads(Path(a.config).read_text(encoding='utf-8')))
    if a.week.lower() != 'none':
        from datetime import date, timedelta
        from .cargo_decision import historical_sale_scenario
        t = replace(t, customs_entry_date=(date.fromisoformat(a.week) + timedelta(days=a.entry_lag_days)).isoformat())
        t, _meta = historical_sale_scenario(t, a.reference_csv, a.week)
    res = run(t, import_credit_day=a.import_credit_day, sales_gst_remit_day=a.sales_gst_remit_day)
    grid = []
    for icd in (30, 45, 60, 75):
        r = run(t, import_credit_day=icd, sales_gst_remit_day=max(60, icd))
        grid.append({'import_credit_day': icd, **{k: r['summary'][k] for k in ('liquidity_saved_by_deferral_usd', 'funding_cost_saved_by_deferral_usd')}})
    res['sensitivity_credit_day'] = grid
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    Path(a.output).write_text(json.dumps(res, indent=2, default=_to_json), encoding='utf-8')
    for k, v in res['scenarios'].items():
        print(f"{k:45s} peak ${float(v['peak_funding_usd'])/1e6:7.2f}m  cost ${float(v['funding_cost_usd']):>10,.0f}  adj contrib ${float(v['financing_adjusted_contribution_usd']):>12,.0f}")
    print({k: str(v) for k, v in res['summary'].items() if k != 'note'})


if __name__ == '__main__':
    main()
