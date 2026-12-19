"""ATLAS D4.4E: one scenario input -> volume, duty, cargo, partial cash ledger.
Not a customs assessment, GST advice, or executable quote.
"""
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import json
from .cargo_economics import CargoInputs, D, evaluate
from .customs_quantity import DutyQuantity, evaluate_duty_quantity
from .working_capital import evaluate_transaction

@dataclass(frozen=True)
class Transaction:
    loaded_mt: str = '35000'
    loss_fraction: str = '0.0015'
    density_15_kg_per_litre: str = '0.835'
    fob_usd_per_loaded_mt: str = '700'
    sale_usd_per_delivered_mt: str = '745'
    freight_usd_per_loaded_mt: str = '20'
    insurance_usd_per_loaded_mt: str = '1.5'
    port_usd_per_delivered_mt: str = '4'
    other_usd_per_loaded_mt: str = '3'
    fixed_voyage_usd: str = '50000'
    customs_rate_aud_per_litre: str = '0.508'
    audusd_usd_per_aud: str = '0.66'
    customs_entry_date: str = '2025-02-11'
    customs_rate_effective_date: str = '2025-02-03'
    declared_dutiable_litres: str | None = None
    quantity_source: str = 'HYPOTHETICAL_DISCHARGED_MASS'
    import_gst_usd: str = '0'
    recoverable_gst_fraction: str = '1'
    product_payment_day: int = 0
    freight_payment_day: int = 3
    customs_payment_day: int = 14
    sale_receipt_day: int = 40
    gst_payment_day: int = 14
    gst_recovery_day: int = 55
    funding_rate: str = '0.06'


