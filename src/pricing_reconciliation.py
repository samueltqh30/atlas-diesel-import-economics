"""ATLAS D4.4F: align a dated AIP wholesale reference with a scenario cargo.

Reference price is NOT a firm sale offer. Customs rate is an independently
specified transaction assumption; it is never inferred from the TGP week.
"""
import argparse
import csv
import json
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path
from .cargo_economics import D
from .integrated_transaction import Transaction, evaluate_integrated


@dataclass(frozen=True)
class PricingBridge:
    reference_week: str
    wholesale_discount_usd_per_delivered_mt: str = '8'
    terminal_cost_usd_per_delivered_mt: str = '12'
    sale_basis: str = 'HYPOTHETICAL_EX_TERMINAL_TGP_LINKED'


def load_reference(path, week):
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = [r for r in csv.DictReader(f) if r['week_ending_friday'] == week]
    if len(rows) != 1:
        raise ValueError('Exactly one historical reference week required')
    row = rows[0]
    if row.get('fx_status') != 'MATCHED' or row.get('data_quality_status') != 'OK':
        raise ValueError('Reference week lacks verified quality or FX match')
    return row


def tgp_to_usd_per_mt(price_aud_per_litre, fx_usd_per_aud, density_kg_per_litre):
    """Unit conversion only: AUD/L at 15 C -> USD/MT. Single definition shared with the dashboard service."""
    return D(price_aud_per_litre) * D(1000) * D(fx_usd_per_aud) / D(density_kg_per_litre)


def prepare_reference_transaction(row, t: Transaction, b: PricingBridge):
    """Single pricing bridge shared by D4.4F, E3.5 and E3.6.

    Reference-week FX is used for the TGP conversion only. Transaction customs
    FX remains independent unless explicitly overridden by the caller.
    """
    if row['week_ending_friday'] != b.reference_week:
        raise ValueError('Reference date mismatch')
    if b.sale_basis != 'HYPOTHETICAL_EX_TERMINAL_TGP_LINKED':
        raise ValueError('Unsupported sale basis')
    if row.get('fx_status') != 'MATCHED' or row.get('data_quality_status') != 'OK':
        raise ValueError('Historical reference failed data quality checks')
    discount = D(b.wholesale_discount_usd_per_delivered_mt)
    terminal = D(b.terminal_cost_usd_per_delivered_mt)
    if discount < 0 or terminal < 0:
        raise ValueError('Costs and discount must be nonnegative')
    fx = D(row['audusd_usd_per_aud'])
    rho = D(t.density_15_kg_per_litre)
    price = D(row['tgp_aud_per_litre_ex_gst_reference'])
    if fx <= 0 or rho <= 0 or price <= 0:
        raise ValueError('Invalid reference price, FX or density')
    tgp_usd_mt = tgp_to_usd_per_mt(price, fx, rho)
    if rho == D('0.835') and abs(tgp_usd_mt - D(row['tgp_usd_per_mt_ex_gst_reference'])) > D('0.01'):
        raise ValueError('Source TGP conversion does not reconcile')
    sale = tgp_usd_mt - discount
    if sale <= 0:
        raise ValueError('Discount exceeds TGP reference')
    adjusted = replace(t, sale_usd_per_delivered_mt=str(sale),
                       port_usd_per_delivered_mt=str(D(t.port_usd_per_delivered_mt) + terminal))
    return adjusted, {'reference_fx_usd_per_aud':str(fx),
                      'reference_tgp_ex_gst_usd_per_delivered_mt':str(tgp_usd_mt),
                      'wholesale_discount_usd_per_delivered_mt':str(discount),
                      'scenario_sale_ex_gst_usd_per_delivered_mt':str(sale),
                      'terminal_cost_usd_per_delivered_mt':str(terminal),
                      'combined_port_terminal_cost_usd_per_delivered_mt':adjusted.port_usd_per_delivered_mt}


def reconcile(row, t: Transaction, b: PricingBridge):
    transaction, bridge = prepare_reference_transaction(row, t, b)
    result = evaluate_integrated(transaction)
    return {
        'classification': 'HYPOTHETICAL_TGP_LINKED_NOT_EXECUTABLE',
        'reference_week': b.reference_week,
        **bridge,
        'transaction_customs_rate_aud_per_litre': t.customs_rate_aud_per_litre,
        'transaction_customs_entry_date': t.customs_entry_date,
        'historical_reference_duty_aud_per_litre': row.get('duty_aud_per_litre'),
        'transaction': result,
        'limitations': [
            'AIP TGP is a GST-inclusive wholesale benchmark, not a cargo sale contract.',
            'Wholesale discount and terminal fees are illustrative and not calibrated to actual contracts.',
            'Historical FX is used for a hypothetical transaction, not an executable FX quote.',
            'Historical reference week is not asserted to coincide with cargo arrival or sale.',
            'Customs rate and entry date are explicit transaction assumptions, not inferred from reference week.',
            'Import GST amount is externally assumed; sales GST and full tax settlement are excluded.',
            'Cash funding uses ledger method; C1 acquisition financing must remain disabled.',
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--config', default='config/integrated_transaction_example.json')
    p.add_argument('--week', default='2025-02-07')
    p.add_argument('--discount', default='8')
    p.add_argument('--terminal', default='12')
    p.add_argument('--output', default='data/processed/d44f_pricing_reconciliation.json')
    a = p.parse_args()
    t = Transaction(**json.loads(Path(a.config).read_text(encoding='utf-8')))
    b = PricingBridge(a.week, a.discount, a.terminal)
    result = reconcile(load_reference(a.input, a.week), t, b)
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('REFERENCE_ONLY / HYPOTHETICAL TRANSACTION')
    print('Sale ex GST USD/MT:', result['scenario_sale_ex_gst_usd_per_delivered_mt'])
    print('Operating contribution USD:', result['transaction']['cash']['operating_contribution_usd'])
    print('Peak funding USD:', result['transaction']['cash']['peak_funding_usd'])
    print('Financing adjusted USD:', result['transaction']['cash']['financing_adjusted_contribution_usd'])
    print('Wrote', out)


if __name__ == '__main__':
    main()
