"""Bottom-up Sydney port/terminal cost comparison (documentation only; does NOT change the model).

Every input is a published tariff or a labelled assumption; outputs go to data/processed/port_terminal_bottom_up.json.
    python tools/port_bottom_up.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FX = 0.63                       # USD per AUD, same as workbench default (hypothetical)
LOADED_MT, LOSS = 35000, 0.0015
DELIVERED = LOADED_MT * (1 - LOSS)
# --- published tariffs (AUD, ex-GST). Evidence read via fetch-tool summaries: verify against the PDFs before relying on them.
# PA NSW rates read directly from the PDF "Schedule of Port Charges - Effective 1 July 2025" (s2.2.1 Port Botany navigation: Bulk Liquids & Gas Vessels;
# Environmental Services Charge; s2.2.2 pilotage). The 16 May 2026 amendment lowers bulk-liquids navigation to 0.8014; 2023-24 and 2024-25 schedules were not obtainable.
PA_NSW = {'source': 'Port Authority of NSW, Schedule of Port Charges effective 1 July 2025 (PDF read), s2.2.1-2.2.2', 'nav_per_gt': 0.8208, 'esc_per_gt': 0.2850,
          'pilot_boarding': 1430.61, 'pilot_per_gt_4001_30000': 0.1682, 'movements': 2}
NSW_PORTS = {'source': 'NSW Ports, Port Botany Schedule of Port Charges effective 1 July 2024 (bulk liquids berths) - read via a summarising fetch tool; nswports.com.au is not reachable from the build shell, so NOT confirmed against the PDF',
             'wharfage_per_revenue_tonne': 3.18, 'site_occupation_per_hour': 456.89}
MMA_2009 = {'source': 'MMA for ACCC, import parity method, Oct 2009, Table 2-3 p16 (Brisbane, estimates, not indicative)', 'wharfage_share_of_ipp': (0.002, 0.003),
            'insurance_and_loss_share_of_ipp': 0.004}
# --- labelled ASSUMPTIONS (not sourced)
GT_CASES = {'MR1 ~20,000 GT': 20000, 'MR ~25,000 GT': 25000, 'MR2 ~30,000 GT': 30000}
HOURS_CASES = {'24 h berth (about 1,500 t/h)': 24, '36 h berth (about 1,000 t/h)': 36}
RT_PER_MT = {'1 RT per tonne': 1.0, 'volumetric 1.198 RT per tonne (0.835 kg/L, 1 RT = 1 m3 if that is the basis)': 1 / 0.835}


def per_dmt(aud):
    return aud * FX / DELIVERED


def build():
    out = {'fx_usd_per_aud': FX, 'delivered_mt': DELIVERED, 'cases': []}
    for gname, gt in GT_CASES.items():
        nav = gt * (PA_NSW['nav_per_gt'] + PA_NSW['esc_per_gt'])
        # "tier basis" is not defined in the schedule: bracket marginal (GT above 4,000 only) and whole-vessel application
        pilot_marginal = PA_NSW['movements'] * (PA_NSW['pilot_boarding'] + PA_NSW['pilot_per_gt_4001_30000'] * max(gt - 4000, 0))
        pilot_whole = PA_NSW['movements'] * (PA_NSW['pilot_boarding'] + PA_NSW['pilot_per_gt_4001_30000'] * gt)
        marine = nav + pilot_whole        # upper bound used for the range; marginal reading is lower
        for hname, h in HOURS_CASES.items():
            site = NSW_PORTS['site_occupation_per_hour'] * h
            for rname, rt in RT_PER_MT.items():
                wh = NSW_PORTS['wharfage_per_revenue_tonne'] * DELIVERED * rt
                out['cases'].append({'vessel': gname, 'berth': hname, 'wharfage_basis': rname,
                                     'navigation_pilotage_usd_per_dmt': per_dmt(marine), 'site_occupation_usd_per_dmt': per_dmt(site),
                                     'wharfage_usd_per_dmt': per_dmt(wh), 'documented_subtotal_usd_per_dmt': per_dmt(marine + site + wh)})
    subs = [c['documented_subtotal_usd_per_dmt'] for c in out['cases']]
    cfg = {i['id']: i for i in json.loads((ROOT / 'config/assumptions.json').read_text())['cost_stack']}
    model = cfg['port']['base'] + cfg['terminal_wharfage']['base']
    sens = json.loads((ROOT / 'data/processed/headline_numbers.json').read_text())['sens']['usd_per_dmt_per_cpl']
    out['pilotage_reading_note'] = 'Upper bound applies the tier-II rate to whole GT; marginal reading (GT above 4,000) lowers pilotage by about AUD 2,700 per call (about USD 0.05/dMT).'
    out.update({'documented_subtotal_range_usd_per_dmt': [min(subs), max(subs)], 'model_port_plus_terminal_usd_per_dmt': model,
                'model_port': cfg['port']['base'], 'model_terminal_wharfage': cfg['terminal_wharfage']['base'],
                'unsupported_remainder_usd_per_dmt': [model - max(subs), model - min(subs)],
                'cpl_per_usd_per_dmt': 1 / sens,
                'not_quantified_publicly': ['port agency fee', 'tugs and mooring/linesmen', 'launch hire', 'biosecurity/other statutory fees',
                                            'terminal throughput and storage (commercial)', 'demurrage'],
                'sources': [PA_NSW['source'], NSW_PORTS['source'], MMA_2009['source']]})
    mma = MMA_2009['wharfage_share_of_ipp']
    out['mma_2009_cross_check'] = {'wharfage_share_of_ipp': mma, 'note': 'about 0.2-0.3% of an import parity price of order USD 700-1,100/MT is USD 1.4-3.3/MT, the same order as the 2024 NSW Ports wharfage'}
    return out


if __name__ == '__main__':
    o = build()
    (ROOT / 'data/processed/port_terminal_bottom_up.json').write_text(json.dumps(o, indent=1))
    lo, hi = o['documented_subtotal_range_usd_per_dmt']
    print(f"documented subtotal {lo:.2f}-{hi:.2f} USD/dMT vs model port+terminal {o['model_port_plus_terminal_usd_per_dmt']}; unsupported remainder {o['unsupported_remainder_usd_per_dmt'][0]:.1f}-{o['unsupported_remainder_usd_per_dmt'][1]:.1f}")
    for k in ('navigation_pilotage_usd_per_dmt', 'site_occupation_usd_per_dmt', 'wharfage_usd_per_dmt'):
        v = [c[k] for c in o['cases']]
        print(f'  {k}: {min(v):.2f}-{max(v):.2f}')
    print(f"  1 USD/dMT = {o['cpl_per_usd_per_dmt']:.3f} cpl")
