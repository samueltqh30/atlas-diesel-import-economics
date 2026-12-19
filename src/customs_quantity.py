"""ATLAS: auditable, scenario-only petroleum volume and duty calculations.

Engineering convention: standard volume at 15 C. This module does not determine
legal customs dutiable quantity or establish a customs temperature-correction rule.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from datetime import date


def dec(value):
    x = Decimal(str(value))
    if not x.is_finite():
        raise ValueError('Nonfinite numeric input')
    return x


@dataclass(frozen=True)
class DutyQuantity:
    quantity_method: str  # measured_standard_litres | discharged_mass_density
    quantity_source: str  # descriptive provenance
    measured_standard_litres: object = None
    discharged_mt: object = None
    density_15_kg_per_litre: object = None
    declared_dutiable_litres: object = None
    customs_entry_date: str = None
    rate_effective_date: str = None
    duty_rate_aud_per_litre: object = None


def evaluate_duty_quantity(x: DutyQuantity):
    if not x.quantity_source or not x.quantity_source.strip():
        raise ValueError('quantity_source required')
    if x.quantity_method == 'measured_standard_litres':
        if x.measured_standard_litres is None or x.discharged_mt is not None or x.density_15_kg_per_litre is not None:
            raise ValueError('Provide measured standard litres only')
        standard = dec(x.measured_standard_litres)
    elif x.quantity_method == 'discharged_mass_density':
        if x.measured_standard_litres is not None or x.discharged_mt is None or x.density_15_kg_per_litre is None:
            raise ValueError('Provide discharged mass and density only')
        mass, density = dec(x.discharged_mt), dec(x.density_15_kg_per_litre)
        if mass < 0 or density <= 0:
            raise ValueError('Invalid mass or density')
        standard = mass * Decimal(1000) / density
    else:
        raise ValueError('Unknown quantity method')
    if standard < 0:
        raise ValueError('Negative volume')
    estimated_whole = standard.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    declared = None if x.declared_dutiable_litres is None else dec(x.declared_dutiable_litres)
    if declared is not None and (declared < 0 or declared != declared.to_integral_value()):
        raise ValueError('Declared litres must be nonnegative whole litres')
    if x.customs_entry_date is not None:
        date.fromisoformat(x.customs_entry_date)
    if x.rate_effective_date is not None:
        date.fromisoformat(x.rate_effective_date)
    rate = None if x.duty_rate_aud_per_litre is None else dec(x.duty_rate_aud_per_litre)
    if rate is not None and rate < 0:
        raise ValueError('Negative duty rate')
    duty = None if rate is None or declared is None else (declared * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return {
        'standard_litres_unrounded': str(standard),
        'estimated_whole_standard_litres': str(estimated_whole),
        'declared_dutiable_litres': None if declared is None else str(declared),
        'estimated_minus_declared_litres': None if declared is None else str(estimated_whole - declared),
        'customs_duty_aud_on_declared_volume': None if duty is None else str(duty),
        'quantity_method': x.quantity_method,
        'quantity_source': x.quantity_source,
        'classification': 'ENGINEERING_ESTIMATE_NOT_CUSTOMS_ASSESSMENT' if declared is None else 'DECLARED_INPUT_NOT_LEGALLY_VERIFIED',
        'caveat': '15 C and whole-litre rounding are modelling conventions. Customs legal applicability and declared quantity require separate confirmation.'
    }
