"""ATLAS D2.2: scenario-only reverse FOB threshold from observed Sydney TGP.

Assumes recoverable GST; excise-equivalent duty charged on delivered litres;
wholesale/terminal deductions are explicit scenario inputs. No executable quotes.
"""
import argparse
import csv
import json
from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from datetime import date

from .cargo_economics import CargoInputs, D, evaluate


@dataclass(frozen=True)
class BridgeScenario:
    name: str
    loaded_mt: Decimal = Decimal('35000')
    loss_fraction: Decimal = Decimal('0.0015')
    freight_usd_per_loaded_mt: Decimal = Decimal('20')
    insurance_usd_per_loaded_mt: Decimal = Decimal('1.5')
    port_usd_per_delivered_mt: Decimal = Decimal('4')
    other_usd_per_loaded_mt: Decimal = Decimal('3')
    fixed_voyage_usd: Decimal = Decimal('50000')
    terminal_usd_per_delivered_mt: Decimal = Decimal('12')
    wholesale_discount_usd_per_delivered_mt: Decimal = Decimal('8')
    required_contribution_usd_per_loaded_mt: Decimal = Decimal('10')
    annual_interest_fraction: Decimal = Decimal('0.06')
    financed_days: int = 30
    customs_entry_date: str = ""  # empty: illustrative same-date rate; otherwise explicit rate required
    customs_duty_aud_per_litre_override: str = ""
    dutiable_volume_basis: str = "delivered"  # delivered or loaded; scenario convention

    def __post_init__(self):
        for k, v in vars(self).items():
            if k == 'name':
                if not isinstance(v, str) or not v.strip():
                    raise ValueError('scenario name required')
            elif k in ('customs_entry_date', 'customs_duty_aud_per_litre_override', 'dutiable_volume_basis'):
                continue
            elif k == 'financed_days':
                if type(v) is not int or v < 0:
                    raise ValueError('financed_days must be nonnegative int')
            else:
                d = D(v)
                if d < 0:
                    raise ValueError(f'{k} must be nonnegative')
                object.__setattr__(self, k, d)
        if self.loaded_mt <= 0 or self.loss_fraction >= 1:
            raise ValueError('invalid quantity or loss')
        if self.dutiable_volume_basis not in ('loaded', 'delivered'):
            raise ValueError('dutiable_volume_basis must be loaded or delivered')
        if self.customs_entry_date:
            date.fromisoformat(self.customs_entry_date)
            if not self.customs_duty_aud_per_litre_override:
                raise ValueError('customs_entry_date requires a verified duty rate override')
        if self.customs_duty_aud_per_litre_override and D(self.customs_duty_aud_per_litre_override) < 0:
            raise ValueError('duty override must be nonnegative')


