"""ATLAS D2.3: deterministic reverse-FOB sensitivities, not historical profits."""
import argparse
import csv
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from statistics import mean
from .wholesale_bridge import BridgeScenario, compute

D = Decimal
DEFAULT_GRIDS = {
    'freight_usd_per_loaded_mt': ['10', '20', '30', '40', '50'],
    'wholesale_discount_usd_per_delivered_mt': ['0', '8', '16', '24'],
    'terminal_usd_per_delivered_mt': ['5', '12', '20', '30'],
    'annual_interest_fraction': ['0.03', '0.06', '0.09', '0.12'],
    'financed_days': [15, 30, 45, 60],
    'loss_fraction': ['0', '0.0015', '0.003', '0.005'],
    'required_contribution_usd_per_loaded_mt': ['0', '10', '20', '30'],
}

def change(s, key, value):
    if key not in DEFAULT_GRIDS:
        raise ValueError('unsupported sensitivity input')
    return replace(s, **{key: int(value) if key == 'financed_days' else D(str(value))})

def run(rows, scenario=None, grids=None):
    scenario = scenario or BridgeScenario(name='base')
    grids = grids or DEFAULT_GRIDS
    if not rows:
        raise ValueError('empty source data')
    seen = set()
    for r in rows:
        date = r['week_ending_friday']
        if date in seen:
            raise ValueError('duplicate date')
        seen.add(date)
    records = []
    for r in rows:
        base = D(compute(r, scenario)['max_fob_usd_per_loaded_mt_scenario'])
        for parameter, values in grids.items():
            for value in values:
                trial = change(scenario, parameter, value)
                threshold = D(compute(r, trial)['max_fob_usd_per_loaded_mt_scenario'])
                records.append({
                    'week_ending_friday': r['week_ending_friday'],
                    'parameter': parameter,
                    'value': str(value),
                    'baseline_fob_usd_per_mt': str(base),
                    'scenario_fob_usd_per_mt': str(threshold),
                    'delta_fob_usd_per_mt': str(threshold-base),
                    'classification': 'SCENARIO_THRESHOLD_NOT_EXECUTABLE',
                })
    return records

def two_way(rows, scenario=None, freight_values=None, discount_values=None):
    scenario = scenario or BridgeScenario(name='base')
    freight_values = freight_values or ['10','20','30','40','50']
    discount_values = discount_values or ['0','8','16','24']
    results=[]
    for r in rows:
        for freight in freight_values:
            for discount in discount_values:
                s = replace(scenario, freight_usd_per_loaded_mt=D(str(freight)), wholesale_discount_usd_per_delivered_mt=D(str(discount)))
                threshold = compute(r,s)['max_fob_usd_per_loaded_mt_scenario']
                results.append({'week_ending_friday':r['week_ending_friday'],'freight_usd_per_loaded_mt':str(freight),'discount_usd_per_delivered_mt':str(discount),'max_fob_usd_per_loaded_mt':threshold,'classification':'SCENARIO_THRESHOLD_NOT_EXECUTABLE'})
    return results

def write_csv(path, rows):
    if not rows: raise ValueError('empty output')
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--output-dir',default='data/processed')
    args=p.parse_args()
    with open(args.input,encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    one=run(rows)
    two=two_way(rows)
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'d23_one_way_sensitivity.csv',one)
    write_csv(out/'d23_freight_discount_grid.csv',two)
    summary=[]
    for parameter in DEFAULT_GRIDS:
        for value in DEFAULT_GRIDS[parameter]:
            vals=[float(r['delta_fob_usd_per_mt']) for r in one if r['parameter']==parameter and r['value']==str(value)]
            summary.append({'parameter':parameter,'value':str(value),'mean_delta_usd_per_mt':round(mean(vals),4),'min_delta_usd_per_mt':round(min(vals),4),'max_delta_usd_per_mt':round(max(vals),4)})
    write_csv(out/'d23_sensitivity_summary.csv',summary)
    audit={'classification':'DETERMINISTIC_SCENARIOS_NOT_HISTORICAL_ARBITRAGE','source_file':args.input,'weeks':len(rows),'one_way_rows':len(one),'two_way_rows':len(two),'baseline':{k:str(v) for k,v in vars(BridgeScenario(name='base')).items()},'warnings':['All sensitivity inputs are hypothetical and constant across the historical window.','Sydney TGP is not an executable cargo sales quote.','FOB and freight historical series are not available; do not interpret thresholds as profits.','Duty convention and terminal discount require commercial/legal validation.','Results compare same-date reference snapshots, not actual shipping/pricing windows.','Sensitivity ranges are illustrative, not statistically calibrated stress probabilities.']}
    (out/'d23_sensitivity_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    print(f"D2.3: {len(rows)} weeks; {len(one)} one-way scenarios; {len(two)} two-way scenarios")
    print('Wrote d23_one_way_sensitivity.csv, d23_freight_discount_grid.csv, d23_sensitivity_summary.csv, d23_sensitivity_audit.json')

if __name__=='__main__': main()
