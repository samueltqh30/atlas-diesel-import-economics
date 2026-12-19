"""E3.5: conditional cargo decision boundaries using the existing integrated cash ledger.

No historical FOB offer, freight fixing, GST assessment or executable TGP sale is inferred.
"""
import argparse
import csv
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from .cargo_economics import D
from .integrated_transaction import Transaction, evaluate_integrated
from .pricing_reconciliation import PricingBridge, prepare_reference_transaction
from .diesel_duty import lookup

VARIABLES = ('fob_usd_per_loaded_mt', 'freight_usd_per_loaded_mt', 'sale_usd_per_delivered_mt')


def outcome(t):
    result = evaluate_integrated(t)
    return D(result['cash']['financing_adjusted_contribution_usd']), result


def boundary(t, variable, required_contribution_usd_per_loaded_mt='10', tolerance='0.00001', outcome_fn=None):
    """Find highest affordable FOB/freight or lowest required sale, with full cash financing.

    Return None if no nonnegative feasible solution; no silent negative price.
    """
    if variable not in VARIABLES:
        raise ValueError('Unsupported decision variable')
    target = D(required_contribution_usd_per_loaded_mt) * D(t.loaded_mt)
    if target < 0:
        raise ValueError('Required contribution must be nonnegative')
    tol = D(tolerance)
    if tol <= 0:
        raise ValueError('Tolerance must be positive')
    def gap(value):
        t2 = replace(t, **{variable: str(value)})
        score = outcome_fn(t2) if outcome_fn is not None else outcome(t2)[0]
        return score - target
    lo = D(0)
    zero = gap(lo)
    increasing = variable == 'sale_usd_per_delivered_mt'
    if not increasing and zero < 0:
        return None
    if increasing and zero >= 0:
        return D(0)
    hi = max(D(1), D(getattr(t, variable)) * D(2))
    for _ in range(70):
        if (gap(hi) >= 0) if increasing else (gap(hi) < 0):
            break
        hi *= 2
    else:
        raise ValueError('Unable to bracket decision boundary')
    for _ in range(85):
        mid = (lo + hi) / 2
        if gap(mid) >= 0:
            if increasing:
                hi = mid
            else:
                lo = mid
        else:
            if increasing:
                lo = mid
            else:
                hi = mid
        if hi - lo <= tol:
            break
    return hi if increasing else lo


def evaluate_decision(t, target='10'):
    base_contribution, integrated = outcome(t)
    loaded = D(t.loaded_mt)
    target_total = D(target) * loaded
    thresholds = {key: boundary(t, key, target) for key in VARIABLES}
    return {
        'classification': 'CONDITIONAL_DECISION_BOUNDARIES_NOT_EXECUTABLE',
        'required_contribution_usd_per_loaded_mt': str(D(target)),
        'base_financing_adjusted_contribution_usd': str(base_contribution),
        'base_financing_adjusted_contribution_usd_per_loaded_mt': str(base_contribution / loaded),
        'base_meets_required_contribution': base_contribution >= target_total,
        'base_peak_funding_usd': integrated['cash']['peak_funding_usd'],
        'base_funding_cost_usd': integrated['cash']['funding_cost_usd'],
        'max_fob_usd_per_loaded_mt': str(thresholds[VARIABLES[0]]) if thresholds[VARIABLES[0]] is not None else None,
        'max_freight_usd_per_loaded_mt': str(thresholds[VARIABLES[1]]) if thresholds[VARIABLES[1]] is not None else None,
        'min_sale_usd_per_delivered_mt': str(thresholds[VARIABLES[2]]) if thresholds[VARIABLES[2]] is not None else None,
        'scenario_inputs': vars(t),
        'limitations': integrated['limitations'] + [
            'TGP-linked sale prices are references, not contracted receipts.',
            'Historical TC7 freight not available; freight input is hypothetical.',
            'Financing costs use the partial cash ledger, not C1 FOB-only interest.',
            'Each boundary varies one price holding all other inputs fixed.',
            'No transaction hedge, demurrage, domestic sales GST or bank credit limits.',
            'Peak funding is partial and not a complete importer liquidity requirement.'
        ]
    }


MAX_ENTRY_LAG_DAYS = 60


