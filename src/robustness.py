"""E1: evidence-tiered deterministic sensitivity, never a probability interval."""
import argparse, csv, json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from statistics import mean
from .historical_research import load_rows
from .wholesale_bridge import BridgeScenario, compute

D=Decimal
# No invented historical calibration: these are explicitly exploratory stress points.
CASES = {
 'base': {},
 'density_spec_low': {'density':'0.820'},
 'density_spec_high': {'density':'0.850'},
 'freight_plus_10_exploratory': {'freight_usd_per_loaded_mt':'30'},
 'freight_minus_10_exploratory': {'freight_usd_per_loaded_mt':'10'},
 'terminal_plus_10_exploratory': {'terminal_usd_per_delivered_mt':'22'},
 'discount_plus_10_exploratory': {'wholesale_discount_usd_per_delivered_mt':'18'},
 'financing_60d_exploratory': {'financed_days':60},
 'interest_9pct_exploratory': {'annual_interest_fraction':'0.09'},
 'loss_0p30pct_exploratory': {'loss_fraction':'0.003'},
 'combined_adverse_exploratory': {'freight_usd_per_loaded_mt':'30','terminal_usd_per_delivered_mt':'22','wholesale_discount_usd_per_delivered_mt':'18','financed_days':60,'annual_interest_fraction':'0.09','loss_fraction':'0.003'},
}
TIERS={'base':'BASE_ASSUMPTIONS', 'density_spec_low':'SPECIFICATION_BOUND_NOT_OBSERVED_DENSITY', 'density_spec_high':'SPECIFICATION_BOUND_NOT_OBSERVED_DENSITY'}

def run(input_path='data/processed/d2_duty_annotated_reference.csv', output_dir='data/processed'):
 rows=load_rows(input_path)
 if len(rows)!=156: raise ValueError('Expected 156 weekly rows')
 out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
 records=[]
 for r in rows:
  for name,params in CASES.items():
   density=D(params.get('density','0.835'))
   # Validate D1's original normalisation separately; override density only in the new scenario.
   scenario=BridgeScenario(name=name,**{k:v for k,v in params.items() if k!='density'})
   result=compute(r,scenario,density_kg_per_litre=density)
   records.append({'week_ending_friday':r['week_ending_friday'],'year':r['week_ending_friday'][:4],
    'scenario':name,'evidence_tier':TIERS.get(name,'EXPLORATORY_UNCALIBRATED'),
    'density_kg_per_litre':str(density),'threshold_usd_per_loaded_mt':result['max_fob_usd_per_loaded_mt_scenario']})
 with (out/'e1_weekly_robustness.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 annual=[]
 for name in CASES:
  sub=[r for r in records if r['scenario']==name]
  averages={year:mean(float(r['threshold_usd_per_loaded_mt']) for r in sub if r['year']==year) for year in ('2023','2024','2025')}
  annual.append({'scenario':name,'evidence_tier':TIERS.get(name,'EXPLORATORY_UNCALIBRATED'),
   'mean_2023_usd_mt':round(averages['2023'],3),'mean_2024_usd_mt':round(averages['2024'],3),
   'mean_2025_usd_mt':round(averages['2025'],3),'change_2023_2025_usd_mt':round(averages['2025']-averages['2023'],3),
   'direction_declined':averages['2025']<averages['2023']})
 with (out/'e1_annual_robustness.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(annual[0]));w.writeheader();w.writerows(annual)
 audit={'classification':'DETERMINISTIC_SENSITIVITY_NOT_STATISTICAL_CONFIDENCE_INTERVAL',
  'weeks':len(rows),'scenarios':len(CASES),'rows':len(records),
  'market_inputs':'Observed historical AIP Sydney TGP and RBA AUD/USD; statutory duty schedule from project, subject to evidence register.',
  'density_bounds':'0.820-0.850 kg/L technical specification bounds, not empirical cargo-density percentiles; historical applicability requires source review.',
  'exploratory_cases':'All freight, terminal, discount, financing and loss variations are uncalibrated stress assumptions; not observed historical ranges.',
  'missing_evidence':['TC7 freight observations in USD/MT or annual Worldscale flat rates and WS assessments','actual terminal tariffs and wholesale discounts','USD funding benchmark and borrower spread','observed cargo loss distributions','historical density and specification applicability'],
  'method':'Recompute audited Decimal wholesale bridge for every weekly observation; reference conversion audited against original 0.835 density before density stress.',
  'not_claimed':['executable arbitrage','historical profitability','probabilistic uncertainty bands','forecast accuracy']}
 (out/'e1_robustness_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
 return annual

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',default='data/processed/d2_duty_annotated_reference.csv');p.add_argument('--output-dir',default='data/processed');a=p.parse_args()
 result=run(a.input,a.output_dir)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
