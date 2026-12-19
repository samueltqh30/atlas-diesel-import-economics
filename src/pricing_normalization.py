"""ATLAS C4: unit, FX, and tax-basis normalization for MARKET REFERENCES.

Does not calculate statutory tax liabilities or executable cargo revenues.
FX quote is USD per 1 AUD. Density is kg/L at a stated reference temperature.
"""
from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json


def dec(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f'Invalid numeric input: {value!r}') from exc
    if not result.is_finite():
        raise ValueError('All numbers must be finite')
    return result


def positive(value, name):
    value = dec(value)
    if value <= 0:
        raise ValueError(f'{name} must be positive')
    return value


@dataclass(frozen=True)
class ReferenceInputs:
    tgp_aud_cents_per_litre: Decimal
    density_kg_per_litre: Decimal
    audusd_usd_per_aud: Decimal
    gst_fraction: Decimal
    excise_aud_cents_per_litre: Decimal
    tgp_date: str
    fx_date: str
    excise_effective_date: str
    density_reference_temperature_c: Decimal = Decimal('15')

    def __post_init__(self):
        from datetime import date
        for name in ('tgp_date', 'fx_date', 'excise_effective_date'):
            date.fromisoformat(getattr(self, name))
        for name in ('density_kg_per_litre', 'audusd_usd_per_aud'):
            object.__setattr__(self, name, positive(getattr(self, name), name))
        for name in ('tgp_aud_cents_per_litre', 'gst_fraction', 'excise_aud_cents_per_litre', 'density_reference_temperature_c'):
            value = dec(getattr(self, name))
            if value < 0:
                raise ValueError(f'{name} must be nonnegative')
            object.__setattr__(self, name, value)
        if self.gst_fraction >= 1:
            raise ValueError('GST fraction must be below one')


def normalize_reference(x: ReferenceInputs) -> dict:
    """GST stripping assumes TGP is fully GST-inclusive; excise subtraction is illustrative.

    Excise is a separate statutory component, not a merchant cost deduction by default.
    """
    aud_per_litre_gross = x.tgp_aud_cents_per_litre / Decimal('100')
    aud_per_litre_ex_gst = aud_per_litre_gross / (1 + x.gst_fraction)
    litres_per_mt = Decimal('1000') / x.density_kg_per_litre
    aud_per_mt_ex_gst = aud_per_litre_ex_gst * litres_per_mt
    usd_per_mt_ex_gst = aud_per_mt_ex_gst * x.audusd_usd_per_aud
    excise_aud_per_litre = x.excise_aud_cents_per_litre / Decimal('100')
    indicative_pre_excise_aud_per_litre = aud_per_litre_ex_gst - excise_aud_per_litre
    return {
        'tgp_aud_per_litre_gst_inclusive': aud_per_litre_gross,
        'tgp_aud_per_litre_ex_gst': aud_per_litre_ex_gst,
        'litres_per_mt_at_assumed_density': litres_per_mt,
        'tgp_aud_per_mt_ex_gst': aud_per_mt_ex_gst,
        'tgp_usd_per_mt_ex_gst': usd_per_mt_ex_gst,
        'excise_aud_per_litre_scenario': excise_aud_per_litre,
        'tgp_less_excise_aud_per_litre_illustrative': indicative_pre_excise_aud_per_litre,
        'reference_only': True,
        'comparability_warning': 'TGP is NOT an executable cargo sales price; taxes and commercial basis require separate verification.',
    }


def check_basis(purchase_basis: str, freight_separately_charged: bool, sale_basis: str):
    """Conservative safeguards; not a full Incoterms 2020 compliance engine."""
    allowed = {'FOB', 'CFR', 'CIF'}
    if purchase_basis not in allowed or sale_basis not in allowed:
        raise ValueError('Basis must be FOB, CFR or CIF for this limited check')
    if purchase_basis in {'CFR', 'CIF'} and freight_separately_charged:
        raise ValueError('Potential double-count: purchase basis includes main carriage')
    return {'status': 'BASIS_REVIEW_REQUIRED', 'purchase_basis': purchase_basis,
            'sale_basis': sale_basis, 'warning': 'Review actual contracts, risk transfer and cost responsibilities.'}


def main():
    # All values below are illustrative inputs, NOT historical AIP, FX or statutory observations.
    x = ReferenceInputs('220', '0.835', '0.66', '0.10', '50',
                        '2026-12-04', '2026-12-04', '2026-12-04')
    result = normalize_reference(x)
    path = Path('data/processed/c4_reference_example.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'classification': 'HYPOTHETICAL_REFERENCE_ONLY',
                                'inputs': {k: str(v) for k, v in asdict(x).items()},
                                'outputs': {k: str(v) for k, v in result.items()}}, indent=2), encoding='utf-8')
    print('ATLAS C4: HYPOTHETICAL_REFERENCE_ONLY')
    print(f"GST-exclusive TGP: AUD {result['tgp_aud_per_litre_ex_gst']:.4f}/L")
    print(f"USD per MT reference: {result['tgp_usd_per_mt_ex_gst']:.2f}")
    print(f'Wrote {path}')

if __name__ == '__main__':
    main()