def check_entry_consistency(week, entry_date, max_lag_days=MAX_ENTRY_LAG_DAYS):
    """Audit fix: a frozen config entry date must not be silently paired with another year's reference week."""
    from datetime import date
    lag = (date.fromisoformat(entry_date) - date.fromisoformat(week)).days
    if lag < 0 or lag > max_lag_days:
        raise ValueError(f'customs_entry_date {entry_date} is {lag} days from reference week {week}; '
                         f'expected 0..{max_lag_days}. Set customs_entry_date (or --entry-lag-days) explicitly.')


def historical_sale_scenario(t, reference_csv, week, wholesale_discount='8', terminal_cost='12',
                             *, align_customs_fx=True, align_customs_rate=True):
    """Reference-linked, non-executable scenario; apply identical bridge as D4.4F.

    FX alignment uses a *reference-week proxy* for duty conversion, not a
    demonstrated FX settlement. Rate lookup uses the scenario customs entry
    date; legal exceptions are not modelled.
    """
    with open(reference_csv, newline='', encoding='utf-8-sig') as fh:
        rows = [r for r in csv.DictReader(fh) if r['week_ending_friday'] == week]
    if len(rows) != 1:
        raise ValueError('Reference week missing or duplicated')
    row = rows[0]
    if align_customs_rate:
        check_entry_consistency(week, t.customs_entry_date)
    if align_customs_fx:
        t = replace(t, audusd_usd_per_aud=row['audusd_usd_per_aud'])
    rate_info = None
    if align_customs_rate:
        rate_info = lookup(t.customs_entry_date)
        t = replace(t, customs_rate_aud_per_litre=str(rate_info.rate_aud_per_litre),
                    customs_rate_effective_date=rate_info.start.isoformat())
    adjusted, bridge = prepare_reference_transaction(row, t,
        PricingBridge(week, wholesale_discount, terminal_cost))
    return adjusted, {
        'week_ending_friday': week,
        **bridge,
        'reference_classification': 'HISTORICAL_WEEKLY_REFERENCE_NOT_EXECUTABLE',
        'customs_fx_basis': 'REFERENCE_WEEK_PROXY_NOT_SETTLEMENT' if align_customs_fx else 'EXPLICIT_TRANSACTION_SCENARIO',
        'customs_rate_basis': 'ENTRY_DATE_SCHEDULE_SCENARIO_SUBJECT_TO_LEGAL_EXCEPTIONS' if align_customs_rate else 'EXPLICIT_TRANSACTION_SCENARIO',
        'customs_rate_source_url': rate_info.source_url if rate_info else None,
        'gst_basis': 'ZERO_IMPORT_GST_STRESS_EXCLUSION_NOT_TAX_EXEMPTION' if D(t.import_gst_usd) == 0 else 'EXTERNALLY_SUPPLIED_SCENARIO',
        'limitations': ['Reference-week FX proxy is not evidence of actual conversion at customs payment.',
                        'AIP weekly TGP is not a contract or a price known at the beginning of that week.',
                        'Terminal and discount are hypothetical; GST cash ledger is incomplete.']
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', default='config/integrated_transaction_example.json')
    p.add_argument('--required-contribution', default='10')
    p.add_argument('--week', default=None)
    p.add_argument('--entry-lag-days', type=int, default=None,
                   help='Set customs_entry_date = reference week + N days (required for weeks far from the config entry date)')
    p.add_argument('--reference', default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--discount', default='8')
    p.add_argument('--terminal', default='12')
    p.add_argument('--output', default='data/processed/e35_cargo_decision.json')
    args = p.parse_args()
    t = Transaction(**json.loads(Path(args.config).read_text(encoding='utf-8')))
    metadata = None
    if args.week and args.entry_lag_days is not None:
        from dataclasses import replace as _r
        from datetime import date as _d, timedelta as _td
        t = _r(t, customs_entry_date=(_d.fromisoformat(args.week) + _td(days=args.entry_lag_days)).isoformat())
    if args.week:
        t, metadata = historical_sale_scenario(t, args.reference, args.week, args.discount, args.terminal)
    result = evaluate_decision(t, args.required_contribution)
    result['reference_linkage'] = metadata
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, default=str) + '\n', encoding='utf-8')
    for k in ('max_fob_usd_per_loaded_mt','max_freight_usd_per_loaded_mt','min_sale_usd_per_delivered_mt','base_peak_funding_usd'):
        print(k, result[k])
    print('Wrote', dest)

if __name__ == '__main__':
    main()
