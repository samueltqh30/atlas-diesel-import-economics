"""ATLAS: information-set-safe, time-aware wholesale reference scenarios.

Decision uses only dated observations available on/before decision day. Ex-post
observations are segregated and never used to determine decision-time inputs.
All transaction and price assumptions are hypothetical; no historical arbitrage.
"""
import argparse
import csv
import json
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from .cargo_economics import D
from .integrated_transaction import Transaction
from .pricing_reconciliation import PricingBridge, reconcile
from .diesel_duty import lookup as duty_lookup


@dataclass(frozen=True)
class Timeline:
    decision_date: str
    loading_lag_days: int = 3
    arrival_lag_days: int = 12
    customs_lag_days: int = 14
    sale_lag_days: int = 18
    reference_max_age_days: int = 14
    publication_lag_days: int = 7
    ex_post_tolerance_days: int = 6
    expected_sale_change_fraction: str = '0'

    def __post_init__(self):
        date.fromisoformat(self.decision_date)
        for key in ('loading_lag_days', 'arrival_lag_days', 'customs_lag_days', 'sale_lag_days', 'reference_max_age_days', 'publication_lag_days', 'ex_post_tolerance_days'):
            value = getattr(self, key)
            if type(value) is not int or value < 0:
                raise ValueError(f'{key} must be a nonnegative integer')
        if not 0 <= self.loading_lag_days <= self.arrival_lag_days <= self.customs_lag_days <= self.sale_lag_days:
            raise ValueError('Timeline events out of order')
        if D(self.expected_sale_change_fraction) <= -1:
            raise ValueError('Expected sale change must exceed -100%')


def load_history(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError('Empty history')
    dates = [date.fromisoformat(r['week_ending_friday']) for r in rows]
    if len(dates) != len(set(dates)):
        raise ValueError('Duplicate reference dates')
    for r in rows:
        if r.get('fx_status') != 'MATCHED' or r.get('data_quality_status') != 'OK':
            raise ValueError('Invalid reference quality')
    return sorted(rows, key=lambda r: r['week_ending_friday'])


def select_reference(rows, as_of, max_age_days, publication_lag_days=7):
    """Conservative publication-lag proxy, NOT verified publication timestamps."""
    candidates = [r for r in rows if date.fromisoformat(r['week_ending_friday']) + timedelta(days=publication_lag_days) <= as_of]
    if not candidates:
        raise ValueError('No information-set eligible reference')
    row = candidates[-1]
    age = (as_of - date.fromisoformat(row['week_ending_friday'])).days
    if age > max_age_days:
        raise ValueError('Reference stale')
    return row


def analyze(rows, timeline: Timeline, transaction: Transaction, *, discount='8', terminal='12'):
    decision = date.fromisoformat(timeline.decision_date)
    sale_date = decision + timedelta(days=timeline.sale_lag_days)
    base = select_reference(rows, decision, timeline.reference_max_age_days, timeline.publication_lag_days)
    # Modify only the decision-time reference; keep actual history untouched.
    expected = dict(base)
    change = D(timeline.expected_sale_change_fraction)
    expected['tgp_aud_per_litre_ex_gst_reference'] = str(D(base['tgp_aud_per_litre_ex_gst_reference']) * (1 + change))
    # Reconcile() checks D1's original conversion when density=0.835;
    # update the matching derived field for the explicitly hypothetical scenario.
    expected['tgp_usd_per_mt_ex_gst_reference'] = str(D(base['tgp_usd_per_mt_ex_gst_reference']) * (1 + change))
    customs_day = decision + timedelta(days=timeline.customs_lag_days)
    # Customs rate is supplied independently: never infer a future rate from a future observation.
    # Audit fix: look the statutory rate up for the scenario entry date instead of carrying a frozen config rate.
    period = duty_lookup(customs_day)
    t = replace(transaction, customs_entry_date=customs_day.isoformat(),
                customs_rate_aud_per_litre=str(period.rate_aud_per_litre),
                customs_rate_effective_date=period.start.isoformat())
    result = reconcile(expected, t, PricingBridge(base['week_ending_friday'], discount, terminal))
    # Ex-post selection is strictly separate and only used for evaluation.
    later = [r for r in rows if date.fromisoformat(r['week_ending_friday']) >= sale_date]
    observed = later[0] if later and (date.fromisoformat(later[0]['week_ending_friday'])-sale_date).days <= timeline.ex_post_tolerance_days else None
    delta = None
    if observed:
        delta = str(D(observed['tgp_aud_per_litre_ex_gst_reference']) - D(base['tgp_aud_per_litre_ex_gst_reference']))
    return {
        'classification':'DECISION_TIME_SCENARIO_AND_SEPARATE_EX_POST_REFERENCE_NOT_EXECUTABLE',
        'timeline':{'decision_date':decision.isoformat(), 'loading_date':(decision+timedelta(days=timeline.loading_lag_days)).isoformat(), 'arrival_date':(decision+timedelta(days=timeline.arrival_lag_days)).isoformat(), 'customs_entry_date':customs_day.isoformat(), 'sale_date':sale_date.isoformat()},
        'decision_information':{'reference_date':base['week_ending_friday'], 'reference_age_days':(decision-date.fromisoformat(base['week_ending_friday'])).days, 'assumed_publication_lag_days':timeline.publication_lag_days, 'assumed_expected_sale_change_fraction':str(change), 'decision_time_transaction':result},
        'ex_post_evaluation':{'reference_date':observed['week_ending_friday'] if observed else None, 'reference_change_aud_per_litre_ex_gst':delta, 'status':'OBSERVED_AFTER_DECISION_NOT_AVAILABLE_AT_DECISION' if observed else 'MISSING'},
        'limitations':['Publication lag is a conservative scenario proxy, not verified historical release timestamps.', 'Customs rate and FX are explicit scenario inputs and may not match the future entry date.', 'Ex-post benchmark is not an executable sale price or realised P&L.', 'Expected future sale price uses a deterministic scenario, not a forecast.', 'Transaction cash-day offsets are independent assumptions; review alignment with event dates.']
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--config',default='config/integrated_transaction_example.json')
    p.add_argument('--decision-date',default='2025-02-07')
    p.add_argument('--expected-change',default='0')
    p.add_argument('--output',default='data/processed/d44g_time_aware.json')
    a=p.parse_args()
    t=Transaction(**json.loads(Path(a.config).read_text(encoding='utf-8')))
    result=analyze(load_history(a.input), Timeline(a.decision_date,expected_sale_change_fraction=a.expected_change), t)
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('ATLAS TIME-AWARE REFERENCE ONLY:',result['decision_information']['reference_date'])
    print('Ex-post status:',result['ex_post_evaluation']['status'])
    print('Wrote',out)

if __name__=='__main__':
    main()