def evaluate_integrated(t: Transaction):
    if date.fromisoformat(t.customs_rate_effective_date) > date.fromisoformat(t.customs_entry_date):
        raise ValueError('Rate effective date cannot follow customs entry date')
    if not (D(t.audusd_usd_per_aud) > 0):
        raise ValueError('AUDUSD must be positive USD per AUD')
    loaded, loss = D(t.loaded_mt), D(t.loss_fraction)
    if loaded <= 0 or not 0 <= loss < 1:
        raise ValueError('Invalid loaded quantity or loss')
    discharged = loaded * (1-loss)
    measured = evaluate_duty_quantity(DutyQuantity(
        quantity_method='discharged_mass_density', quantity_source=t.quantity_source,
        discharged_mt=discharged, density_15_kg_per_litre=t.density_15_kg_per_litre))
    estimated = D(measured['estimated_whole_standard_litres'])
    declared = estimated if t.declared_dutiable_litres is None else D(t.declared_dutiable_litres)
    if declared < 0 or declared != declared.to_integral_value():
        raise ValueError('Declared duty volume must be whole nonnegative litres')
    quantity = evaluate_duty_quantity(DutyQuantity(
        quantity_method='discharged_mass_density', quantity_source=t.quantity_source,
        discharged_mt=discharged, density_15_kg_per_litre=t.density_15_kg_per_litre,
        declared_dutiable_litres=declared, customs_entry_date=t.customs_entry_date,
        rate_effective_date=t.customs_rate_effective_date,
        duty_rate_aud_per_litre=t.customs_rate_aud_per_litre))
    duty_aud = D(quantity['customs_duty_aud_on_declared_volume'])
    duty_usd = (duty_aud * D(t.audusd_usd_per_aud)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    cargo = CargoInputs(
        loaded_mt=loaded, loss_fraction=loss,
        fob_usd_per_loaded_mt=D(t.fob_usd_per_loaded_mt),
        sale_usd_per_delivered_mt=D(t.sale_usd_per_delivered_mt),
        freight_usd_per_loaded_mt=D(t.freight_usd_per_loaded_mt),
        insurance_usd_per_loaded_mt=D(t.insurance_usd_per_loaded_mt),
        port_usd_per_delivered_mt=D(t.port_usd_per_delivered_mt),
        other_usd_per_loaded_mt=D(t.other_usd_per_loaded_mt),
        fixed_voyage_usd=D(t.fixed_voyage_usd), customs_duty_usd=duty_usd,
        annual_interest_fraction=D(0), financed_days=0)
    operating = evaluate(cargo)
    gst = D(t.import_gst_usd)
    cash = evaluate_transaction(cargo,
        product_payment_day=t.product_payment_day, freight_payment_day=t.freight_payment_day,
        customs_payment_day=t.customs_payment_day, sale_receipt_day=t.sale_receipt_day,
        annual_funding_rate=t.funding_rate, import_gst_paid_usd=gst,
        gst_payment_day=t.gst_payment_day if gst else None,
        import_gst_recovery_day=t.gst_recovery_day if gst and D(t.recoverable_gst_fraction)>0 else None,
        recoverable_gst_fraction=t.recoverable_gst_fraction)
    if abs(operating['contribution_usd'] - cash['operating_contribution_usd'] - cash['unrecoverable_import_gst_usd']) > D('0.000001'):
        raise AssertionError('Operating and cash accounting do not reconcile')
    warnings = []
    floor = (loaded * D(t.fob_usd_per_loaded_mt) + duty_usd) / discharged
    if D(t.sale_usd_per_delivered_mt) < floor:
        warnings.append('PRICING_BASIS_WARNING: sale price %s USD/delivered MT is below FOB plus duty (%s). ATLAS sale prices are duty-paid '
                        '(TGP-linked, gross of duty); a duty-exclusive or legacy placeholder price will show a large false loss. '
                        'Use --week to derive the sale price from the reference week.' % (t.sale_usd_per_delivered_mt, floor.quantize(Decimal('0.01'))))
    return {
        'warnings': warnings,
        'classification':'HYPOTHETICAL_PARTIAL_TRANSACTION_NOT_EXECUTABLE',
        'inputs':asdict(t), 'quantity':quantity,
        'duty':{'duty_aud':str(duty_aud),'audusd_usd_per_aud':str(D(t.audusd_usd_per_aud)),
                'duty_usd':str(duty_usd),'rate_selection':'EXPLICIT_SCENARIO_NOT_LEGAL_DETERMINATION'},
        'cargo':{k:str(v) for k,v in operating.items()},
        'cash':{k:([{kk:str(vv) for kk,vv in r.items()} for r in v] if k == 'cash_ledger' else str(v) if isinstance(v,Decimal) else v) for k,v in cash.items()},
        'limitations':['Duty rate supplied by user, not automatically legally determined from entry date.',
            'Estimated volume from discharged mass and assumed density is not an ABF assessment.',
            'GST amount externally assumed; no Australian import GST valuation or domestic sales GST ledger.',
            'No cash borrowing limits, hedge collateral, sales tax settlements or executable contracts.']}


def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--config',default='config/integrated_transaction_example.json')
    p.add_argument('--output',default='data/processed/d44e_integrated_transaction.json')
    p.add_argument('--week',default='2025-02-07',help='reference Friday supplying sale price (TGP-linked), FX and duty; use "none" for the raw config')
    p.add_argument('--entry-lag-days',type=int,default=4)
    p.add_argument('--reference-csv',default='data/processed/d2_duty_annotated_reference.csv')
    a=p.parse_args()
    t=Transaction(**json.loads(Path(a.config).read_text(encoding='utf-8')))
    if a.week.lower()!='none':
        from dataclasses import replace
        from datetime import date, timedelta
        from .cargo_decision import historical_sale_scenario
        t=replace(t,customs_entry_date=(date.fromisoformat(a.week)+timedelta(days=a.entry_lag_days)).isoformat())
        t,_meta=historical_sale_scenario(t,a.reference_csv,a.week)
    result=evaluate_integrated(t)
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('D4.4E HYPOTHETICAL TRANSACTION')
    for name in ('operating_contribution_usd','peak_funding_usd','funding_cost_usd','financing_adjusted_contribution_usd'):
        print(name, result['cash'][name])
    for w in result['warnings']: print(w)
    print('Wrote',out)

if __name__=='__main__':
    main()
