"""E3.3: benchmark-linked financing sensitivity for conditional FOB thresholds.
SOFR snapshot is an observable benchmark; spread is explicitly hypothetical.
This re-solves the existing bridge using a replacement annual interest rate,
never subtracting a second financing charge.
"""
import argparse
import csv
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from .wholesale_bridge import BridgeScenario, compute


def run(reference_path, sofr_path, output_dir, spreads=(Decimal('0'), Decimal('0.02'), Decimal('0.04')), financed_days=30):
    with open(reference_path, newline='', encoding='utf-8-sig') as f:
        reference = list(csv.DictReader(f))
    with open(sofr_path, newline='', encoding='utf-8-sig') as f:
        observations = list(csv.DictReader(f))
    if not reference or not observations:
        raise ValueError('Empty input')
    lookup = {}
    for r in observations:
        d = r['week_ending_friday']
        if d in lookup: raise ValueError('Duplicate SOFR Friday')
        lookup[d] = r
    if len({r['week_ending_friday'] for r in reference}) != len(reference):
        raise ValueError('Duplicate market Friday')
    if financed_days < 0 or type(financed_days) is not int:
        raise ValueError('Invalid financing days')
    base = BridgeScenario(name='fixed_6pct')
    rows = []
    for ref in reference:
        d = ref['week_ending_friday']
        if d not in lookup or lookup[d]['status'] != 'MATCHED':
            raise ValueError(f'Missing validated SOFR for {d}')
        observation = lookup[d]
        effective = observation['sofr_effective_date']
        if not effective or effective >= d:
            raise ValueError(f'Look-ahead SOFR observation for {d}')
        sofr = Decimal(observation['sofr_percent_annual']) / 100
        fixed = compute(ref, replace(base, financed_days=financed_days))
        for spread in spreads:
            spread = Decimal(str(spread))
            if spread < 0 or spread > Decimal('0.25'):
                raise ValueError('Invalid hypothetical spread')
            annual = sofr + spread
            scenario = replace(base, name=f'sofr_plus_{int(spread*10000)}bp', annual_interest_fraction=annual, financed_days=financed_days)
            result = compute(ref, scenario)
            rows.append({'week_ending_friday':d,'sofr_effective_date':effective,
                         'sofr_percent_observed':str(sofr*100),'credit_spread_bp_hypothetical':str(spread*10000),
                         'annual_financing_rate_percent_scenario':str(annual*100),
                         'financed_days_assumed':financed_days,
                         'fixed_6pct_threshold_usd_per_mt':fixed['max_fob_usd_per_loaded_mt_scenario'],
                         'benchmark_linked_threshold_usd_per_mt':result['max_fob_usd_per_loaded_mt_scenario'],
                         'threshold_difference_usd_per_mt':str(Decimal(result['max_fob_usd_per_loaded_mt_scenario'])-Decimal(fixed['max_fob_usd_per_loaded_mt_scenario'])),
                         'classification':'CONDITIONAL_SCENARIO_NOT_EXECUTABLE'})
    dest=Path(output_dir);dest.mkdir(parents=True,exist_ok=True)
    with (dest/'e33_financing_thresholds.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    annual=[]
    for year in (2023,2024,2025):
        for spread in sorted({r['credit_spread_bp_hypothetical'] for r in rows},key=Decimal):
            sample=[r for r in rows if r['week_ending_friday'][:4]==str(year) and r['credit_spread_bp_hypothetical']==spread]
            if sample:
                avg=lambda k:sum(Decimal(r[k]) for r in sample)/len(sample)
                annual.append({'year':year,'credit_spread_bp_hypothetical':spread,'weeks':len(sample),
                               'mean_threshold_usd_per_mt':str(avg('benchmark_linked_threshold_usd_per_mt')),
                               'mean_change_vs_fixed_6pct_usd_per_mt':str(avg('threshold_difference_usd_per_mt'))})
    with (dest/'e33_annual_financing.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=annual[0].keys());w.writeheader();w.writerows(annual)
    audit={'weekly_observations':len(reference),'scenario_rows':len(rows),'spread_bp_hypothetical':sorted({r['credit_spread_bp_hypothetical'] for r in rows},key=Decimal),'financed_days_assumed':financed_days,'method':'Re-solve C1 algebraic FOB threshold using SOFR Friday snapshot plus hypothetical spread, replacing original 6% rate; no extra interest subtraction','limitations':['SOFR snapshots are not forward funding rates over the financing period','Credit spreads are exploratory and not historically observed','The existing bridge assumes only FOB acquisition is financed; not full cash-ledger funding','Freight and terminal charges remain illustrative','Historical Friday benchmark is not a contemporaneous executable cargo sale or purchase quote','Source observation availability conservatively approximated by previous effective date']}
    (dest/'e33_financing_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    return audit


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--reference',default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--sofr',default='data/processed/e32_sofr_weekly_publication_conservative.csv')
    p.add_argument('--output-dir',default='data/processed')
    args=p.parse_args()
    print(json.dumps(run(args.reference,args.sofr,args.output_dir),indent=2))

if __name__=='__main__': main()
