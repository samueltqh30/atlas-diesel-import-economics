"""ATLAS D2.1: Effective-date diesel duty lookup, research use only."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

DEFAULT_SCHEDULE = Path(__file__).resolve().parents[1] / 'config' / 'diesel_duty_2023_2025.csv'

@dataclass(frozen=True)
class DutyPeriod:
    start: date
    end: date
    rate_aud_per_litre: Decimal
    source_url: str


def load_schedule(path=DEFAULT_SCHEDULE):
    with open(path, newline='', encoding='utf-8-sig') as file:
        records = list(csv.DictReader(file))
    if not records:
        raise ValueError('Empty duty schedule')
    periods = []
    for row in records:
        p = DutyPeriod(date.fromisoformat(row['effective_from']),
                       date.fromisoformat(row['effective_to']),
                       Decimal(row['aud_per_litre']), row['source_url'])
        if p.end < p.start or p.rate_aud_per_litre < 0 or not p.source_url.startswith('https://'):
            raise ValueError(f'Invalid duty period: {row}')
        periods.append(p)
    periods.sort(key=lambda p: p.start)
    for a, b in zip(periods, periods[1:]):
        if a.end + timedelta(days=1) != b.start:
            raise ValueError(f'Gap or overlap between {a.end} and {b.start}')
    return periods


def lookup(day, periods=None):
    day = date.fromisoformat(day) if isinstance(day, str) else day
    for period in (periods if periods is not None else load_schedule()):
        if period.start <= day <= period.end:
            return period
    raise ValueError(f'No validated duty rate for {day}')


def annotate(input_csv, output_csv, date_column='week_ending_friday'):
    periods = load_schedule()
    with open(input_csv, newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        if date_column not in (reader.fieldnames or []):
            raise ValueError(f'Missing date column {date_column}; found {reader.fieldnames}')
        rows = list(reader)
        fields = list(reader.fieldnames) + ['duty_aud_per_litre', 'duty_source_url', 'duty_effective_from']
    for row in rows:
        period = lookup(row[date_column][:10], periods)
        row['duty_aud_per_litre'] = str(period.rate_aud_per_litre)
        row['duty_source_url'] = period.source_url
        row['duty_effective_from'] = period.start.isoformat()
    target = Path(output_csv)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, 'w', newline='', encoding='utf-8') as dest:
        writer = csv.DictWriter(dest, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f'Annotated {len(rows)} rows: {target}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='data/processed/d1_sydney_weekly_reference.csv')
    parser.add_argument('--output', default='data/processed/d2_duty_annotated_reference.csv')
    parser.add_argument('--date-column', default='week_ending_friday')
    args = parser.parse_args()
    annotate(args.input, args.output, args.date_column)
