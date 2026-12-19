"""ATLAS Stage C1: hypothetical FOB-to-delivered cargo contribution (USD).

Not a customs, tax, Incoterms, or executable-trade pricing engine.
All monetary rates are USD; per-tonne charges are explicitly labelled.
"""
from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


def D(value):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid decimal: {value!r}") from exc
    if not d.is_finite():
        raise ValueError("Inputs must be finite")
    return d


@dataclass(frozen=True)
class CargoInputs:
    loaded_mt: Decimal
    fob_usd_per_loaded_mt: Decimal
    sale_usd_per_delivered_mt: Decimal
    freight_usd_per_loaded_mt: Decimal
    insurance_usd_per_loaded_mt: Decimal = Decimal('0')
    port_usd_per_delivered_mt: Decimal = Decimal('0')
    other_usd_per_loaded_mt: Decimal = Decimal('0')
    fixed_voyage_usd: Decimal = Decimal('0')
    loss_fraction: Decimal = Decimal('0')
    annual_interest_fraction: Decimal = Decimal('0')
    financed_days: int = 0
    customs_duty_usd: Decimal = Decimal('0')  # explicit, separate from sale revenue

    def __post_init__(self):
        for key, value in vars(self).items():
            if key == 'financed_days':
                if type(value) is not int or value < 0:
                    raise ValueError('financed_days must be a nonnegative integer')
                continue
            v = D(value)
            object.__setattr__(self, key, v)
            if v < 0:
                raise ValueError(f'{key} must not be negative')
        if self.loaded_mt <= 0:
            raise ValueError('loaded_mt must be positive')
        if self.loss_fraction >= 1:
            raise ValueError('loss_fraction must be below 1')


def evaluate(c: CargoInputs) -> dict:
    """Interest is simple ACT/365 on product acquisition only; explicit assumption."""
    delivered = c.loaded_mt * (1 - c.loss_fraction)
    product = c.loaded_mt * c.fob_usd_per_loaded_mt
    freight = c.loaded_mt * c.freight_usd_per_loaded_mt
    insurance = c.loaded_mt * c.insurance_usd_per_loaded_mt
    port = delivered * c.port_usd_per_delivered_mt
    other = c.loaded_mt * c.other_usd_per_loaded_mt
    finance = product * c.annual_interest_fraction * D(c.financed_days) / D(365)
    total = product + freight + insurance + port + other + c.fixed_voyage_usd + finance + c.customs_duty_usd
    revenue = delivered * c.sale_usd_per_delivered_mt
    contribution = revenue - total
    return {
        'loaded_mt': c.loaded_mt,
        'delivered_mt': delivered,
        'product_cost_usd': product,
        'freight_cost_usd': freight,
        'insurance_cost_usd': insurance,
        'port_cost_usd': port,
        'other_cost_usd': other,
        'fixed_voyage_cost_usd': c.fixed_voyage_usd,
        'financing_cost_usd': finance,
        'customs_duty_cost_usd': c.customs_duty_usd,
        'total_cost_usd': total,
        'sales_revenue_usd': revenue,
        'contribution_usd': contribution,
        'contribution_usd_per_loaded_mt': contribution / c.loaded_mt,
        'break_even_sale_usd_per_delivered_mt': total / delivered,
    }


def main():
    # ALL inputs below are hypothetical, not market observations.
    c = CargoInputs(
        loaded_mt=D('35000'), fob_usd_per_loaded_mt=D('700'),
        sale_usd_per_delivered_mt=D('745'),
        freight_usd_per_loaded_mt=D('20'),
        insurance_usd_per_loaded_mt=D('1.5'),
        port_usd_per_delivered_mt=D('4'),
        other_usd_per_loaded_mt=D('3'),
        fixed_voyage_usd=D('50000'),
        loss_fraction=D('0.0015'),
        annual_interest_fraction=D('0.06'), financed_days=30,
    )
    result = evaluate(c)
    out = Path('data/processed/cargo_scenario_example.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        'scenario_type': 'HYPOTHETICAL',
        'assumptions': {k: str(v) for k, v in asdict(c).items()},
        'results': {k: str(v) for k, v in result.items()},
        'scope_notes': [
            'FOB purchase and separate freight; delivered sale price is hypothetical.',
            'Illustrative scenario sets customs duty to zero; excludes GST, quality adjustments, FX, hedging, demurrage and timing/basis risk.',
            'Financing is simple ACT/365 interest on product purchase only.',
            'No executable sale price is implied by Sydney terminal gate prices.',
        ],
    }, indent=2), encoding='utf-8')
    print('HYPOTHETICAL cargo scenario')
    print(f"Delivered: {result['delivered_mt']:,.2f} MT")
    print(f"Contribution: USD {result['contribution_usd']:,.2f}")
    print(f"Break-even sale: USD {result['break_even_sale_usd_per_delivered_mt']:,.2f}/delivered MT")
    print(f'Wrote {out}')


if __name__ == '__main__':
    main()
