"""ATLAS D3: descriptive historical scenario-threshold analysis, NOT arbitrage P&L."""
import argparse
import csv
import itertools
import json
from pathlib import Path
from statistics import mean
from decimal import Decimal
from .wholesale_bridge import BridgeScenario, compute as bridge_compute

DENSITY = 0.835
GST = 0.10

def load_rows(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError('Empty input')
    dates = [r['week_ending_friday'] for r in rows]
    if len(dates) != len(set(dates)):
        raise ValueError('Duplicate weeks')
    for r in rows:
        if r['fx_status'] != 'MATCHED' or r['data_quality_status'] != 'OK':
            raise ValueError('Invalid quality flag')
    return sorted(rows, key=lambda r: r['week_ending_friday'])

def get_scenario(path, name='base'):
    scenarios = json.loads(Path(path).read_text(encoding='utf-8'))
    s = next((x for x in scenarios if x['name'] == name), None)
    if s is None:
        raise ValueError('Scenario missing: '+name)
    # Audit fix: derive defaults from BridgeScenario (single authority) instead of a duplicated literal dict.
    _b = BridgeScenario(name='defaults')
    _keys = ('loaded_mt','loss_fraction','freight_usd_per_loaded_mt','insurance_usd_per_loaded_mt','port_usd_per_delivered_mt',
             'other_usd_per_loaded_mt','fixed_voyage_usd','terminal_usd_per_delivered_mt','wholesale_discount_usd_per_delivered_mt',
             'required_contribution_usd_per_loaded_mt','annual_interest_fraction','financed_days')
    defaults = {k: (getattr(_b, k) if k == 'financed_days' else float(getattr(_b, k))) for k in _keys}
    defaults.update({k:float(v) for k,v in s.items() if k!='name'})
    return defaults

def threshold(tgp_cents, fx, duty_aud_l, s):
    """Use the audited Decimal-based bridge as the sole financial calculation authority.

    Synthetic row is a scenario counterfactual, NOT an observed market quote.
    """
    if float(fx) <= 0 or float(tgp_cents) <= 0 or float(duty_aud_l) < 0:
        raise ValueError('Invalid price or FX')
    tgp_aud_l = Decimal(str(tgp_cents)) / Decimal('100') / Decimal('1.10')
    fx_d = Decimal(str(fx))
    reference = tgp_aud_l * Decimal('1000') / Decimal('0.835') * fx_d
    row = {
        'week_ending_friday': '2023-01-06',
        'fx_status': 'MATCHED', 'data_quality_status': 'OK',
        'audusd_usd_per_aud': str(fx_d),
        'tgp_aud_per_litre_ex_gst_reference': str(tgp_aud_l),
        'duty_aud_per_litre': str(duty_aud_l),
        'tgp_usd_per_mt_ex_gst_reference': str(reference),
    }
    scenario = BridgeScenario(name='historical_counterfactual', **{
        k: (int(v) if k == 'financed_days' else str(v))
        for k, v in s.items() if k != 'name'
    })
    return float(Decimal(bridge_compute(row, scenario)['max_fob_usd_per_loaded_mt_scenario']))

def row_value(r,s):
    return threshold(r['sydney_mean_aud_cents_per_litre'],r['audusd_usd_per_aud'],r['duty_aud_per_litre'],s)

def shapley_2023_2025(rows,s):
    """Symmetric three-factor decomposition, matching calendar-week ordinal across years.

    Replaces observed weekly TGP, FX and duty one at a time, holding all other
    scenario costs fixed. This is an accounting decomposition, not causality.
    """
    a=[r for r in rows if r['week_ending_friday'].startswith('2023-')]
    b=[r for r in rows if r['week_ending_friday'].startswith('2025-')]
    if len(a)!=52 or len(b)!=52:
        raise ValueError('Expected 52 weekly observations in each comparison year')
    factors=['sydney_mean_aud_cents_per_litre','audusd_usd_per_aud','duty_aud_per_litre']
    contributions={k:0.0 for k in factors}
    for x,y in zip(a,b):
        for order in itertools.permutations(factors):
            current={k:float(x[k]) for k in factors}
            old=threshold(*[current[k] for k in factors],s)
            for k in order:
                current[k]=float(y[k])
                new=threshold(*[current[z] for z in factors],s)
                contributions[k]+=(new-old)/(52*6)
                old=new
    start=mean(row_value(r,s) for r in a)
    end=mean(row_value(r,s) for r in b)
    if abs(sum(contributions.values())-(end-start))>1e-7:
        raise AssertionError('Attribution failed to reconcile')
    return {'mean_2023':start,'mean_2025':end,'total_change':end-start,'contributions':contributions,
            'method':'Symmetric Shapley allocation of 2023-to-2025 change, 52 ordinal week pairs; fixed hypothetical cost assumptions; not causal'}

def run(source, config, output_dir):
    rows=load_rows(source); s=get_scenario(config)
    if len(rows)!=156:
        raise ValueError(f'Expected 156 observations, got {len(rows)}')
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    weekly=[]
    for r in rows:
        weekly.append({'week_ending_friday':r['week_ending_friday'], 'year':r['week_ending_friday'][:4],
                       'sydney_tgp_aud_cents_per_litre':r['sydney_mean_aud_cents_per_litre'],
                       'audusd':r['audusd_usd_per_aud'], 'duty_aud_per_litre':r['duty_aud_per_litre'],
                       'indicative_max_fob_usd_per_loaded_mt':round(row_value(r,s),6),
                       'classification':'SCENARIO_THRESHOLD_NOT_OBSERVED_FOB'})
    with (out/'d3_weekly_research.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(weekly[0]));w.writeheader();w.writerows(weekly)
    annual=[]
    for yr in ('2023','2024','2025'):
        sub=[r for r in weekly if r['year']==yr]
        annual.append({'year':yr,'weeks':len(sub),'average_tgp_aud_cents_per_litre':round(mean(float(r['sydney_tgp_aud_cents_per_litre']) for r in sub),4),
                       'average_fx_usd_per_aud':round(mean(float(r['audusd']) for r in sub),6),
                       'average_duty_aud_per_litre':round(mean(float(r['duty_aud_per_litre']) for r in sub),6),
                       'mean_threshold_usd_per_mt':round(mean(r['indicative_max_fob_usd_per_loaded_mt'] for r in sub),4),
                       'min_threshold_usd_per_mt':round(min(r['indicative_max_fob_usd_per_loaded_mt'] for r in sub),4),
                       'max_threshold_usd_per_mt':round(max(r['indicative_max_fob_usd_per_loaded_mt'] for r in sub),4)})
    with (out/'d3_annual_summary.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(annual[0]));w.writeheader();w.writerows(annual)
    attribution=shapley_2023_2025(rows,s)
    audit={'classification':'DESCRIPTIVE_SCENARIO_ANALYSIS_NOT_ARBITRAGE', 'rows':len(rows),'years':[2023,2024,2025],
           'base_scenario':s,'attribution':attribution,
           'limitations':['No observed Singapore FOB series, cargo bids, or contemporaneous freight quotes.',
           'Duty treatment, density, GST recovery, terminal cost and discount assumptions require independent commercial/legal validation.',
           'FX and TGP share a Friday reference date; actual cargo procurement and delivery windows differ.',
           'Shapley attribution is arithmetic, not causal; matching weeks by ordinal position does not represent a shipment schedule.',
           'Scenario assumptions held fixed through history; resulting thresholds are not executable prices.']}
    (out/'d3_research_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    return annual,attribution

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--config',default='config/bridge_scenarios.json')
    p.add_argument('--output-dir',default='data/processed')
    args=p.parse_args()
    annual,attr=run(args.input,args.config,args.output_dir)
    print(json.dumps({'annual':annual,'attribution':attr},indent=2))

if __name__=='__main__': main()
