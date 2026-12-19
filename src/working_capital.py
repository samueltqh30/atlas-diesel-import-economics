"""ATLAS D4.4D: scenario cash ledger, not a tax assessment or executable quote.

USD, dated cash events; recoverable GST is a temporary cash outflow, not expense.
Interest: simple ACT/365 on negative cash balances between event dates.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
import json
from .cargo_economics import CargoInputs, D, evaluate

@dataclass(frozen=True)
class CashEvent:
    day: int
    category: str
    amount_usd: Decimal  # inflow positive
    def __post_init__(self):
        if type(self.day) is not int or self.day < 0:
            raise ValueError('Event day must be a nonnegative integer')
        if not self.category.strip():
            raise ValueError('Event category required')
        object.__setattr__(self, 'amount_usd', D(self.amount_usd))


def ledger(events, annual_funding_rate, horizon_day=None):
    """Finance only negative balances. No compounding; cost not debited to ledger.

    Events at the same instant are netted; peak is evaluated after netting.
    horizon_day permits funding beyond the last cash movement.
    """
    rate = D(annual_funding_rate)
    if rate < 0:
        raise ValueError('Negative funding rate')
    if not events:
        raise ValueError('At least one event required')
    totals = {}
    for event in events:
        if not isinstance(event, CashEvent):
            raise TypeError('CashEvent required')
        totals[event.day] = totals.get(event.day, D(0)) + event.amount_usd
    dates = sorted(totals)
    horizon = dates[-1] if horizon_day is None else horizon_day
    if type(horizon) is not int or horizon < dates[-1]:
        raise ValueError('Horizon precedes last event')
    balance = D(0)
    peak = D(0)
    interest = D(0)
    timeline = []
    previous = dates[0]
    for day in dates:
        interest += max(-balance, D(0)) * rate * D(day - previous) / D(365)
        balance += totals[day]
        peak = max(peak, -balance)
        timeline.append({'day': day, 'net_cash_flow_usd': totals[day], 'closing_balance_usd': balance})
        previous = day
    interest += max(-balance, D(0)) * rate * D(horizon - previous) / D(365)
    return {'peak_funding_usd': peak, 'funding_cost_usd': interest,
            'closing_cash_usd': balance, 'timeline': timeline}


def evaluate_transaction(cargo: CargoInputs, *, product_payment_day: int,
                         freight_payment_day: int, customs_payment_day: int,
                         sale_receipt_day: int, annual_funding_rate,
                         import_gst_paid_usd=0, import_gst_recovery_day=None,
                         recoverable_gst_fraction=1, gst_payment_day=None,
                         other_payment_day=None, horizon_day=None):
    """Use one financing method: cash ledger. C1 simple interest must be disabled.

    GST is an externally calculated scenario input, not calculated from tax law.
    All cargo sale prices are GST-exclusive. Sales GST collections/remittances
    are excluded; they require their own tax ledger for a full liquidity model.
    """
    if cargo.annual_interest_fraction != 0 or cargo.financed_days != 0:
        raise ValueError('Set C1 annual_interest_fraction and financed_days to zero: financing double count')
    gst = D(import_gst_paid_usd)
    recoverable = D(recoverable_gst_fraction)
    if gst < 0 or not 0 <= recoverable <= 1:
        raise ValueError('Invalid GST assumptions')
    if gst > 0 and gst_payment_day is None:
        gst_payment_day = customs_payment_day
    if gst > 0 and recoverable > 0 and import_gst_recovery_day is None:
        raise ValueError('GST recovery day required when claiming recovery')
    if gst_payment_day is not None and import_gst_recovery_day is not None and import_gst_recovery_day < gst_payment_day:
        raise ValueError('Recovery cannot precede payment')
    if other_payment_day is None:
        other_payment_day = customs_payment_day
    result = evaluate(cargo)
    events = [
        CashEvent(product_payment_day, 'product', -result['product_cost_usd']),
        CashEvent(freight_payment_day, 'freight_insurance', -(result['freight_cost_usd'] + result['insurance_cost_usd'])),
        CashEvent(customs_payment_day, 'customs_duty', -result['customs_duty_cost_usd']),
        CashEvent(other_payment_day, 'port_other_fixed', -(result['port_cost_usd'] + result['other_cost_usd'] + result['fixed_voyage_cost_usd'])),
        CashEvent(sale_receipt_day, 'customer_receipt_ex_gst', result['sales_revenue_usd']),
    ]
    if gst:
        events.append(CashEvent(gst_payment_day, 'import_gst_payment', -gst))
        if recoverable:
            events.append(CashEvent(import_gst_recovery_day, 'import_gst_recovery', gst * recoverable))
    cash = ledger(events, annual_funding_rate, horizon_day)
    unrecoverable = gst * (D(1) - recoverable)
    operating = result['contribution_usd'] - unrecoverable
    adjusted = operating - cash['funding_cost_usd']
    if abs(cash['closing_cash_usd'] - operating) > D('0.0000001'):
        raise AssertionError('Cash and accrual reconciliation failed')
    return {'operating_contribution_usd': operating,
            'unrecoverable_import_gst_usd': unrecoverable,
            'funding_cost_usd': cash['funding_cost_usd'],
            'financing_adjusted_contribution_usd': adjusted,
            'peak_funding_usd': cash['peak_funding_usd'],
            'cash_ledger': cash['timeline'],
            'classification': 'HYPOTHETICAL_PARTIAL_CASH_LEDGER',
            'limitations': ['Import GST is externally supplied, not calculated.',
                            'Sales GST and its remittance timing are excluded.',
                            'Assumes all other costs paid on chosen dates and all revenue collected once.',
                            'No bank fees, credit limits, collateral, hedging or tax credits other than specified GST recovery.']}


def main():
    from .cargo_economics import CargoInputs
    c = CargoInputs(loaded_mt=D('35000'), fob_usd_per_loaded_mt=D('700'),
                    sale_usd_per_delivered_mt=D('745'), freight_usd_per_loaded_mt=D('20'),
                    insurance_usd_per_loaded_mt=D('1.5'), port_usd_per_delivered_mt=D('4'),
                    other_usd_per_loaded_mt=D('3'), fixed_voyage_usd=D('50000'),
                    loss_fraction=D('0.0015'), customs_duty_usd=D('1000000'))
    output = evaluate_transaction(c, product_payment_day=0, freight_payment_day=3,
                                  customs_payment_day=14, sale_receipt_day=40,
                                  annual_funding_rate=D('0.06'),
                                  import_gst_paid_usd=D('2000000'),
                                  gst_payment_day=14, import_gst_recovery_day=55)
    path = Path('data/processed/d44d_cashflow_example.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, default=str, indent=2), encoding='utf-8')
    print('HYPOTHETICAL PARTIAL CASH LEDGER')
    for key in ('operating_contribution_usd','peak_funding_usd','funding_cost_usd','financing_adjusted_contribution_usd'):
        print(f'{key}: {output[key]:,.2f}')
    print(f'Wrote {path}')

if __name__ == '__main__':
    main()
