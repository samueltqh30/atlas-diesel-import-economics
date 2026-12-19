"""E3.6: non-mutating historical context audit for E3.5 decision scenarios.

An observed Friday TGP/FX/duty benchmark does not determine an actual cargo's
customs entry, financing dates, executable sale price, or contracted FX.
"""
import argparse
import csv
import json
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from .integrated_transaction import Transaction
from .cargo_decision import historical_sale_scenario, evaluate_decision


def audit_context(t, row, week):
    if row['week_ending_friday'] != week:
        raise ValueError('Incorrect historical reference row')
    if row['fx_status'] != 'MATCHED' or row['data_quality_status'] != 'OK':
        raise ValueError('Historical reference not quality approved')
    observed_fx = Decimal(row['audusd_usd_per_aud'])
    observed_duty = Decimal(row['duty_aud_per_litre'])
    fx_diff = Decimal(t.audusd_usd_per_aud) - observed_fx
    duty_diff = Decimal(t.customs_rate_aud_per_litre) - observed_duty
    entry = date.fromisoformat(t.customs_entry_date)
    friday = date.fromisoformat(week)
    issues = []
    if fx_diff:
        issues.append('SCENARIO_FX_DIFFERS_FROM_REFERENCE_WEEK')
    if duty_diff:
        issues.append('SCENARIO_DUTY_DIFFERS_FROM_REFERENCE_WEEK')
    if entry != friday:
        issues.append('CUSTOMS_ENTRY_DATE_DIFFERS_FROM_REFERENCE_WEEK')
    if Decimal(t.import_gst_usd) == 0:
        issues.append('ZERO_IMPORT_GST_IS_SCENARIO_NOT_VERIFIED_TAX_TREATMENT')
    issues.append('SALES_GST_LEDGER_EXCLUDED_PEAK_FUNDING_PARTIAL')
    return {
        'classification': 'HISTORICAL_CONTEXT_AUDIT_NOT_EXECUTABLE',
        'reference_week': week,
        'reference': {
            'fx_observation_date': row['fx_observation_date'],
            'audusd_usd_per_aud': row['audusd_usd_per_aud'],
            'duty_aud_per_litre': row['duty_aud_per_litre'],
            'duty_effective_from': row['duty_effective_from'],
            'duty_source_url': row['duty_source_url'],
            'tgp_usd_per_mt_ex_gst_reference': row['tgp_usd_per_mt_ex_gst_reference']},
        'scenario': {
            'customs_entry_date': t.customs_entry_date,
            'customs_rate_effective_date': t.customs_rate_effective_date,
            'audusd_usd_per_aud': t.audusd_usd_per_aud,
            'customs_rate_aud_per_litre': t.customs_rate_aud_per_litre,
            'funding_rate': t.funding_rate,
            'import_gst_usd': t.import_gst_usd},
        'differences': {'fx_usd_per_aud': str(fx_diff), 'duty_aud_per_litre': str(duty_diff)},
        'flags': issues,
        'historical_transaction_verified': False,
        'interpretation': ('The TGP and reference-week FX/duty are observed historical context. '
            'Transaction FX, duty, sale discount, payment dates, freight and financing are explicit scenarios. '
            'Matching a reference-week rate does not establish a legally correct cargo-entry rate. '
            'Neither the cargo decision nor the resulting boundaries represent executable historical arbitrage.')
    }


def evaluate_week(config, reference_csv, week, discount='8', target='10', terminal='12'):
    with open(reference_csv, newline='', encoding='utf-8-sig') as f:
        matches = [r for r in csv.DictReader(f) if r['week_ending_friday'] == week]
    if len(matches) != 1:
        raise ValueError('Expected exactly one reference row for selected week')
    t = Transaction(**json.loads(Path(config).read_text(encoding='utf-8')))
    scenario, linkage = historical_sale_scenario(t, reference_csv, week, discount, terminal)
    result = evaluate_decision(scenario, target)
    return {'context_audit': audit_context(scenario, matches[0], week),
            'reference_linkage': linkage,
            'decision': result}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', default='config/integrated_transaction_example.json')
    p.add_argument('--reference', default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--week', default='2025-02-07')
    p.add_argument('--discount', default='8')
    p.add_argument('--terminal', default='12')
    p.add_argument('--required-contribution', default='10')
    p.add_argument('--output', default='data/processed/e36_context_audit.json')
    args = p.parse_args()
    output = evaluate_week(args.config, args.reference, args.week, args.discount, args.required_contribution, args.terminal)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2, default=str) + '\n', encoding='utf-8')
    print('Reference week:', args.week)
    print('Historical transaction verified:', output['context_audit']['historical_transaction_verified'])
    print('Flags:', ', '.join(output['context_audit']['flags']) or 'none')
    print('Wrote:', path)

if __name__ == '__main__':
    main()
