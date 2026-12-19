"""Typed service layer for the ATLAS workbench.

Every valuation is delegated to the validated engines (integrated_transaction,
gst_scenarios, working_capital, cargo_decision). This module only (a) validates
and normalises user inputs, (b) converts units, (c) tags every input with an
evidence status, (d) solves decision boundaries through the engine and checks
them by substitution, and (e) produces an auditable export.

Everything here is HYPOTHETICAL and NOT EXECUTABLE: a user quote is never promoted
to a verified quote.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace, asdict, fields
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from .cargo_decision import boundary
from .cargo_economics import D
from .diesel_duty import lookup as duty_lookup
from .gst_scenarios import mode_ledger
from .integrated_transaction import Transaction, evaluate_integrated
from .pricing_reconciliation import tgp_to_usd_per_mt

ROOT = Path(__file__).resolve().parent.parent
GST_MODES = ('EXCL_GST', 'GST_PAID_AT_ENTRY', 'GST_DEFERRED')
SALE_MODES = ('USD_PER_DELIVERED_MT', 'TGP_MINUS_DISCOUNT')
STATUSES = ('HISTORICAL_OBSERVATION', 'SOURCE_SUPPORTED_ESTIMATE', 'HYPOTHETICAL_ASSUMPTION',
            'USER_ENTERED_UNVERIFIED', 'MODEL_OUTPUT')
FX_PLAUSIBLE = (Decimal('0.30'), Decimal('1.20'))   # USD per AUD
DENSITY_BOUNDS = (Decimal('0.78'), Decimal('0.90'))
MAX_LOSS = Decimal('0.05')


class InputError(ValueError):
    """Raised with a user-readable message for invalid or contradictory inputs."""


def _release():
    return json.loads((ROOT / 'config/release.json').read_text())['portfolio_release']


def _model_version():
    return json.loads((ROOT / 'config/assumptions.json').read_text())['version']


@dataclass(frozen=True)
class CargoRequest:
    """All money in USD unless the field name says AUD. FX is USD PER 1 AUD."""
    # --- cargo and physical
    loaded_mt: str = '35000'
    loss_fraction: str = '0.0015'
    density_15_kg_per_litre: str = '0.835'
    # --- purchase (FOB, ex-GST, ex-duty). Default is a HYPOTHETICAL placeholder, not a quote.
    fob_basis: str = 'FOB'
    fob_benchmark_usd_per_mt: str = '700'
    fob_premium_usd_per_mt: str = '0'
    # --- logistics (hypothetical defaults from config/assumptions.json base case)
    freight_usd_per_loaded_mt: str = '20'
    insurance_usd_per_loaded_mt: str = '1.5'
    port_usd_per_delivered_mt: str = '4'
    terminal_usd_per_delivered_mt: str = '12'
    other_usd_per_loaded_mt: str = '3'
    fixed_voyage_usd: str = '50000'
    # --- sale (duty-paid, ex-GST, delivered basis)
    sale_mode: str = 'TGP_MINUS_DISCOUNT'
    sale_usd_per_delivered_mt: str = ''            # used when sale_mode = USD_PER_DELIVERED_MT
    tgp_aud_per_litre_ex_gst: str = '1.60'          # HYPOTHETICAL list price, duty-inclusive, GST-exclusive
    wholesale_discount_usd_per_delivered_mt: str = '8'
    # --- FX and customs
    fx_usd_per_aud: str = '0.63'
    customs_entry_date: str = '2025-02-11'
    duty_rate_aud_per_litre_override: str = ''      # blank = use the verified schedule for the entry date
    # --- GST and financing
    gst_mode: str = 'GST_PAID_AT_ENTRY'
    deferral_eligibility_assumed: bool = False
    import_gst_credit_day: int = 45
    sales_gst_remit_day: int = 60
    funding_rate: str = '0.06'
    # --- payment timing (days from purchase payment = day 0)
    product_payment_day: int = 0
    freight_payment_day: int = 3
    customs_payment_day: int = 14
    sale_receipt_day: int = 40
    # --- decision target
    required_contribution_usd_per_loaded_mt: str = '10'
    # --- evidence status per user-edited field (free text allowed only from STATUSES)
    user_entered: tuple = ()          # names of fields the user typed in (=> USER_ENTERED_UNVERIFIED)


def _dec(name, value, lo=None, hi=None, positive=False):
    try:
        d = D(value)
    except ValueError:
        raise InputError(f'{name}: "{value}" is not a finite number') from None
    if positive and d <= 0:
        raise InputError(f'{name} must be positive (got {d})')
    if lo is not None and d < lo:
        raise InputError(f'{name} must be at least {lo} (got {d})')
    if hi is not None and d > hi:
        raise InputError(f'{name} must be at most {hi} (got {d})')
    return d


def _day(name, v):
    if type(v) is not int or v < 0:
        raise InputError(f'{name} must be a non-negative whole number of days')
    return v


def validate(r: CargoRequest) -> dict:
    """Return normalised Decimal values or raise InputError with a clear message."""
    if r.fob_basis != 'FOB':
        raise InputError('Pricing basis: only FOB quotes are accepted. A CFR or delivered quote cannot be converted '
                         'without a freight and insurance split; enter FOB and freight separately.')
    if r.sale_mode not in SALE_MODES:
        raise InputError(f'sale_mode must be one of {SALE_MODES}')
    if r.gst_mode not in GST_MODES:
        raise InputError(f'gst_mode must be one of {GST_MODES}')
    if r.gst_mode == 'GST_DEFERRED' and not r.deferral_eligibility_assumed:
        raise InputError('Deferred GST requires you to state that deferral eligibility is ASSUMED; it is not verified. '
                         'Tick the assumption or use GST_PAID_AT_ENTRY.')
    fx = _dec('FX (USD per AUD)', r.fx_usd_per_aud, positive=True)
    if not FX_PLAUSIBLE[0] <= fx <= FX_PLAUSIBLE[1]:
        raise InputError(f'FX {fx} USD per AUD is outside {FX_PLAUSIBLE[0]}..{FX_PLAUSIBLE[1]}. '
                         'If you entered AUD per USD (e.g. 1.52), enter its reciprocal (e.g. 0.66).')
    rho = _dec('Density at 15 C (kg/L)', r.density_15_kg_per_litre, DENSITY_BOUNDS[0], DENSITY_BOUNDS[1])
    loss = _dec('Voyage loss fraction', r.loss_fraction, 0, MAX_LOSS)
    vals = {
        'loaded_mt': _dec('Loaded MT', r.loaded_mt, positive=True), 'loss': loss, 'rho': rho, 'fx': fx,
        'fob_benchmark': _dec('FOB benchmark', r.fob_benchmark_usd_per_mt, 0),
        'fob_premium': _dec('FOB premium/discount', r.fob_premium_usd_per_mt, -500, 500),
        'freight': _dec('Freight', r.freight_usd_per_loaded_mt, 0), 'insurance': _dec('Insurance', r.insurance_usd_per_loaded_mt, 0),
        'port': _dec('Port', r.port_usd_per_delivered_mt, 0), 'terminal': _dec('Terminal', r.terminal_usd_per_delivered_mt, 0),
        'other': _dec('Other', r.other_usd_per_loaded_mt, 0), 'fixed': _dec('Fixed voyage', r.fixed_voyage_usd, 0),
        'discount': _dec('Wholesale discount', r.wholesale_discount_usd_per_delivered_mt, 0),
        'rate': _dec('Funding rate', r.funding_rate, 0, 1),
        'target': _dec('Required contribution', r.required_contribution_usd_per_loaded_mt, 0),
    }
    vals['fob'] = vals['fob_benchmark'] + vals['fob_premium']
    if vals['fob'] <= 0:
        raise InputError('FOB benchmark plus premium must be positive')
    if r.sale_mode == 'USD_PER_DELIVERED_MT':
        if not str(r.sale_usd_per_delivered_mt).strip():
            raise InputError('Missing source: enter a sale price (USD per delivered MT, duty-paid, ex-GST) or use TGP minus discount')
        vals['sale_direct'] = _dec('Sale price', r.sale_usd_per_delivered_mt, positive=True)
    else:
        if not str(r.tgp_aud_per_litre_ex_gst).strip():
            raise InputError('Missing source: TGP (AUD per litre, ex-GST) is required for TGP minus discount')
        vals['tgp'] = _dec('TGP (AUD/L ex-GST)', r.tgp_aud_per_litre_ex_gst, positive=True)
    for n in ('product_payment_day', 'freight_payment_day', 'customs_payment_day', 'sale_receipt_day',
              'import_gst_credit_day', 'sales_gst_remit_day'):
        _day(n, getattr(r, n))
    if r.sale_receipt_day < r.product_payment_day:
        raise InputError('Customer receipt cannot precede product payment in this model')
    if r.import_gst_credit_day < r.customs_payment_day:
        raise InputError('Import GST credit day cannot precede the day import GST is paid')
    if r.sales_gst_remit_day < r.sale_receipt_day:
        raise InputError('Sales GST cannot be remitted before it is collected in this model')
    try:
        entry = date.fromisoformat(r.customs_entry_date)
    except ValueError:
        raise InputError(f'Customs entry date "{r.customs_entry_date}" is not an ISO date (YYYY-MM-DD)') from None
    vals['entry'] = entry
    if r.duty_rate_aud_per_litre_override.strip():
        vals['duty_rate'] = _dec('Duty rate override', r.duty_rate_aud_per_litre_override, 0, 5)
        vals['duty_rate_eff'] = entry.isoformat()
        vals['duty_source'] = 'USER_OVERRIDE_UNVERIFIED'
    else:
        try:
            p = duty_lookup(entry)
        except ValueError:
            raise InputError(f'Customs entry date {entry} is outside the verified duty schedule (2023-01-01 to 2025-12-31). '
                             'Enter a duty rate override (unverified) or a date inside the schedule.') from None
        vals['duty_rate'] = Decimal(str(p.rate_aud_per_litre))
        vals['duty_rate_eff'] = p.start.isoformat()
        vals['duty_source'] = p.source_url
    return vals


def _sale_usd_per_delivered_mt(r, v):
    if r.sale_mode == 'USD_PER_DELIVERED_MT':
        return v['sale_direct']
    s = tgp_to_usd_per_mt(v['tgp'], v['fx'], v['rho']) - v['discount']
    if s <= 0:
        raise InputError('Wholesale discount exceeds the TGP reference price')
    return s


def to_transaction(r: CargoRequest, v=None, **overrides) -> Transaction:
    v = v or validate(r)
    sale = _sale_usd_per_delivered_mt(r, v)
    t = Transaction(
        loaded_mt=str(v['loaded_mt']), loss_fraction=str(v['loss']), density_15_kg_per_litre=str(v['rho']),
        fob_usd_per_loaded_mt=str(v['fob']), sale_usd_per_delivered_mt=str(sale),
        freight_usd_per_loaded_mt=str(v['freight']), insurance_usd_per_loaded_mt=str(v['insurance']),
        port_usd_per_delivered_mt=str(v['port'] + v['terminal']), other_usd_per_loaded_mt=str(v['other']),
        fixed_voyage_usd=str(v['fixed']), customs_rate_aud_per_litre=str(v['duty_rate']),
        audusd_usd_per_aud=str(v['fx']), customs_entry_date=v['entry'].isoformat(),
        customs_rate_effective_date=v['duty_rate_eff'], quantity_source='HYPOTHETICAL_DISCHARGED_MASS',
        product_payment_day=r.product_payment_day, freight_payment_day=r.freight_payment_day,
        customs_payment_day=r.customs_payment_day, sale_receipt_day=r.sale_receipt_day,
        funding_rate=str(v['rate']))
    return replace(t, **overrides) if overrides else t


def _mode_result(t, r):
    return mode_ledger(t, r.gst_mode, import_credit_day=r.import_gst_credit_day, sales_gst_remit_day=r.sales_gst_remit_day)


def financing_adjusted_contribution(t, r) -> Decimal:
    return _mode_result(t, r)['financing_adjusted_contribution_usd']


def usd_mt_to_cpl(usd_per_mt, fx, rho):
    """USD/MT -> Australian cents per litre at 15 C (unit conversion only)."""
    return D(usd_per_mt) / (D(1000) / D(rho) * D(fx)) * D(100)


def _verify(t, r, variable, value, target_total, tol=Decimal('1')):
    got = financing_adjusted_contribution(replace(t, **{variable: str(value)}), r)
    return got - target_total


def evaluate(r: CargoRequest) -> dict:
    v = validate(r)
    t = to_transaction(r, v)
    base = evaluate_integrated(replace(t, import_gst_usd='0'))
    cargo = {k: D(x) for k, x in base['cargo'].items()}
    modes = {m: mode_ledger(t, m, import_credit_day=r.import_gst_credit_day, sales_gst_remit_day=r.sales_gst_remit_day)
             for m in GST_MODES}
    sel = modes[r.gst_mode]
    loaded = v['loaded_mt']
    target_total = v['target'] * loaded
    out_fn = lambda t2: financing_adjusted_contribution(t2, r)
    bounds, checks = {}, {}
    for key, var in (('max_fob_usd_per_loaded_mt', 'fob_usd_per_loaded_mt'),
                     ('max_freight_usd_per_loaded_mt', 'freight_usd_per_loaded_mt'),
                     ('min_sale_usd_per_delivered_mt', 'sale_usd_per_delivered_mt')):
        b = boundary(t, var, str(v['target']), outcome_fn=out_fn)
        bounds[key] = b
        if b is None:
            checks[key] = None
        else:
            resid = _verify(t, r, var, b, target_total)
            checks[key] = {'residual_usd': resid, 'residual_per_loaded_mt': resid / loaded}
    sale = _sale_usd_per_delivered_mt(r, v)
    fx, rho = v['fx'], v['rho']
    duty_cpl = v['duty_rate'] * 100
    if r.sale_mode == 'TGP_MINUS_DISCOUNT':
        ref_ex_duty_cpl = v['tgp'] * 100 - duty_cpl
        ref_basis = 'TGP list price ex-GST ex-duty'
    else:
        ref_ex_duty_cpl = usd_mt_to_cpl(sale, fx, rho) - duty_cpl
        ref_basis = 'user sale price ex-GST ex-duty (no TGP given)'
    spread = None
    if bounds['max_fob_usd_per_loaded_mt'] is not None:
        spread = ref_ex_duty_cpl - usd_mt_to_cpl(bounds['max_fob_usd_per_loaded_mt'], fx, rho)
    warnings = list(base['warnings'])
    if r.gst_mode == 'GST_DEFERRED':
        warnings.append('DEFERRED_GST_ASSUMED: deferral eligibility is an assumption, not verified. Liquidity only; tax is a pass-through.')
    if v['duty_source'] == 'USER_OVERRIDE_UNVERIFIED':
        warnings.append('DUTY_RATE_USER_OVERRIDE: duty rate not from the verified schedule. Confirm with a customs broker.')
    for b, lab in ((bounds['max_fob_usd_per_loaded_mt'], 'max FOB'), (bounds['max_freight_usd_per_loaded_mt'], 'max freight')):
        if b is None:
            warnings.append(f'NO_FEASIBLE_{lab.replace(" ", "_").upper()}: target contribution cannot be met even at zero; boundary undefined.')
    warnings.append('NOT_EXECUTABLE: output is a conditional screening calculation. No result authorises committing capital.')
    cash = sel
    result = {
        'classification': 'HYPOTHETICAL_CONDITIONAL_SCREENING_NOT_EXECUTABLE',
        'versions': {'portfolio_release': _release(), 'model_version': _model_version()},
        'selected_gst_mode': r.gst_mode,
        'sale_usd_per_delivered_mt_derived': sale,
        'duty': {'rate_aud_per_litre': v['duty_rate'], 'rate_effective_from': v['duty_rate_eff'], 'source': v['duty_source'],
                 'duty_usd': D(base['duty']['duty_usd']), 'duty_aud': D(base['duty']['duty_aud']),
                 'dutiable_litres': D(base['quantity']['customs_duty_aud_on_declared_volume']) / v['duty_rate'] if v['duty_rate'] else D(0)},
        'costs_usd': {k: cargo[k] for k in ('product_cost_usd', 'freight_cost_usd', 'insurance_cost_usd', 'port_cost_usd',
                                            'other_cost_usd', 'fixed_voyage_cost_usd', 'customs_duty_cost_usd', 'total_cost_usd')},
        'revenue_ex_gst_usd': cargo['sales_revenue_usd'],
        'delivered_mt': cargo['delivered_mt'],
        'operating_contribution_usd': cargo['contribution_usd'],
        'operating_contribution_usd_per_loaded_mt': cargo['contribution_usd_per_loaded_mt'],
        'financing_adjusted_contribution_usd': cash['financing_adjusted_contribution_usd'],
        'financing_adjusted_contribution_usd_per_loaded_mt': cash['financing_adjusted_contribution_usd'] / loaded,
        'target_contribution_usd': target_total,
        'target_cleared': cash['financing_adjusted_contribution_usd'] >= target_total,
        'peak_funding_usd': cash['peak_funding_usd'], 'peak_day': cash['peak_day'],
        'funding_cost_usd': cash['funding_cost_usd'], 'closing_cash_usd': cash['closing_cash_usd'],
        'boundaries': {**bounds, 'required_commercial_spread_cpl': spread, 'spread_reference_basis': ref_basis},
        'boundary_substitution_checks': checks,
        'gst_modes': {m: {k: modes[m][k] for k in ('peak_funding_usd', 'peak_day', 'funding_cost_usd', 'closing_cash_usd',
                                                    'financing_adjusted_contribution_usd', 'events', 'timeline')}
                      for m in GST_MODES},
        'gst_components_usd': {k: modes['GST_PAID_AT_ENTRY']['components'][k] for k in ('voti', 'import_gst', 'sales_gst')},
        'warnings': warnings,
    }
    result['input_status'] = input_status(r, v)
    return result


_DEFAULT = CargoRequest()
_STATUS_OF_DEFAULT = {
    'density_15_kg_per_litre': 'SOURCE_SUPPORTED_ESTIMATE', 'loaded_mt': 'SOURCE_SUPPORTED_ESTIMATE',
    'loss_fraction': 'HYPOTHETICAL_ASSUMPTION', 'fob_benchmark_usd_per_mt': 'HYPOTHETICAL_ASSUMPTION',
    'tgp_aud_per_litre_ex_gst': 'HYPOTHETICAL_ASSUMPTION', 'fx_usd_per_aud': 'HYPOTHETICAL_ASSUMPTION',
    'customs_entry_date': 'HYPOTHETICAL_ASSUMPTION', 'funding_rate': 'HYPOTHETICAL_ASSUMPTION',
}


def input_status(r: CargoRequest, v=None) -> dict:
    """Evidence status per input. A field the user flagged or changed is USER_ENTERED_UNVERIFIED; never upgraded."""
    out = {}
    for f in fields(CargoRequest):
        if f.name == 'user_entered':
            continue
        val = getattr(r, f.name)
        changed = val != getattr(_DEFAULT, f.name)
        if f.name in r.user_entered or changed:
            out[f.name] = 'USER_ENTERED_UNVERIFIED'
        else:
            out[f.name] = _STATUS_OF_DEFAULT.get(f.name, 'HYPOTHETICAL_ASSUMPTION')
    out['duty_rate'] = 'USER_ENTERED_UNVERIFIED' if r.duty_rate_aud_per_litre_override.strip() else 'SOURCE_SUPPORTED_ESTIMATE'
    return out


# ------------------------------------------------------------------ sensitivities
def contribution_per_mt(r: CargoRequest, **changes) -> Decimal:
    """Financing-adjusted contribution USD/loaded MT with some CargoRequest fields changed (all via the engine)."""
    r2 = replace(r, **{k: str(x) if not isinstance(x, (int, bool)) else x for k, x in changes.items()})
    v = validate(r2)
    t = to_transaction(r2, v)
    return financing_adjusted_contribution(t, r2) / v['loaded_mt']


def heatmap(r: CargoRequest, fob_values, freight_values):
    """Grid of financing-adjusted contribution (USD/loaded MT) over benchmark FOB x freight; every cell is an engine call."""
    grid = []
    for fr in freight_values:
        grid.append([float(contribution_per_mt(r, fob_benchmark_usd_per_mt=fo, freight_usd_per_loaded_mt=fr)) for fo in fob_values])
    return grid


def tornado(r: CargoRequest, items):
    """One-way sensitivities. items: [(field, low, high, label)]. Returns contribution at low/high vs base."""
    base = float(contribution_per_mt(r))
    rows = []
    for field, lo, hi, label in items:
        rows.append({'label': label, 'field': field, 'low_input': lo, 'high_input': hi,
                     'at_low': float(contribution_per_mt(r, **{field: lo})), 'at_high': float(contribution_per_mt(r, **{field: hi})),
                     'base': base})
    rows.sort(key=lambda x: -abs(x['at_high'] - x['at_low']))
    return rows


def named_shocks():
    return json.loads((ROOT / 'config/dashboard_scenarios.json').read_text())['scenarios']


def apply_shock(r: CargoRequest, shock) -> CargoRequest:
    ch = {}
    for k, spec in shock['changes'].items():
        cur = D(getattr(r, k)) if not isinstance(getattr(r, k), int) else getattr(r, k)
        if 'add' in spec:
            ch[k] = cur + type(cur)(spec['add']) if isinstance(cur, int) else str(cur + D(spec['add']))
        elif 'mul' in spec:
            ch[k] = str(cur * D(spec['mul']))
        else:
            ch[k] = spec['set']
    return replace(r, **ch)


def run_named_shocks(r: CargoRequest):
    rows = []
    base = evaluate(r)
    for s in named_shocks():
        r2 = apply_shock(r, s)
        e = evaluate(r2)
        rows.append({'id': s['id'], 'label': s['label'], 'description': s['description'],
                     'contribution_per_mt': float(e['financing_adjusted_contribution_usd_per_loaded_mt']),
                     'delta_vs_base_per_mt': float(e['financing_adjusted_contribution_usd_per_loaded_mt'] - base['financing_adjusted_contribution_usd_per_loaded_mt']),
                     'max_fob': None if e['boundaries']['max_fob_usd_per_loaded_mt'] is None else float(e['boundaries']['max_fob_usd_per_loaded_mt']),
                     'peak_funding_usd': float(e['peak_funding_usd']), 'target_cleared': e['target_cleared']})
    return rows


# ------------------------------------------------------------------ export
def _jsonable(o):
    if isinstance(o, Decimal):
        return str(o)
    if isinstance(o, (date, datetime)):
        return o.isoformat()
    if isinstance(o, dict):
        return {k: _jsonable(x) for k, x in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(x) for x in o]
    return o


def scenario_id(r: CargoRequest) -> str:
    payload = json.dumps(_jsonable(asdict(r)), sort_keys=True)
    return 'SCN-' + hashlib.sha256(payload.encode()).hexdigest()[:12].upper()


def export_json(r: CargoRequest, result=None, *, timestamp=None) -> str:
    result = result or evaluate(r)
    doc = {
        'schema': 'atlas-scenario-export/1',
        'scenario_id': scenario_id(r),
        'timestamp_utc': (timestamp or datetime.now(timezone.utc)).isoformat(),
        'versions': result['versions'],
        'classification': result['classification'],
        'units_and_conventions': {
            'currency': 'USD unless field name contains AUD', 'fx_direction': 'USD per 1 AUD',
            'fob_basis': 'FOB, ex-GST, ex-duty', 'sale_basis': 'duty-paid, ex-GST, per delivered MT',
            'density': 'kg/L at 15 C', 'interest': 'simple ACT/365 on negative balance, no compounding',
            'quantity': 'loaded MT; delivered = loaded x (1 - loss)', 'day_zero': 'product payment day'},
        'inputs': _jsonable(asdict(r)),
        'input_evidence_status': result['input_status'],
        'outputs': _jsonable({k: x for k, x in result.items() if k not in ('input_status',)}),
        'assumptions_note': 'All defaults are hypothetical; none is an executable quote. Customs and GST treatment are conditional and need broker confirmation.',
        'warnings': result['warnings'],
    }
    return json.dumps(doc, indent=2)


def request_from_export(text: str) -> CargoRequest:
    doc = json.loads(text)
    if doc.get('schema') != 'atlas-scenario-export/1':
        raise InputError('Not an ATLAS scenario export')
    d = dict(doc['inputs'])
    d['user_entered'] = tuple(d.get('user_entered', ()))
    return CargoRequest(**d)


def export_csv(r: CargoRequest, result=None) -> str:
    import csv
    import io
    result = result or evaluate(r)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['section', 'name', 'value', 'unit_or_status'])
    w.writerow(['meta', 'scenario_id', scenario_id(r), ''])
    w.writerow(['meta', 'portfolio_release', result['versions']['portfolio_release'], ''])
    w.writerow(['meta', 'model_version', result['versions']['model_version'], ''])
    w.writerow(['meta', 'classification', result['classification'], ''])
    for k, val in _jsonable(asdict(r)).items():
        w.writerow(['input', k, val, result['input_status'].get(k, '')])
    flat = {'operating_contribution_usd': result['operating_contribution_usd'],
            'financing_adjusted_contribution_usd': result['financing_adjusted_contribution_usd'],
            'financing_adjusted_contribution_usd_per_loaded_mt': result['financing_adjusted_contribution_usd_per_loaded_mt'],
            'peak_funding_usd': result['peak_funding_usd'], 'funding_cost_usd': result['funding_cost_usd'],
            'closing_cash_usd': result['closing_cash_usd'], 'target_cleared': result['target_cleared']}
    for k, val in flat.items():
        w.writerow(['output', k, str(val), 'MODEL_OUTPUT'])
    for k, val in result['boundaries'].items():
        w.writerow(['output', k, '' if val is None else str(val), 'MODEL_OUTPUT'])
    for m, mm in result['gst_modes'].items():
        for e in mm['events']:
            w.writerow(['cash_event', f"{m}:{e['category']}", str(e['amount_usd']), f"day {e['day']}"])
    for wmsg in result['warnings']:
        w.writerow(['warning', '', wmsg, ''])
    return buf.getvalue()
