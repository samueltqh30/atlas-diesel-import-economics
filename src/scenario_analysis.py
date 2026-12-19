"""ATLAS Stage C2: deterministic cargo sensitivities and stress tests.

All scenarios are HYPOTHETICAL. This is not a probability or VaR model.
Run from the ATLAS project root: python -m src.scenario_analysis
"""
from dataclasses import asdict, replace
from decimal import Decimal
import csv
import json
from pathlib import Path
from src.cargo_economics import CargoInputs, D, evaluate


def base_case():
    return CargoInputs(
        loaded_mt=D('35000'), fob_usd_per_loaded_mt=D('700'),
        sale_usd_per_delivered_mt=D('745'), freight_usd_per_loaded_mt=D('20'),
        insurance_usd_per_loaded_mt=D('1.5'), port_usd_per_delivered_mt=D('4'),
        other_usd_per_loaded_mt=D('3'), fixed_voyage_usd=D('50000'),
        loss_fraction=D('0.0015'), annual_interest_fraction=D('0.06'),
        financed_days=30,
    )


def break_even_freight(c):
    """Maximum freight USD/loaded MT at zero contribution; can be negative."""
    no_freight = evaluate(replace(c, freight_usd_per_loaded_mt=D('0')))
    return no_freight['contribution_usd'] / c.loaded_mt


def price_exposure(c):
    """USD contribution change for +1 USD/MT, holding other inputs constant."""
    return {
        'sale_plus_1_usd_per_delivered_mt': evaluate(c)['delivered_mt'],
        'fob_plus_1_usd_per_loaded_mt': -c.loaded_mt * (
            1 + c.annual_interest_fraction * D(c.financed_days) / D(365)
        ),
        'freight_plus_1_usd_per_loaded_mt': -c.loaded_mt,
    }


def make_scenarios(c):
    """Explicit deterministic shocks, not calibrated historical quantiles."""
    return [
        ('base', c),
        ('sale_minus_10', replace(c, sale_usd_per_delivered_mt=c.sale_usd_per_delivered_mt-D('10'))),
        ('fob_plus_10', replace(c, fob_usd_per_loaded_mt=c.fob_usd_per_loaded_mt+D('10'))),
        ('freight_plus_10', replace(c, freight_usd_per_loaded_mt=c.freight_usd_per_loaded_mt+D('10'))),
        ('delay_plus_10_days', replace(c, financed_days=c.financed_days+10)),
        ('loss_plus_0_10pct_point', replace(c, loss_fraction=c.loss_fraction+D('0.001'))),
        ('combined_downside', replace(
            c, sale_usd_per_delivered_mt=c.sale_usd_per_delivered_mt-D('15'),
            fob_usd_per_loaded_mt=c.fob_usd_per_loaded_mt+D('10'),
            freight_usd_per_loaded_mt=c.freight_usd_per_loaded_mt+D('10'),
            financed_days=c.financed_days+10,
            loss_fraction=c.loss_fraction+D('0.001'),
        )),
    ]


def analyze(c):
    base = evaluate(c)
    rows = []
    for name, case in make_scenarios(c):
        result = evaluate(case)
        rows.append({
            'scenario': name,
            'contribution_usd': result['contribution_usd'],
            'change_from_base_usd': result['contribution_usd'] - base['contribution_usd'],
            'break_even_sale_usd_per_delivered_mt': result['break_even_sale_usd_per_delivered_mt'],
            'delivered_mt': result['delivered_mt'],
            'assumptions': {k: str(v) for k, v in asdict(case).items()},
        })
    return {
        'base': base,
        'break_even_freight_usd_per_loaded_mt': break_even_freight(c),
        'price_exposure_usd_per_1_usd_per_mt': price_exposure(c),
        'scenarios': rows,
    }


def main():
    report = analyze(base_case())
    out = Path('data/processed')
    out.mkdir(parents=True, exist_ok=True)
    with (out/'cargo_sensitivity.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=[
            'scenario', 'contribution_usd', 'change_from_base_usd',
            'break_even_sale_usd_per_delivered_mt', 'delivered_mt'
        ])
        writer.writeheader()
        for row in report['scenarios']:
            writer.writerow({key: str(row[key]) for key in writer.fieldnames})
    (out/'cargo_risk_report.json').write_text(json.dumps({
        'classification': 'HYPOTHETICAL_DETERMINISTIC_SCENARIOS',
        'limitations': [
            'No historical probabilities, correlation estimates, VaR, or hedge P&L.',
            'Purchase and sale price shocks are independently specified and may be unrealistic together.',
            'No tax, FX, demurrage, quality premium, contract execution or basis risk modelling.',
            'Financing applies simple ACT/365 interest to product acquisition only.',
            'Break-even freight assumes other costs and sale terms stay fixed.',
        ],
        'base_assumptions': {k: str(v) for k, v in asdict(base_case()).items()},
        'break_even_freight_usd_per_loaded_mt': str(report['break_even_freight_usd_per_loaded_mt']),
        'price_exposure_usd_per_1_usd_per_mt': {k: str(v) for k, v in report['price_exposure_usd_per_1_usd_per_mt'].items()},
        'scenarios': [{k: (str(v) if isinstance(v, Decimal) else v) for k, v in row.items()} for row in report['scenarios']],
    }, indent=2), encoding='utf-8')
    print('HYPOTHETICAL Stage C2 risk analysis')
    print(f"Base contribution: USD {report['base']['contribution_usd']:,.2f}")
    print(f"Break-even freight: USD {report['break_even_freight_usd_per_loaded_mt']:,.2f}/loaded MT")
    for row in report['scenarios']:
        print(f"{row['scenario']}: USD {row['contribution_usd']:,.2f} (delta {row['change_from_base_usd']:,.2f})")
    print('Wrote data/processed/cargo_sensitivity.csv and cargo_risk_report.json')


if __name__ == '__main__':
    main()
