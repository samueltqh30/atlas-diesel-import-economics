"""Reproduce and verify the RBA F11.1 FXRUSD daily CSV from archived XLSX files.

No network access; source values are read without spreadsheet formula evaluation.
"""
import argparse
import csv
import hashlib
import io
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import openpyxl

SOURCES = ('evidence/rba/2018-2022.xlsx', 'evidence/rba/2023-current.xlsx')
TARGET = 'data/raw/audusd_daily.csv'
HEADER = ['date', 'audusd_usd_per_aud']


def read_sources(paths):
    observations = {}
    hashes = {}
    for path in paths:
        path = Path(path)
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            if 'Data' not in wb.sheetnames:
                raise ValueError(f'{path}: Data sheet missing')
            ws = wb['Data']
            ws.reset_dimensions()
            iterator = ws.iter_rows(values_only=True)
            metadata = [next(iterator) for _ in range(11)]
            if (metadata[1][1] != 'A$1=USD' or metadata[3][1] != 'Daily'
                    or metadata[5][1] != 'USD' or metadata[10][1] != 'FXRUSD'):
                raise ValueError(f'{path}: unexpected RBA series metadata')
            for row in iterator:
                if not row or row[0] is None:
                    continue
                d = row[0]
                if isinstance(d, datetime):
                    d = d.date()
                if not isinstance(d, date):
                    raise ValueError(f'{path}: invalid date {d!r}')
                try:
                    value = Decimal(str(row[1]))
                except (InvalidOperation, TypeError) as e:
                    raise ValueError(f'{path}: invalid FX at {d}') from e
                if not value.is_finite() or value <= 0 or value >= 2:
                    raise ValueError(f'{path}: implausible AUD/USD at {d}')
                if d in observations:
                    raise ValueError(f'Duplicate date across RBA sources: {d}')
                observations[d] = value
        finally:
            wb.close()
    if not observations:
        raise ValueError('No RBA observations')
    return observations, hashes


def csv_bytes(observations):
    buf = io.StringIO(newline='')
    writer = csv.writer(buf, lineterminator='\r\n')
    writer.writerow(HEADER)
    for day, value in sorted(observations.items()):
        writer.writerow([day.isoformat(), format(value, '.4f')])
    return buf.getvalue().encode('utf-8')


def verify(paths=SOURCES, target=TARGET, write=False):
    observations, hashes = read_sources(paths)
    expected = csv_bytes(observations)
    target = Path(target)
    if write:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(expected)
    if not target.is_file():
        raise FileNotFoundError(f'Missing FX CSV: {target}')
    with target.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise ValueError('CSV headers differ from expected schema')
        actual = {}
        for row in reader:
            d = date.fromisoformat(row['date'])
            v = Decimal(row['audusd_usd_per_aud'])
            if d in actual:
                raise ValueError(f'Duplicate date in CSV: {d}')
            actual[d] = v
    missing = sorted(set(observations) - set(actual))
    extra = sorted(set(actual) - set(observations))
    mismatches = [(d.isoformat(), str(observations[d]), str(actual[d])) for d in observations.keys() & actual.keys() if observations[d] != actual[d]]
    report = {'status':'PASS' if not(missing or extra or mismatches) else 'FAIL',
              'source_series':'RBA F11.1 FXRUSD (A$1=USD)',
              'source_sha256':hashes, 'source_rows':len(observations),
              'csv_rows':len(actual), 'first_date':min(observations).isoformat(),
              'last_date':max(observations).isoformat(),
              'missing_dates':len(missing),'extra_dates':len(extra),
              'value_mismatches':len(mismatches),
              'examples':{'missing':[str(x) for x in missing[:5]],'extra':[str(x) for x in extra[:5]],'mismatches':mismatches[:5]},
              'generated_csv_sha256':hashlib.sha256(expected).hexdigest(),
              'existing_csv_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    if report['status'] != 'PASS':
        raise ValueError(json.dumps(report,indent=2))
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--sources',nargs=2,default=list(SOURCES))
    parser.add_argument('--target',default=TARGET)
    parser.add_argument('--write',action='store_true',help='Rebuild target from originals; otherwise verify only')
    parser.add_argument('--report',default='data/processed/rba_source_audit.json')
    args=parser.parse_args()
    report=verify(args.sources,args.target,args.write)
    p=Path(args.report);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f"RBA FX source verification: {report['status']} | {report['source_rows']} observations | {report['value_mismatches']} mismatches")

if __name__ == '__main__':
    main()
