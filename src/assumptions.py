"""ATLAS C3: auditable scenario assumptions and non-executable market references."""
from dataclasses import fields
from datetime import date
from decimal import Decimal
from pathlib import Path
import csv
import json
from src.cargo_economics import CargoInputs, D, evaluate

# Original C3 fields must remain explicit, regardless of later CargoInputs additions.
FIELDS = {
    'loaded_mt', 'fob_usd_per_loaded_mt', 'sale_usd_per_delivered_mt',
    'freight_usd_per_loaded_mt', 'insurance_usd_per_loaded_mt',
    'port_usd_per_delivered_mt', 'other_usd_per_loaded_mt',
    'fixed_voyage_usd', 'loss_fraction', 'annual_interest_fraction',
    'financed_days',
}
ALLOWED_KINDS = {'HYPOTHETICAL', 'OBSERVED', 'CONTRACTUAL'}




def validate_register(rows):
    # All fields currently defined in CargoInputs
    all_fields = {f.name for f in fields(CargoInputs)}

    # New D4.1 fields are optional for legacy scenarios
    optional_fields = {
        'customs_duty_usd',
    }

    # Original C3 fields remain mandatory
    required_fields = FIELDS

    provided_fields = [r['field'] for r in rows]
    provided_set = set(provided_fields)

    if len(provided_fields) != len(provided_set):
        raise ValueError('Duplicate assumption fields')

    unknown = provided_set - all_fields
    if unknown:
        raise ValueError(
            f"Unknown CargoInputs fields: {sorted(unknown)}"
        )

    missing = required_fields - provided_set
    if missing:
        raise ValueError(
            f"Missing required fields: {sorted(missing)}"
        )

    for r in rows:
        if r['kind'] not in ALLOWED_KINDS:
            raise ValueError('Unknown input kind')

        if not r['unit'] or not r['source'] or not r['basis']:
            raise ValueError(
                'Each field needs unit, source and basis'
            )

        if r['kind'] != 'HYPOTHETICAL':
            if not r.get('as_of') or not r.get('source_url'):
                raise ValueError(
                    'Observed/contractual inputs need '
                    'as_of and source_url'
                )

        if r.get('as_of'):
            date.fromisoformat(r['as_of'])

    return True




def cargo_from_register(rows):
    validate_register(rows)
    values = {r['field']: r['value'] for r in rows}
    values['financed_days'] = int(values['financed_days'])
    return CargoInputs(**values)


def reference_from_tgp_csv(csv_path, target_date):
    """Read weekly Sydney TGP for context only; never a cargo sale quotation."""
    with open(csv_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        return {'columns': columns, 'status': 'REFERENCE_ONLY',
                'warning': 'AIP Sydney TGP is a tax-inclusive wholesale reference, not an executable cargo bid.',
                'target_date': target_date}


def run(register_path, output_path):
    rows = json.loads(Path(register_path).read_text(encoding='utf-8'))
    cargo = cargo_from_register(rows)
    results = evaluate(cargo)
    output = {
        'model': 'ATLAS-C3', 'classification': 'SCENARIO_NOT_EXECUTABLE',
        'all_inputs_hypothetical': all(r['kind'] == 'HYPOTHETICAL' for r in rows),
        'inputs': rows,
        'results': {k: str(v) for k, v in results.items()},
        'warnings': [
            'Sydney TGP must not be used as an executable delivered cargo sales price.',
            'Taxes, GST/excise, FX, contractual Incoterms and hedging remain outside C1 economics.',
            'Do not interpret scenario contribution as historical or executable P&L.'
        ]
    }
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2), encoding='utf-8')
    return output


def main():
    result = run('config/cargo_assumptions.json', 'data/processed/cargo_assumptions_audit.json')
    print('ATLAS C3:', result['classification'])
    print('Contribution USD:', result['results']['contribution_usd'])
    print('Wrote data/processed/cargo_assumptions_audit.json')

if __name__ == '__main__':
    main()
