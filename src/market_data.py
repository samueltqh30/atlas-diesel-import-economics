from pathlib import Path
import argparse
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SOURCE = 'Australian Institute of Petroleum (AIP), AIP_TGP_Data_11-Dec-2026.xlsx, Diesel TGP worksheet'

def load_prices(path):
    frame = pd.read_excel(path, sheet_name='Diesel TGP', engine='openpyxl')
    frame = frame.rename(columns={frame.columns[0]: 'date', 'Sydney': 'sydney_aud_cents_per_litre'})
    frame['date'] = pd.to_datetime(frame['date'], errors='coerce')
    frame['sydney_aud_cents_per_litre'] = pd.to_numeric(frame['sydney_aud_cents_per_litre'], errors='coerce')
    return frame[['date', 'sydney_aud_cents_per_litre']]

def audit(frame):
    d = frame['date']; p = frame['sydney_aud_cents_per_litre']
    return {'rows': len(frame), 'missing_dates': int(d.isna().sum()), 'duplicate_dates': int(d.duplicated().sum()), 'missing_prices': int(p.isna().sum()), 'nonpositive_prices': int((p <= 0).sum()), 'first_date': str(d.min().date()), 'last_date': str(d.max().date()), 'unit': 'AUD cents/litre, GST inclusive', 'source': SOURCE}

def clean(frame):
    result = frame.dropna(subset=['date', 'sydney_aud_cents_per_litre']).copy()
    result = result[result['sydney_aud_cents_per_litre'] > 0]
    if result['date'].duplicated().any():
        raise ValueError('Duplicate dates require manual review')
    return result.sort_values('date').reset_index(drop=True)

def weekly(frame):
    # W-FRI means the observation week ends on Friday; require >=3 reported weekdays.
    series = frame.set_index('date')['sydney_aud_cents_per_litre']
    out = series.resample('W-FRI').agg(['mean', 'count']).reset_index()
    out.columns = ['week_ending_friday', 'sydney_mean_aud_cents_per_litre', 'observations']
    out['quality_flag'] = out['observations'].apply(lambda n: 'OK' if n >= 3 else 'LOW_COVERAGE')
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default='data/raw/AIP_TGP_Data_11-Dec-2026.xlsx')
    ap.add_argument('--output', default='data/processed')
    args = ap.parse_args()
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
    raw = load_prices(args.input); report = audit(raw)
    pd.Series(report).to_csv(out / 'data_quality_audit.csv', header=['value'])
    if report['missing_dates'] or report['duplicate_dates'] or report['missing_prices'] or report['nonpositive_prices']:
        raise ValueError('Data quality issues detected; inspect data_quality_audit.csv before proceeding')
    daily = clean(raw); daily.to_csv(out / 'sydney_diesel_daily.csv', index=False)
    w = weekly(daily); w.to_csv(out / 'sydney_diesel_weekly.csv', index=False)
    s = daily.set_index('date')['sydney_aud_cents_per_litre']
    yearly = s.resample('YE').agg(['mean', 'min', 'max', 'std', 'count'])
    yearly.index = yearly.index.year; yearly.index.name = 'year'
    yearly.to_csv(out / 'annual_summary.csv')
    plt.figure(figsize=(11, 4.5)); plt.plot(s.index, s.values, linewidth=0.85)
    plt.title('Sydney average diesel terminal gate price (GST inclusive)')
    plt.ylabel('AUD cents per litre'); plt.xlabel('Date'); plt.tight_layout()
    plt.savefig(out / 'sydney_diesel_history.png', dpi=170); plt.close()
    print('Audit:', report)
    print('Weekly rows:', len(w), '| Low-coverage weeks:', int((w.quality_flag != 'OK').sum()))
    print('Outputs:', out.resolve())

if __name__ == '__main__':
    main()
