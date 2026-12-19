"""ATLAS D1: join verified Sydney weekly TGP with optional observed AUD/USD.

No imputation, no synthetic historical FX, no inference of executable cargo prices.
Run from the ATLAS repository root: python -m src.market_integration
"""
from pathlib import Path
import argparse
import json
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

REQUIRED_TGP = {'week_ending_friday','sydney_mean_aud_cents_per_litre','observations','quality_flag'}
REQUIRED_FX = {'date','audusd_usd_per_aud'}

def read_weekly_tgp(path):
    df = pd.read_csv(path)
    if not REQUIRED_TGP.issubset(df.columns):
        raise ValueError(f'Missing TGP columns: {REQUIRED_TGP-set(df.columns)}')
    df['week_ending_friday'] = pd.to_datetime(df['week_ending_friday'], errors='raise')
    df['sydney_mean_aud_cents_per_litre'] = pd.to_numeric(df['sydney_mean_aud_cents_per_litre'], errors='raise')
    if df.week_ending_friday.duplicated().any() or df.sydney_mean_aud_cents_per_litre.isna().any() or (df.sydney_mean_aud_cents_per_litre <= 0).any():
        raise ValueError('Invalid TGP dates or prices')
    if (df.week_ending_friday.dt.day_of_week != 4).any():
        raise ValueError('TGP week-ending dates must be Fridays')
    return df.sort_values('week_ending_friday').reset_index(drop=True)

def read_fx(path):
    df = pd.read_csv(path)
    if not REQUIRED_FX.issubset(df.columns):
        raise ValueError(f'Missing FX columns: {REQUIRED_FX-set(df.columns)}')
    df['date'] = pd.to_datetime(df['date'], errors='raise')
    df['audusd_usd_per_aud'] = pd.to_numeric(df['audusd_usd_per_aud'], errors='raise')
    if df.date.duplicated().any() or df.audusd_usd_per_aud.isna().any() or (df.audusd_usd_per_aud <= 0).any():
        raise ValueError('Invalid FX dates or rates')
    return df.sort_values('date').reset_index(drop=True)

def integrate(tgp, fx=None, density=0.835, gst=0.10, max_fx_lag_days=3):
    if density <= 0 or not (0 <= gst < 1) or max_fx_lag_days < 0:
        raise ValueError('Invalid density, GST, or FX lag')
    out = tgp.copy().sort_values('week_ending_friday')
    out['tgp_aud_per_litre_ex_gst_reference'] = out.sydney_mean_aud_cents_per_litre / 100 / (1+gst)
    out['tgp_aud_per_mt_ex_gst_reference'] = out.tgp_aud_per_litre_ex_gst_reference * 1000 / density
    out['audusd_usd_per_aud'] = float('nan')
    out['fx_observation_date'] = pd.NaT
    out['fx_age_days'] = float('nan')
    out['tgp_usd_per_mt_ex_gst_reference'] = float('nan')
    out['fx_status'] = 'NO_FX_DATA'
    if fx is not None:
        left = out.drop(columns=['audusd_usd_per_aud','fx_observation_date','fx_age_days','tgp_usd_per_mt_ex_gst_reference','fx_status'])
        right = fx[['date','audusd_usd_per_aud']].rename(columns={'date':'fx_observation_date'})
        out = pd.merge_asof(left.sort_values('week_ending_friday'),right.sort_values('fx_observation_date'),left_on='week_ending_friday',right_on='fx_observation_date',direction='backward',tolerance=pd.Timedelta(days=max_fx_lag_days))
        out['fx_age_days'] = (out.week_ending_friday-out.fx_observation_date).dt.days
        out['fx_status'] = out.fx_observation_date.notna().map({True:'MATCHED',False:'MISSING_OR_STALE_FX'})
        out['tgp_usd_per_mt_ex_gst_reference'] = out.tgp_aud_per_mt_ex_gst_reference * out.audusd_usd_per_aud
    out['reference_status'] = 'WHOLESALE_REFERENCE_NOT_CARGO_BID'
    out['data_quality_status'] = out.quality_flag
    return out

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--tgp',default='data/processed/sydney_diesel_weekly.csv')
    p.add_argument('--fx',default=None,help='Optional observed daily FX CSV; date,audusd_usd_per_aud')
    p.add_argument('--fx-source',default=None,help='Required if --fx is supplied; source name or URL')
    p.add_argument('--density',type=float,default=0.835,help='Assumed diesel density kg/L at 15C')
    p.add_argument('--gst',type=float,default=0.10,help='Assumed GST fraction; verify historical applicability')
    p.add_argument('--start',default='2023-01-01')
    p.add_argument('--end',default='2025-12-31')
    p.add_argument('--output',default='data/processed')
    a=p.parse_args(argv)
    if a.fx and not a.fx_source:
        p.error('--fx-source is required when supplying --fx')
    tgp=read_weekly_tgp(a.tgp)
    tgp=tgp.loc[tgp.week_ending_friday.between(pd.Timestamp(a.start),pd.Timestamp(a.end))]
    if tgp.empty: raise ValueError('No TGP data in selected date window')
    fx=read_fx(a.fx) if a.fx else None
    out=integrate(tgp,fx,density=a.density,gst=a.gst)
    dest=Path(a.output); dest.mkdir(parents=True,exist_ok=True)
    out.to_csv(dest/'d1_sydney_weekly_reference.csv',index=False,date_format='%Y-%m-%d')
    audit={'classification':'REFERENCE_ONLY_NOT_EXECUTABLE','window_start':a.start,'window_end':a.end,'weekly_rows':int(len(out)),'low_coverage_tgp_weeks':int((out.quality_flag!='OK').sum()),'fx_matched_weeks':int((out.fx_status=='MATCHED').sum()),'fx_missing_weeks':int((out.fx_status!='MATCHED').sum()),'tgp_source':'AIP Diesel TGP worksheet via ATLAS Stage B','fx_source':a.fx_source if a.fx else 'NOT_PROVIDED','density_kg_per_litre_ASSUMED':a.density,'gst_fraction_ASSUMED':a.gst,'fx_alignment':'most recent observation on or before TGP Friday, max 3 calendar days; no forward fill beyond 3 days','warning':'GST-exclusive wholesale reference is not an executable cargo bid; no import parity or arbitrage profitability inferred.'}
    (dest/'d1_integration_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    fig,ax=plt.subplots(figsize=(10,4));ax.plot(out.week_ending_friday,out.sydney_mean_aud_cents_per_litre);ax.set(title='Sydney weekly diesel TGP (2023-2025 study window)',xlabel='Week ending Friday',ylabel='A cents/L (GST inclusive)');fig.autofmt_xdate();fig.tight_layout();fig.savefig(dest/'d1_sydney_weekly_reference.png',dpi=150);plt.close(fig)
    print(json.dumps(audit,indent=2))
    print('Saved',dest/'d1_sydney_weekly_reference.csv')

if __name__=='__main__': main()
