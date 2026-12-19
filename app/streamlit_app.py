"""ATLAS commercial workbench (Streamlit). Presentation only: every number comes from src/dashboard_service.py,
which calls the validated engines. HYPOTHETICAL and NOT EXECUTABLE."""
import json
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import dashboard_service as ds  # noqa: E402

NAVY, AMBER, RED, GREY, TEAL = '#14325C', '#D9822B', '#A12B2B', '#6B7683', '#2F7F86'
st.set_page_config(page_title='ATLAS workbench', page_icon=None, layout='wide')
st.markdown("""<style>
.block-container{padding-top:1.4rem;max-width:1250px}
.atlas-banner{background:#FFF4E5;border:1px solid #E8C48F;border-radius:6px;padding:.55rem .8rem;font-size:.88rem;color:#5A3A0B}
.atlas-kpi{background:#F2F5F9;border-radius:8px;padding:.7rem .9rem;height:100%}
.atlas-kpi .l{font-size:.78rem;color:#4A5563}.atlas-kpi .v{font-size:1.45rem;font-weight:650;color:#14325C}
.atlas-kpi .s{font-size:.74rem;color:#4A5563}
h1,h2,h3{color:#14325C}
</style>""", unsafe_allow_html=True)

DEFAULT = ds.CargoRequest()
FIELDS = [f for f in DEFAULT.__dataclass_fields__ if f != 'user_entered']


def _init():
    for f in FIELDS:
        k = 'in_' + f
        if k not in st.session_state:
            v = getattr(DEFAULT, f)
            st.session_state[k] = date.fromisoformat(v) if f == 'customs_entry_date' else v
        else:
            st.session_state[k] = st.session_state[k]   # keep widget state alive across pages


def _reset():
    for f in FIELDS:
        v = getattr(DEFAULT, f)
        st.session_state['in_' + f] = date.fromisoformat(v) if f == 'customs_entry_date' else v


def current_request():
    d = {}
    for f in FIELDS:
        v = st.session_state['in_' + f]
        d[f] = v.isoformat() if isinstance(v, date) else v
    edited = tuple(f for f in FIELDS if d[f] != getattr(DEFAULT, f))
    return ds.CargoRequest(**d, user_entered=edited)


def num(label, field, help=None, step=None, fmt=None):
    """Text input keeps exact decimal strings (no float round trip)."""
    st.text_input(label, key='in_' + field, help=help)


def mm_(x):
    return float(x) / 1e6


def usd(x, d=0):
    return f"{float(x):,.{d}f}"


