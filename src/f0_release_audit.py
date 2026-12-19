"""F0 audit: cross-module reconciliation and explicit publication blockers.

This is a research integrity gate, not a tax, legal, or executable trading model.
"""
import argparse
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from .cargo_decision import historical_sale_scenario, evaluate_decision
from .pricing_reconciliation import PricingBridge, reconcile, load_reference
from .integrated_transaction import Transaction
from .diesel_duty import lookup
from .time_aware import load_history, select_reference
from datetime import date


def audit(config, reference, week='2025-02-07', discount='8', terminal='12'):
    t = Transaction(**json.loads(Path(config).read_text(encoding='utf-8')))
    row = load_reference(reference, week)
    linked, meta = historical_sale_scenario(t, reference, week, discount, terminal)
    direct = reconcile(row, replace(t,
        audusd_usd_per_aud=linked.audusd_usd_per_aud,
        customs_rate_aud_per_litre=linked.customs_rate_aud_per_litre,
        customs_rate_effective_date=linked.customs_rate_effective_date),
        PricingBridge(week, discount, terminal))
    decision = evaluate_decision(linked)
    d1 = Decimal(direct['transaction']['cash']['financing_adjusted_contribution_usd'])
    d2 = Decimal(decision['base_financing_adjusted_contribution_usd'])
    if abs(d1-d2) > Decimal('0.01'):
        raise AssertionError('D4.4F/E3.5 economic reconciliation FAILED')
    if Decimal(linked.port_usd_per_delivered_mt) != Decimal(t.port_usd_per_delivered_mt) + Decimal(terminal):
        raise AssertionError('Terminal cost missing or double-counted')
    selected = select_reference(load_history(reference),date.fromisoformat(week),14,7)
    if selected['week_ending_friday'] >= week:
        raise AssertionError('Unsafe same-day information use')
    blockers = [
        'NO_HISTORICAL_TC7_QUOTES',
        'WHOLESALE_DISCOUNT_AND_TERMINAL_COST_NOT_CONTRACT_CALIBRATED',
        'IMPORT_GST_ZERO_IS_SCENARIO_EXCLUSION_NOT_TAX_EXEMPTION',
        'SALES_GST_LEDGER_AND_DEFERRED_GST_ELIGIBILITY_NOT_MODELLED',
        'CUSTOMS_FX_IS_REFERENCE_WEEK_PROXY_NOT_SETTLEMENT_RATE',
        'MARKET_REFERENCE_PUBLICATION_DATES_NOT_INDEPENDENTLY_VERIFIED',
        'NO_EXECUTABLE_SINGAPORE_FOB_PURCHASE_QUOTE',
        'NO_BANK_FACILITY_OR_HEDGE_COLLATERAL_TERMS',
    ]
    return {'classification':'F0_CONDITIONAL_MODEL_VALIDATED_NOT_EXECUTABLE',
            'cross_module_reconciliation':'PASS',
            'financing_adjusted_contribution_usd':str(d2),
            'max_fob_usd_per_loaded_mt':decision['max_fob_usd_per_loaded_mt'],
            'max_freight_usd_per_loaded_mt':decision['max_freight_usd_per_loaded_mt'],
            'min_sale_usd_per_delivered_mt':decision['min_sale_usd_per_delivered_mt'],
            'partial_peak_funding_usd':decision['base_peak_funding_usd'],
            'reference_week':week,
            'decision_time_reference_conservative_7d_lag':selected['week_ending_friday'],
            'transaction_fx_proxy_usd_per_aud':linked.audusd_usd_per_aud,
            'transaction_customs_rate_aud_per_litre':linked.customs_rate_aud_per_litre,
            'total_port_and_terminal_usd_per_delivered_mt':linked.port_usd_per_delivered_mt,
            'gst_paid_scenario_usd':linked.import_gst_usd,
            'publication_blockers':blockers,
            'publication_approved':False,
            'notes':['No historical profitability is inferred.',
                     'GST-zero results omit possible import GST financing; peak funding is incomplete.',
                     'This model is suitable for conditional decision-boundary research with explicit assumptions.']}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--config',default='config/integrated_transaction_example.json')
    p.add_argument('--reference',default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--week',default='2025-02-07')
    p.add_argument('--output',default='data/processed/f0_release_audit.json')
    a=p.parse_args()
    result=audit(a.config,a.reference,a.week)
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'reconciliation':result['cross_module_reconciliation'],
                      'publication_approved':result['publication_approved'],
                      'blocker_count':len(result['publication_blockers'])},indent=2))
    print('Wrote',out)
if __name__=='__main__':main()