def compute(row: dict, s: BridgeScenario, *, density_kg_per_litre=Decimal('0.835')) -> dict:
    """Solve FOB threshold algebraically and cross-check against C1 contribution.

    Duty quantity basis is a configurable scenario assumption; not a customs ruling.
    Terminal costs and discount are applied once; customs duty is an explicit expense.
    """
    date = row['week_ending_friday']
    if row.get('fx_status') != 'MATCHED' or row.get('data_quality_status') != 'OK':
        raise ValueError(f'{date}: bad FX or TGP quality')
    fx = D(row['audusd_usd_per_aud'])
    density = D(density_kg_per_litre)
    if density <= 0:
        raise ValueError('density must be positive')
    reference_density = D('0.835')  # D1 source-normalisation assumption
    tgp = D(row['tgp_aud_per_litre_ex_gst_reference'])
    duty = D(s.customs_duty_aud_per_litre_override) if s.customs_duty_aud_per_litre_override else D(row['duty_aud_per_litre'])
    if fx <= 0 or tgp <= duty:
        raise ValueError(f'{date}: invalid FX or duty exceeds reference')
    tgp_usd_mt = tgp * D(1000) / density * fx
    duty_usd_mt = duty * D(1000) / density * fx
    if abs(tgp * D(1000) / reference_density * fx - D(row['tgp_usd_per_mt_ex_gst_reference'])) > D('0.01'):
        raise ValueError(f'{date}: USD/MT reference inconsistent with source')
    # Sale revenue stays gross of duty, but exclusive of GST.
    sale_ex_gst = tgp_usd_mt - s.wholesale_discount_usd_per_delivered_mt
    delivered = s.loaded_mt * (1 - s.loss_fraction)
    dutiable_mt = delivered if s.dutiable_volume_basis == "delivered" else s.loaded_mt
    duty_total = dutiable_mt * duty_usd_mt
    # Backward-compatible display field only; never used as accounting revenue.
    net_sale = sale_ex_gst - duty_total / delivered
    fixed_and_variable = (
        s.loaded_mt * (s.freight_usd_per_loaded_mt + s.insurance_usd_per_loaded_mt + s.other_usd_per_loaded_mt)
        + delivered * (s.port_usd_per_delivered_mt + s.terminal_usd_per_delivered_mt)
        + s.fixed_voyage_usd
    )
    target = s.loaded_mt * s.required_contribution_usd_per_loaded_mt
    finance_multiplier = D(1) + s.annual_interest_fraction * D(s.financed_days) / D(365)
    threshold = (delivered * sale_ex_gst - duty_total - fixed_and_variable - target) / (s.loaded_mt * finance_multiplier)
    if threshold < 0:
        raise ValueError(f'{date}: negative threshold, scenario outside supported C1 purchase domain')
    # Reconcile against the updated C1 engine. Its sale price is ex-GST and before duty,
    # and terminal costs are added to its delivered-basis port cost.
    cargo = CargoInputs(
        loaded_mt=s.loaded_mt, fob_usd_per_loaded_mt=threshold,
        sale_usd_per_delivered_mt=sale_ex_gst,
        freight_usd_per_loaded_mt=s.freight_usd_per_loaded_mt,
        insurance_usd_per_loaded_mt=s.insurance_usd_per_loaded_mt,
        port_usd_per_delivered_mt=s.port_usd_per_delivered_mt + s.terminal_usd_per_delivered_mt,
        other_usd_per_loaded_mt=s.other_usd_per_loaded_mt,
        fixed_voyage_usd=s.fixed_voyage_usd,
        loss_fraction=s.loss_fraction,
        annual_interest_fraction=s.annual_interest_fraction,
        financed_days=s.financed_days,
        customs_duty_usd=duty_total,
    )
    actual = evaluate(cargo)['contribution_usd']
    if abs(actual - target) > D('0.000001'):
        raise AssertionError('C1 contribution reconciliation failed')
    return {
        'week_ending_friday': date,
        'scenario': s.name,
        'sydney_tgp_usd_per_delivered_mt_ex_gst_reference': str(tgp_usd_mt),
        'duty_usd_per_delivered_mt_assumed': str(duty_usd_mt),
        'wholesale_discount_usd_per_delivered_mt_assumed': str(s.wholesale_discount_usd_per_delivered_mt),
        'net_revenue_usd_per_delivered_mt_scenario': str(net_sale),
        'sale_price_ex_gst_before_duty_usd_per_delivered_mt': str(sale_ex_gst),
        'customs_duty_cost_usd': str(duty_total),
        'dutiable_volume_basis': s.dutiable_volume_basis,
        'customs_entry_date_scenario': s.customs_entry_date or 'SAME_AS_REFERENCE_ASSUMED',
        'freight_usd_per_loaded_mt_assumed': str(s.freight_usd_per_loaded_mt),
        'terminal_usd_per_delivered_mt_assumed': str(s.terminal_usd_per_delivered_mt),
        'required_contribution_usd_per_loaded_mt_assumed': str(s.required_contribution_usd_per_loaded_mt),
        'max_fob_usd_per_loaded_mt_scenario': str(threshold),
        'reconciled_contribution_usd': str(actual),
        'classification': 'INDICATIVE_SCENARIO_THRESHOLD_NOT_EXECUTABLE',
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='data/processed/d2_duty_annotated_reference.csv')
    p.add_argument('--config', default='config/bridge_scenarios.json')
    p.add_argument('--output-dir', default='data/processed')
    args = p.parse_args()
    with open(args.config, encoding='utf-8') as f:
        scenarios = [BridgeScenario(**d) for d in json.load(f)]
    if not scenarios or len({s.name for s in scenarios}) != len(scenarios):
        raise ValueError('at least one unique scenario required')
    with open(args.input, newline='', encoding='utf-8-sig') as f:
        source_rows = list(csv.DictReader(f))
    if not source_rows:
        raise ValueError('no input rows')
    dates = [r['week_ending_friday'] for r in source_rows]
    if len(set(dates)) != len(dates):
        raise ValueError('duplicate source dates')
    output = [compute(r, s) for r in source_rows for s in scenarios]
    dest = Path(args.output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / 'd2_fob_thresholds.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(output[0])); w.writeheader(); w.writerows(output)
    with (dest / 'd2_cost_decomposition.csv').open('w', newline='', encoding='utf-8') as f:
        fields = ['week_ending_friday','scenario','sydney_tgp_usd_per_delivered_mt_ex_gst_reference','duty_usd_per_delivered_mt_assumed','wholesale_discount_usd_per_delivered_mt_assumed','net_revenue_usd_per_delivered_mt_scenario','freight_usd_per_loaded_mt_assumed','terminal_usd_per_delivered_mt_assumed','required_contribution_usd_per_loaded_mt_assumed']
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows({k:r[k] for k in fields} for r in output)
    audit = {'classification':'SCENARIO_ONLY_NOT_EXECUTABLE', 'weekly_rows':len(source_rows), 'scenarios':len(scenarios), 'output_rows':len(output), 'reconciled_rows':len(output), 'density_kg_per_litre_ASSUMED':'0.835', 'source':Path(args.input).name, 'assumptions':[{k:str(v) for k,v in asdict(s).items()} for s in scenarios], 'limitations':['Historical TGP is not a realised cargo sale price.','Duty expense explicit; dutiable quantity scenario assumption, not a customs ruling.','Wholesale discount and terminal costs are illustrative.','No contemporaneous Singapore FOB prices, historical freight or executable arbitrage signals.','No historical delivery/pricing window lag model.','FX and density are reference assumptions, not transaction settlement values.']}
    (dest / 'd2_commercial_audit.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    print(f"Processed {len(source_rows)} weeks x {len(scenarios)} scenarios = {len(output)} thresholds; C1 reconciliation passed")
    print(f'Wrote {dest / "d2_fob_thresholds.csv"}, {dest / "d2_cost_decomposition.csv"}, {dest / "d2_commercial_audit.json"}')


if __name__ == '__main__':
    main()