def kpi(col, label, value, sub=''):
    col.markdown(f'<div class="atlas-kpi"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)


def get_result(r):
    try:
        return ds.evaluate(r)
    except ds.InputError as exc:
        st.error(f'Input problem: {exc}')
        st.stop()


_init()
rel, mv = ds._release(), ds._model_version()
st.title('ATLAS commercial workbench')
st.markdown(f'<div class="atlas-banner"><b>HYPOTHETICAL cargo, not a quote.</b> Singapore to Sydney gasoil, public data and round illustrative inputs. '
            f'Results are conditional screening arithmetic; nothing here authorises committing capital. Portfolio release v{rel} · model {mv}.</div>', unsafe_allow_html=True)
page = st.radio('Section', ['1  Cargo workbench', '2  Risk and boundaries', '3  Working capital and execution', '4  Market evidence'],
                horizontal=True, label_visibility='collapsed')

# ------------------------------------------------------------------ inputs (page 1 only draws widgets)
if page.startswith('1'):
    with st.expander('Inputs (units and bases stated on every field)', expanded=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown('**Cargo**')
            num('Loaded quantity (MT)', 'loaded_mt')
            num('Density at 15 C (kg/L)', 'density_15_kg_per_litre', 'Default 0.835: Fuel Quality Standards (Automotive Diesel) Determination 2019, item 7 (Level C).')
            num('Voyage loss (fraction of loaded MT)', 'loss_fraction', '0.0015 = 0.15%. Hypothetical.')
            st.markdown('**Purchase (FOB, USD/MT, ex-GST, ex-duty)**')
            num('FOB benchmark (USD/MT)', 'fob_benchmark_usd_per_mt', 'Placeholder. Replace with a quote; it then shows as USER-ENTERED, UNVERIFIED.')
            num('FOB premium or discount (USD/MT)', 'fob_premium_usd_per_mt')
        with c2:
            st.markdown('**Logistics (hypothetical)**')
            num('Freight (USD per loaded MT)', 'freight_usd_per_loaded_mt')
            num('Insurance (USD per loaded MT)', 'insurance_usd_per_loaded_mt')
            num('Port dues and agency (USD per delivered MT)', 'port_usd_per_delivered_mt', 'Unverified composite with the terminal line (USD 4 + 12 = 16/MT default). Published marine dues are far smaller; the gap is not evidence of excess. No public tariff for agency, tugs or terminal.')
            num('Terminal and wharfage (USD per delivered MT)', 'terminal_usd_per_delivered_mt', 'Unverified composite commercial assumption (see port line). Published wharfage is about USD 2-2.4/MT; terminal throughput and storage are commercial and not published.')
            num('Other (USD per loaded MT)', 'other_usd_per_loaded_mt')
            num('Fixed voyage and delay allowance (USD, total)', 'fixed_voyage_usd')
        with c3:
            st.markdown('**Sale (duty-paid, ex-GST, delivered)**')
            st.selectbox('Sale pricing mode', ds.SALE_MODES, key='in_sale_mode',
                         format_func=lambda x: {'TGP_MINUS_DISCOUNT': 'Sydney TGP list price minus discount', 'USD_PER_DELIVERED_MT': 'Direct price (USD per delivered MT)'}[x])
            if st.session_state['in_sale_mode'] == 'TGP_MINUS_DISCOUNT':
                num('Sydney TGP (AUD/L, ex-GST, duty-inclusive)', 'tgp_aud_per_litre_ex_gst', 'A posted list price. Few wholesale sales occur at it (ACCC).')
                num('Offtake discount to TGP (USD per delivered MT)', 'wholesale_discount_usd_per_delivered_mt')
            else:
                num('Sale price (USD per delivered MT)', 'sale_usd_per_delivered_mt')
            num('FX (USD per 1 AUD)', 'fx_usd_per_aud', 'Direction: USD per AUD, about 0.63-0.66. Enter 0.63, not 1.58.')
            st.date_input('Customs entry date', key='in_customs_entry_date', min_value=date(2022, 1, 1), max_value=date(2030, 12, 31),
                          help='Looks up the duty rate in force on that date (schedule covers 2023-2025). Not advice on when to enter goods.')
            num('Duty rate override (AUD/L, blank = schedule)', 'duty_rate_aud_per_litre_override')
        c4, c5, c6 = st.columns(3)
        with c4:
            st.markdown('**GST and financing**')
            st.selectbox('GST funding mode', ds.GST_MODES, key='in_gst_mode',
                         format_func=lambda x: {'EXCL_GST': 'Excluding GST (legacy headline ledger)', 'GST_PAID_AT_ENTRY': 'Import GST paid at entry',
                                                'GST_DEFERRED': 'Deferred GST (eligibility assumed)'}[x])
            st.checkbox('I assume the importer is eligible for deferred GST (not verified)', key='in_deferral_eligibility_assumed')
            num('Funding rate (annual, simple ACT/365)', 'funding_rate', '0.06 = 6%.')
        with c5:
            st.markdown('**Payment timing (days; product payment = day 0)**')
            for lab, f in (('Freight paid', 'freight_payment_day'), ('Duty and port paid', 'customs_payment_day'),
                           ('Customer pays', 'sale_receipt_day')):
                st.number_input(lab, min_value=0, step=1, key='in_' + f, help='Scenario timing assumption, not a legal finding. By default duty is payable at entry for home consumption (Customs Act s132AA); regulations can prescribe other times.')
        with c6:
            st.markdown('**GST timing and target**')
            st.number_input('Import GST credit day', min_value=0, step=1, key='in_import_gst_credit_day', help='Operational assumption (when the refund or offset is received). The statute only fixes the tax period to which the credit belongs.')
            st.number_input('Sales GST remitted day', min_value=0, step=1, key='in_sales_gst_remit_day', help='Operational assumption. The statutory due date depends on the tax period and accounting basis that apply, not a fixed day count.')
            num('Required contribution (USD per loaded MT)', 'required_contribution_usd_per_loaded_mt', 'A hypothetical target, not a profit forecast.')
        st.button('Reset to defaults', on_click=_reset)

req = current_request()
res = get_result(req)
loaded = ds.D(req.loaded_mt)
b = res['boundaries']

# ------------------------------------------------------------------ page 1
if page.startswith('1'):
    st.subheader('Conditional economics')
    cleared = res['target_cleared']
    k = st.columns(4)
    kpi(k[0], 'Hypothetical target', 'Cleared' if cleared else 'Not cleared',
        f"financing-adjusted vs USD {usd(req.required_contribution_usd_per_loaded_mt)}/MT target; screening only")
    kpi(k[1], 'Contribution, financing-adjusted', f"USD {usd(res['financing_adjusted_contribution_usd_per_loaded_mt'], 1)}/MT",
        f"USD {usd(res['financing_adjusted_contribution_usd'])} total, {res['selected_gst_mode'].replace('_', ' ').lower()}")
    kpi(k[2], 'Operating contribution', f"USD {usd(res['operating_contribution_usd_per_loaded_mt'], 1)}/MT",
        f"before financing: USD {usd(res['operating_contribution_usd'])}")
    kpi(k[3], 'Peak funding', f"USD {usd(mm_(res['peak_funding_usd']), 1)} m", f"day {res['peak_day']}; financing cost USD {usd(res['funding_cost_usd'])}")
    st.write('')
    k = st.columns(4)
    mf, fr, ms = b['max_fob_usd_per_loaded_mt'], b['max_freight_usd_per_loaded_mt'], b['min_sale_usd_per_delivered_mt']
    kpi(k[0], 'Max affordable FOB', 'n/a' if mf is None else f"USD {usd(mf, 1)}/MT", 'per loaded MT; all else fixed')
    kpi(k[1], 'Max freight', 'n/a' if fr is None else f"USD {usd(fr, 1)}/MT", 'per loaded MT; all else fixed')
    kpi(k[2], 'Min sale price', 'n/a' if ms is None else f"USD {usd(ms, 1)}/MT", 'per delivered MT; duty-paid, ex-GST')
    sp = b['required_commercial_spread_cpl']
    kpi(k[3], 'Required commercial spread', 'n/a' if sp is None else f"{float(sp):.1f} cpl", b['spread_reference_basis'] + ' minus max FOB')
    for w in res['warnings']:
        (st.warning if not w.startswith('NOT_EXECUTABLE') else st.info)(w)
    st.markdown('**Itemised cost and revenue**')
    delivered = res['delivered_mt']
    rows = []
    labels = {'product_cost_usd': ('Product (FOB)', 'USD/loaded MT x loaded MT'), 'freight_cost_usd': ('Freight', 'USD/loaded MT'),
              'insurance_cost_usd': ('Insurance', 'USD/loaded MT'), 'port_cost_usd': ('Port, agency and terminal', 'USD/delivered MT'),
              'other_cost_usd': ('Other', 'USD/loaded MT'), 'fixed_voyage_cost_usd': ('Fixed voyage and delay', 'USD total'),
              'customs_duty_cost_usd': ('Customs duty (not recoverable)', 'AUD/L x litres x FX')}
    for key, (lab, basis) in labels.items():
        v = res['costs_usd'][key]
        rows.append({'Item': lab, 'USD': float(v), 'USD per loaded MT': float(v / loaded), 'USD per delivered MT': float(v / delivered), 'Basis': basis})
    rows.append({'Item': 'Revenue, ex-GST, duty-paid', 'USD': float(res['revenue_ex_gst_usd']), 'USD per loaded MT': float(res['revenue_ex_gst_usd'] / loaded),
                 'USD per delivered MT': float(res['sale_usd_per_delivered_mt_derived']), 'Basis': 'sale price x delivered MT'})
    rows.append({'Item': 'Operating contribution', 'USD': float(res['operating_contribution_usd']), 'USD per loaded MT': float(res['operating_contribution_usd_per_loaded_mt']),
                 'USD per delivered MT': float(res['operating_contribution_usd'] / delivered), 'Basis': 'revenue minus all costs'})
    rows.append({'Item': 'Financing cost', 'USD': float(res['funding_cost_usd']), 'USD per loaded MT': float(res['funding_cost_usd'] / loaded),
                 'USD per delivered MT': float(res['funding_cost_usd'] / delivered), 'Basis': 'cash-ledger interest'})
    rows.append({'Item': 'Financing-adjusted contribution', 'USD': float(res['financing_adjusted_contribution_usd']),
                 'USD per loaded MT': float(res['financing_adjusted_contribution_usd_per_loaded_mt']),
                 'USD per delivered MT': float(res['financing_adjusted_contribution_usd'] / delivered), 'Basis': 'headline in this workbench'})
    st.dataframe(rows, hide_index=True, width='stretch',
                 column_config={c: st.column_config.NumberColumn(format='%,.2f') for c in ('USD', 'USD per loaded MT', 'USD per delivered MT')})
    st.caption(f"Duty: AUD {res['duty']['rate_aud_per_litre']}/L effective {res['duty']['rate_effective_from']} "
               f"(source: {res['duty']['source']}). Duty rate is a scenario input from the repo schedule; confirm with a customs broker.")
    with st.expander('Evidence status of every input'):
        st.dataframe([{'Input': k, 'Value': str(getattr(req, k, res['duty']['rate_aud_per_litre'])), 'Status': v} for k, v in res['input_status'].items()], hide_index=True, width='stretch')
        st.caption('Statuses: HISTORICAL_OBSERVATION, SOURCE_SUPPORTED_ESTIMATE, HYPOTHETICAL_ASSUMPTION, USER_ENTERED_UNVERIFIED, MODEL_OUTPUT. '
                   'A typed-in quote is never promoted to verified.')
    st.markdown('**Export this scenario**')
    c1, c2, c3 = st.columns([1, 1, 3])
    c1.download_button('JSON (full precision)', ds.export_json(req, res), file_name=f'{ds.scenario_id(req)}.json', mime='application/json')
    c2.download_button('CSV', ds.export_csv(req, res), file_name=f'{ds.scenario_id(req)}.csv', mime='text/csv')
    c3.caption(f'Scenario ID {ds.scenario_id(req)}. Export holds all inputs, units, evidence status, outputs, warnings and versions.')

# ------------------------------------------------------------------ page 2
elif page.startswith('2'):
    st.subheader('Decision boundaries and risk')
    base_fob = float(ds.D(req.fob_benchmark_usd_per_mt))
    base_fr = float(ds.D(req.freight_usd_per_loaded_mt))
    n = 21
    fobs = [round(base_fob * (0.8 + 0.4 * i / (n - 1)), 2) for i in range(n)]
    frs = [round(5 + 85 * i / (n - 1), 2) for i in range(n)]
    z = ds.heatmap(req, fobs, frs)
    tgt = float(ds.D(req.required_contribution_usd_per_loaded_mt))
    fig = go.Figure()
    fig.add_trace(go.Heatmap(x=fobs, y=frs, z=z, colorscale=[[0, '#8C2D2D'], [0.5, '#F4F1EA'], [1, '#14325C']], zmid=tgt,
                             colorbar=dict(title='USD/loaded MT'), hovertemplate='FOB %{x} USD/MT<br>Freight %{y} USD/MT<br>Contribution %{z:.1f} USD/loaded MT<extra></extra>'))
    fig.add_trace(go.Contour(x=fobs, y=frs, z=z, contours=dict(start=tgt, end=tgt, size=1, coloring='none'), line=dict(color=AMBER, width=3),
                             showscale=False, hoverinfo='skip', name='target contour'))
    fig.add_trace(go.Scatter(x=[base_fob], y=[base_fr], mode='markers', marker=dict(size=13, color='white', line=dict(color='black', width=2)), name='current scenario'))
    fig.update_layout(title='Financing-adjusted contribution: FOB benchmark vs freight (engine-calculated, every cell)', xaxis_title='FOB benchmark (USD/MT)',
                      yaxis_title='Freight (USD per loaded MT)', height=470, margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation='h', y=-0.2))
    st.plotly_chart(fig, width='stretch')
    st.caption(f'Amber line: contribution equals the target (USD {tgt:g}/loaded MT). Cells to its left/below clear the hypothetical target. All other inputs as on page 1.')

    cfg = json.loads((ROOT / 'config/assumptions.json').read_text())
    stack = {i['id']: i for i in cfg['cost_stack']}
    items = [('freight_usd_per_loaded_mt', stack['freight']['low'], stack['freight']['high'], 'Freight'),
             ('terminal_usd_per_delivered_mt', stack['terminal_wharfage']['low'], stack['terminal_wharfage']['high'], 'Terminal and wharfage'),
             ('port_usd_per_delivered_mt', stack['port']['low'], stack['port']['high'], 'Port dues'),
             ('insurance_usd_per_loaded_mt', stack['insurance']['low'], stack['insurance']['high'], 'Insurance'),
             ('wholesale_discount_usd_per_delivered_mt', 0, 25, 'Offtake discount (0 to 25)'),
             ('fob_premium_usd_per_mt', 0, 15, 'FOB premium (0 to 15)'),
             ('funding_rate', 0.04, 0.10, 'Funding rate (4% to 10%)'),
             ('loss_fraction', 0.0005, 0.005, 'Voyage loss (0.05% to 0.5%)'),
             ('fx_usd_per_aud', round(float(ds.D(req.fx_usd_per_aud)) * 0.9, 4), round(float(ds.D(req.fx_usd_per_aud)) * 1.1, 4), 'AUD/USD (-10% to +10%)')]
    tor = ds.tornado(req, items)
    base = tor[0]['base']
    tf = go.Figure()
    for r_ in reversed(tor):
        lo, hi = min(r_['at_low'], r_['at_high']), max(r_['at_low'], r_['at_high'])
        tf.add_trace(go.Bar(y=[r_['label']], x=[hi - base], base=base, orientation='h', marker_color=NAVY, showlegend=False,
                            hovertemplate=f"{r_['label']}<br>range {lo:,.1f} to {hi:,.1f} USD/loaded MT<extra></extra>"))
        tf.add_trace(go.Bar(y=[r_['label']], x=[lo - base], base=base, orientation='h', marker_color=AMBER, showlegend=False, hoverinfo='skip'))
    tf.add_vline(x=base, line_color='black')
    tf.update_layout(barmode='overlay', title='One-way sensitivity of financing-adjusted contribution (USD per loaded MT)', height=420, margin=dict(l=10, r=10, t=50, b=10),
                     xaxis_title='USD per loaded MT; vertical line = current scenario')
    st.plotly_chart(tf, width='stretch')
    st.caption('Ranges for freight, terminal, port and insurance are the scenario span in config/assumptions.json (Level D, unsupported, not calibrated). Other ranges are illustrative. No probabilities. Navy = high end of the range, amber = low end.')
    top = [f"{r_['label']} (swing USD {abs(r_['at_high'] - r_['at_low']):,.1f}/MT)" for r_ in tor[:4]]
    st.markdown('**Inputs that would matter most (quote or hedge these first):** ' + '; '.join(top) + '. Items with an unsupported range are the ones to quote first.')
    st.markdown('**Coherent stress scenarios** (hypothetical, no probabilities)')
    st.dataframe([{'Scenario': s['label'], 'Contribution (USD/MT)': round(s['contribution_per_mt'], 1),
                   'vs current (USD/MT)': round(s['delta_vs_base_per_mt'], 1), 'Max FOB (USD/MT)': None if s['max_fob'] is None else round(s['max_fob'], 1),
                   'Peak funding (USD m)': round(s['peak_funding_usd'] / 1e6, 1), 'Target cleared': 'yes' if s['target_cleared'] else 'no'}
                  for s in ds.run_named_shocks(req)], hide_index=True, width='stretch')
    st.caption(' | '.join(f"{s['label']}: {s['description']}" for s in ds.named_shocks()))

# ------------------------------------------------------------------ page 3
elif page.startswith('3'):
    st.subheader('Working capital and execution')
    cols = st.columns(2)
    modes = [('GST_PAID_AT_ENTRY', 'Import GST paid at entry'), ('GST_DEFERRED', 'Deferred GST (eligibility assumed, hypothetical)')]
    for col, (m, lab) in zip(cols, modes):
        mm = res['gst_modes'][m]
        by_day = {}
        for e in mm['events']:
            by_day.setdefault(e['day'], []).append(f"{e['category'].replace('_', ' ')}: {float(e['amount_usd']) / 1e6:+,.2f} m")
        tl = mm['timeline']
        f = go.Figure()
        f.add_trace(go.Scatter(x=[t['day'] for t in tl], y=[float(t['closing_balance_usd']) / 1e6 for t in tl], mode='lines+markers', line=dict(shape='hv', color=NAVY),
                               marker=dict(size=8, color=AMBER), customdata=['<br>'.join(by_day[t['day']]) for t in tl],
                               hovertemplate='Day %{x}<br>Cumulative cash %{y:.2f} USD m<br>%{customdata}<extra></extra>'))
        f.add_hline(y=0, line_color='black', line_width=1)
        f.update_layout(title=lab, xaxis_title='Days from product payment', yaxis_title='Cumulative cash (USD m)', height=380, margin=dict(l=10, r=10, t=50, b=10))
        col.plotly_chart(f, width='stretch')
    a, d_ = res['gst_modes']['GST_PAID_AT_ENTRY'], res['gst_modes']['GST_DEFERRED']
    op = res['operating_contribution_usd']
    st.dataframe([
        {'Measure': 'Peak funding (USD)', 'GST paid at entry': float(a['peak_funding_usd']), 'Deferred GST (hypothetical)': float(d_['peak_funding_usd'])},
        {'Measure': 'Financing cost (USD)', 'GST paid at entry': float(a['funding_cost_usd']), 'Deferred GST (hypothetical)': float(d_['funding_cost_usd'])},
        {'Measure': 'Closing cash (USD)', 'GST paid at entry': float(a['closing_cash_usd']), 'Deferred GST (hypothetical)': float(d_['closing_cash_usd'])},
        {'Measure': 'Closing cash minus operating contribution (must be 0)', 'GST paid at entry': float(a['closing_cash_usd'] - op),
         'Deferred GST (hypothetical)': float(d_['closing_cash_usd'] - op)}], hide_index=True, width='stretch',
        column_config={c: st.column_config.NumberColumn(format='%,.2f') for c in ('GST paid at entry', 'Deferred GST (hypothetical)')})
    st.caption(f"Peak funding occurs on day {a['peak_day']} (paid at entry) and day {d_['peak_day']} (deferred), counted from product payment (day 0).")
    g = res['gst_components_usd']
    c = st.columns(3)
    kpi(c[0], 'Import GST (recoverable, a liquidity item)', f"USD {usd(mm_(g['import_gst']), 2)} m", f"10% of value of taxable importation USD {usd(mm_(g['voti']), 2)} m")
    kpi(c[1], 'Customs duty (a real cost)', f"USD {usd(mm_(res['duty']['duty_usd']), 2)} m", f"{float(res['duty']['duty_usd'] / res['peak_funding_usd'] * 100):.0f}% of peak funding in selected mode")
    kpi(c[2], 'Funding-cost difference', f"USD {usd(a['funding_cost_usd'] - d_['funding_cost_usd'])}", 'paid at entry minus deferred; GST itself is not a cost')
    st.caption('Tax is a pass-through in all ledgers: closing cash equals operating contribution. Deferral changes liquidity and financing, not cost. Eligibility is assumed, not verified; credit and remittance days are hypothetical.')
    st.markdown('**Execution checklist** (none of these is satisfied by the model)')
    for i, t in enumerate(['Executable FOB and premium quote, product specification confirmed', 'Charter terms, laytime and demurrage', 'Realisable Sydney offtake price and counterparty credit',
                           'Terminal access and throughput terms', 'Financing line sized for peak funding and duty', 'Customs broker: entry timing, dutiable quantity, deferral eligibility',
                           'Hedge basis between purchase and sale pricing windows', 'Internal risk approval under the firm\'s own limits']):
        st.checkbox(t, key=f'chk_{i}')
    st.info('No result in this workbench authorises committing capital.')

# ------------------------------------------------------------------ page 4
else:
    st.subheader('Market evidence (secondary)')
    st.caption('Historical Sydney TGP is a posted list price. The ACCC "Gasoil 10 ppm" series is a quarterly five-city retail-component proxy (Argus-derived), not a live Singapore FOB quote. '
               'Missing quarters are never interpolated as observed. Public build: AIP/RBA raw and weekly derived data are withheld.')
    ev = ROOT / 'data/processed/observed_vs_required_spread.json'
    ns = ROOT / 'data/processed/named_scenarios.json'
    if not (ev.exists() and ns.exists()):
        st.warning('Quarterly evidence files are not present in this build.')
    else:
        o = json.loads(ev.read_text())
        named = {s['id']: s for s in json.loads(ns.read_text())['scenarios']}
        q = sorted(o['quarterly'], key=lambda r: r['quarter'])
        x = [r['quarter'] for r in q]
        f = go.Figure()
        for lag, dash, lab in (('lag_7d', 'dot', 'Observed, Sydney window shifted 7 d'), ('lag_11d', 'dash', 'Observed, shifted 11 d')):
            f.add_trace(go.Scatter(x=x, y=[r['observed'][lag]['spread_cpl'] for r in q], mode='lines', line=dict(color=GREY, dash=dash, width=1.5), name=lab))
        f.add_trace(go.Scatter(x=x, y=[r['observed']['lag_0d']['spread_cpl'] for r in q], mode='lines+markers', line=dict(color=NAVY, width=3),
                               marker=dict(size=10, symbol=['circle' if r['gasoil_obs_type'] == 'direct' else 'circle-open' for r in q], line=dict(width=2, color=NAVY)),
                               name='Observed spread, same quarter (filled = ACCC direct, open = derived)'))
        for sid, colr, lab in (('S_base', TEAL, 'Required: base stack'), ('S_full_cost', RED, 'Required: full-cost stress')):
            m = {r_['quarter']: r_['required_cpl'] for r_ in named[sid]['quarters']}
            f.add_trace(go.Scatter(x=x, y=[m[a] for a in x], mode='lines', line=dict(color=colr, width=2), name=lab))
        f.update_layout(title='Observed benchmark spread vs required commercial spread (A cents per litre, ex-GST, ex-duty)', yaxis_title='cpl', height=470,
                        margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation='h', y=-0.25))
        st.plotly_chart(f, width='stretch')
        st.dataframe([{'Quarter': r['quarter'], 'ACCC Gasoil 10 ppm (cpl)': r['gasoil10ppm_cpl'], 'ACCC value': r['gasoil_obs_type'],
                       'Observed lag 0 (cpl)': round(r['observed']['lag_0d']['spread_cpl'], 1), 'lag 7 d': round(r['observed']['lag_7d']['spread_cpl'], 1),
                       'lag 11 d': round(r['observed']['lag_11d']['spread_cpl'], 1), 'Required base': round(r['required_commercial_spread_cpl']['base'], 1)}
                      for r in q], hide_index=True, width='stretch')
        nd = sum(1 for r in q if r['gasoil_obs_type'] == 'direct')
        st.caption(f'{nd} direct and {len(q) - nd} derived ACCC observations. Same-quarter alignment is primary; 7 and 11 day windows are sensitivities (the ACCC 11-day lag is a retail convention, not evidence of a TGP transmission lag). '
                   'The gap between observed and required is not profit and not a missing cost. Source: ACCC Report on the Australian petroleum market, Mar 2023 to Dec 2025 (CC BY 4.0).')
st.divider()
st.caption('Not trading, tax or legal advice. Hypothetical cargo built on public data; not professional experience and not an executable signal.')
