"""E3.2: auditable NY Fed SOFR export normalization and conservative Friday availability alignment.

SOFR is generally published on the next US business day after its effective date.
For Friday snapshots this module excludes Friday-effective observations, avoiding
known same-day look-ahead. This does NOT establish a precise intraday timestamp.
"""
import argparse
import csv
import hashlib
import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

EXPECTED_COLUMNS = {'Effective Date', 'Rate Type', 'Rate (%)'}
SOURCE_URL = 'https://markets.newyorkfed.org/api/rates/secured/sofr/search.csv'


def parse_export(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not EXPECTED_COLUMNS.issubset(set(reader.fieldnames or [])):
            raise ValueError('Expected official NY Fed columns: Effective Date, Rate Type, Rate (%)')
        rates = {}
        for row in reader:
            if row['Rate Type'].strip() != 'SOFR':
                raise ValueError('Unexpected rate type')
            d = datetime.strptime(row['Effective Date'].strip(), '%m/%d/%Y').date()
            if d in rates:
                raise ValueError(f'Duplicate SOFR date: {d}')
            v = Decimal(row['Rate (%)'].strip())
            if not v.is_finite() or not Decimal('0') < v < Decimal('30'):
                raise ValueError(f'Invalid SOFR percentage: {d}')
            rates[d] = v
    if not rates:
        raise ValueError('No SOFR observations')
    return rates


def align_weekly(rates, fridays, max_age_days=7):
    result = []
    for d in fridays:
        friday = date.fromisoformat(d) if isinstance(d, str) else d
        if friday.weekday() != 4:
            raise ValueError(f'Expected Friday: {friday}')
        # Conservative: Friday effective SOFR is published the following US business day.
        available = [(dt, val) for dt, val in rates.items() if dt < friday and 0 < (friday-dt).days <= max_age_days]
        chosen = max(available, default=None, key=lambda x: x[0])
        result.append({'week_ending_friday': friday.isoformat(),
                       'sofr_effective_date': chosen[0].isoformat() if chosen else '',
                       'sofr_percent_annual': str(chosen[1]) if chosen else '',
                       'age_days': (friday-chosen[0]).days if chosen else '',
                       'status': 'MATCHED' if chosen else 'MISSING'})
    return result


def run(source, weekly_reference, output_dir):
    source = Path(source)
    rates = parse_export(source)
    with open(weekly_reference, newline='', encoding='utf-8-sig') as f:
        weekly = list(csv.DictReader(f))
    if not weekly or 'week_ending_friday' not in weekly[0]:
        raise ValueError('Missing historical Friday reference')
    aligned = align_weekly(rates, [r['week_ending_friday'] for r in weekly])
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    with (out/'e32_sofr_weekly_publication_conservative.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=aligned[0].keys())
        w.writeheader(); w.writerows(aligned)
    years = {}
    for year in (2023, 2024, 2025):
        vals = [v for d,v in rates.items() if d.year == year]
        years[str(year)] = {'observations':len(vals), 'mean_sofr_percent':str(sum(vals)/len(vals)) if vals else None,
                            'minimum_percent':str(min(vals)) if vals else None,
                            'maximum_percent':str(max(vals)) if vals else None}
    audit = {'source':'Federal Reserve Bank of New York', 'source_url':SOURCE_URL,
             'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
             'observations':len(rates),'earliest':min(rates).isoformat(),'latest':max(rates).isoformat(),
             'matched_fridays':sum(r['status']=='MATCHED' for r in aligned),
             'total_fridays':len(aligned),'missing_fridays':[r['week_ending_friday'] for r in aligned if r['status']=='MISSING'],
             'annual':years,
             'alignment':'Latest effective date strictly before Friday; conservative next-US-business-day publication proxy',
             'classification':'OBSERVED_OVERNIGHT_BENCHMARK_NOT_EXECUTABLE_TRADE_FINANCE',
             'caveats':['No verified intraday publication timestamp or historical revision vintage',
                        'SOFR is an overnight secured benchmark, not an importer credit facility rate',
                        'No credit spread, fees, collateral or term structure inferred']}
    (out/'e32_sofr_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    return audit


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',default='data/raw/sofr_nyfed_daily_original.csv')
    p.add_argument('--weekly-reference',default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--output-dir',default='data/processed')
    args=p.parse_args()
    print(json.dumps(run(args.input,args.weekly_reference,args.output_dir),indent=2))

if __name__=='__main__': main()
