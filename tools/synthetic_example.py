"""Generate the illustrative ATLAS cargo example through the validated engine (src.dashboard_service).

    python tools/synthetic_example.py                 -> build_output/synthetic_example/  (scratch; ignored by git and by the release scanner)
    python tools/synthetic_example.py --update-docs   -> docs/examples/synthetic_cargo_example.{json,md}, fig_synthetic_decision_boundary.png

The commercial inputs (FOB, freight, sale price, FX, discount, funding rate, port/terminal allowance) are illustrative round
numbers of a plausible magnitude, not observed prices, quotes or historical results, and not copied from any dataset; no AIP or
RBA data are read. The ONE authentic input is the Australian customs duty rate: the statutory rate in force on the entry date
(ABF Customs Notice 2025/02, effective 2025-02-03), read from config/diesel_duty_2023_2025.csv.
"""
import json
import sys
sys.dont_write_bytecode = True
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import dashboard_service as ds  # noqa: E402

DOCS = ROOT / 'docs/examples'
OUT = ROOT / 'build_output/synthetic_example'
FOBS = list(range(640, 801, 10))
FREIGHTS = list(range(10, 71, 5))
LABEL = {'loaded_mt': 'Cargo size (MT)', 'loss_fraction': 'Voyage loss (fraction)', 'fob_benchmark_usd_per_mt': 'Purchase FOB benchmark (USD/MT)',
         'freight_usd_per_loaded_mt': 'Freight (USD/loaded MT)', 'insurance_usd_per_loaded_mt': 'Insurance (USD/loaded MT)',
         'port_usd_per_delivered_mt': 'Port dues and agency (USD/delivered MT)', 'terminal_usd_per_delivered_mt': 'Terminal and wharfage (USD/delivered MT)',
         'other_usd_per_loaded_mt': 'Other (USD/loaded MT)', 'fixed_voyage_usd': 'Fixed voyage allowance (USD)',
         'tgp_aud_per_litre_ex_gst': 'Sale reference price, duty-inclusive ex-GST (AUD/litre)', 'wholesale_discount_usd_per_delivered_mt': 'Sale discount to reference (USD/delivered MT)',
         'fx_usd_per_aud': 'AUD/USD', 'customs_entry_date': 'Customs entry date', 'gst_mode': 'Import GST treatment', 'funding_rate': 'Funding rate (p.a.)',
         'required_contribution_usd_per_loaded_mt': 'Target contribution (USD/loaded MT)'}


def build():
    r = ds.CargoRequest()
    e = ds.evaluate(r)
    status = e['input_status']
    inputs = [{'input': LABEL[k], 'field': k, 'value': getattr(r, k), 'label': 'ILLUSTRATIVE (invented round number, not observed)' if k != 'customs_entry_date' else
               'ILLUSTRATIVE date (the statutory duty rate in force on it is looked up, see next row)'} for k in LABEL]
    k = [i['field'] for i in inputs].index('customs_entry_date') + 1
    e0 = ds.evaluate(r)
    inputs.insert(k, {'input': 'Customs duty rate (AUD/litre)', 'field': 'customs_duty_rate_aud_per_litre', 'value': str(e0['duty']['rate_aud_per_litre']),
               'label': 'AUTHENTIC STATUTORY RATE in force on the entry date (ABF Customs Notice 2025/02, effective 2025-02-03); not an invented input'})
    for i in inputs:
        i['engine_evidence_status'] = status.get(i['field'], '')
    b = e['boundaries']
    f = lambda x, n=2: None if x is None else round(float(x), n)  # noqa: E731
    outputs = {
        'classification': e['classification'],
        'delivered_mt': f(e['delivered_mt'], 1),
        'duty_rate_aud_per_litre': e['duty']['rate_aud_per_litre'], 'duty_usd': f(e['duty']['duty_usd'], 0),
        'total_cost_usd': f(e['costs_usd']['total_cost_usd'], 0), 'revenue_ex_gst_usd': f(e['revenue_ex_gst_usd'], 0),
        'operating_contribution_usd_per_loaded_mt': f(e['operating_contribution_usd_per_loaded_mt']),
        'financing_adjusted_contribution_usd_per_loaded_mt': f(e['financing_adjusted_contribution_usd_per_loaded_mt']),
        'target_cleared': e['target_cleared'],
        'peak_funding_usd': f(e['peak_funding_usd'], 0), 'peak_day': e['peak_day'], 'funding_cost_usd': f(e['funding_cost_usd'], 0),
        'max_fob_usd_per_loaded_mt': f(b['max_fob_usd_per_loaded_mt']), 'max_freight_usd_per_loaded_mt': f(b['max_freight_usd_per_loaded_mt']),
        'min_sale_usd_per_delivered_mt': f(b['min_sale_usd_per_delivered_mt']), 'required_commercial_spread_cpl': f(b['required_commercial_spread_cpl'], 2),
        'peak_funding_usd_by_gst_mode': {k: f(v['peak_funding_usd'], 0) for k, v in e['gst_modes'].items()},
    }
    shocks = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items() if k in ('label', 'description', 'contribution_per_mt', 'delta_vs_base_per_mt', 'max_fob', 'target_cleared')}
              for s in ds.run_named_shocks(r)]
    grid = ds.heatmap(r, FOBS, FREIGHTS)
    return r, {'LABEL': 'ILLUSTRATIVE CARGO EXAMPLE. The commercial inputs are made-up round numbers; the customs duty rate is the real statutory rate. Not a quote, not market data, not a historical result.',
               'versions': e['versions'], 'inputs': inputs, 'outputs': outputs, 'named_shocks': shocks,
               'heatmap': {'fob_axis': FOBS, 'freight_axis': FREIGHTS, 'financing_adjusted_contribution_usd_per_loaded_mt': [[round(c, 2) for c in row] for row in grid]}}


def chart(r, data, out=OUT):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    grid = data['heatmap']['financing_adjusted_contribution_usd_per_loaded_mt']
    tgt = float(r.required_contribution_usd_per_loaded_mt)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    cs = ax.contourf(FOBS, FREIGHTS, grid, levels=[-1e9, tgt, 1e9], colors=['#f4d6d2', '#d6e8dd'], alpha=0.9)
    ax.contour(FOBS, FREIGHTS, grid, levels=[tgt], colors=['#7a1f16'], linewidths=2)
    ax.plot([float(r.fob_benchmark_usd_per_mt)], [float(r.freight_usd_per_loaded_mt)], 'o', color='#0b2a4a', ms=9, zorder=5)
    o = data['outputs']
    ax.annotate('Illustrative base case\nFOB 700, freight 20', (700, 20), (655, 48), fontsize=9, arrowprops=dict(arrowstyle='->'))
    ax.annotate(f"Boundary at freight 20:\nmax FOB {o['max_fob_usd_per_loaded_mt']:.0f}", (o['max_fob_usd_per_loaded_mt'], 20), (772, 38), fontsize=9, color='#7a1f16', ha='center', arrowprops=dict(arrowstyle='->', color='#7a1f16'))
    ax.text(786, 62, 'Does not\nclear', fontsize=9, color='#7a1f16', ha='center')
    ax.text(655, 63, 'Clears the target', fontsize=9, color='#1f5a3a')
    ax.text(0.5, 0.5, 'ILLUSTRATIVE', transform=ax.transAxes, ha='center', va='center', fontsize=48, color='red', alpha=0.12, rotation=20)
    ax.set_xlabel('Purchase FOB benchmark, USD/MT (illustrative)', labelpad=6); ax.set_ylabel('Freight, USD/loaded MT (illustrative)')
    ax.set_title('Illustrative cargo: decision boundary for the USD 10/MT target; other inputs at the base case', fontsize=9.5, loc='left')
    ax.text(0, -0.17, 'Commercial inputs are made-up round numbers; the customs duty rate is the real statutory rate. No AIP or other market data. Not a quote or a historical result.', transform=ax.transAxes, fontsize=7.5, color='#555')
    fig.savefig(out / 'fig_synthetic_decision_boundary.png', dpi=160, bbox_inches='tight')


def markdown(data):
    o, L = data['outputs'], data['LABEL']
    rows = '\n'.join(f"| {i['input']} | {i['value']} | {i['label'].split(' (')[0]} |" for i in data['inputs'])
    w = min(data['named_shocks'], key=lambda s: s['delta_vs_base_per_mt'])
    worst = f"The biggest single stress is '{w['label']}' ({w['delta_vs_base_per_mt']:+.2f} USD per loaded MT, target {'cleared' if w['target_cleared'] else 'not cleared'}). The sale and the duty are in AUD while the purchase is in USD, so currency moves matter most." if 'AUD' in w['label'] else f"The biggest single stress is '{w['label']}' ({w['delta_vs_base_per_mt']:+.2f} USD per loaded MT)."
    sh = '\n'.join(f"| {s['label']} | {s['contribution_per_mt']:.2f} | {s['delta_vs_base_per_mt']:+.2f} | {'Yes' if s['target_cleared'] else 'No'} |" for s in data['named_shocks'])
    return f"""# Illustrative cargo example (generated by the ATLAS engine)

> **{L}** The commercial inputs below (FOB, freight, sale price, FX, discount, funding rate, port and terminal allowance) are round numbers I made up, of a plausible size. They are not observed prices and are not copied from any dataset. **The one authentic input is the customs duty rate**, the statutory rate in force on the entry date (ABF Customs Notice 2025/02, effective 3 February 2025). Every output is the engine's result for these inputs. None of it is a quote or a historical result, and no AIP or other market data is used.

To regenerate: `python tools/synthetic_example.py` (writes to `build_output/`); `--update-docs` refreshes the committed copy. Versions: portfolio release {data['versions']['portfolio_release']}, model {data['versions']['model_version']}.

## 1. The question
Can a 35,000 MT Singapore to Sydney diesel cargo, bought at an illustrative FOB price and sold duty-paid into the Sydney wholesale market at an illustrative reference price, clear a USD 10 per loaded MT contribution target after freight, loss, port and terminal, customs duty, GST timing and financing? And how far can each input move before the answer flips?

## 2. Inputs
| Input | Value | Label |
|---|---|---|
{rows}

## 3. Model outputs for these inputs (all MODEL OUTPUT)
| Output | Value |
|---|---|
| Customs duty (statutory rate {o['duty_rate_aud_per_litre']} AUD/L) | USD {o['duty_usd']:,.0f} |
| Total cost incl. duty | USD {o['total_cost_usd']:,.0f} |
| Revenue ex GST | USD {o['revenue_ex_gst_usd']:,.0f} |
| Financing-adjusted contribution | USD {o['financing_adjusted_contribution_usd_per_loaded_mt']:.2f} per loaded MT (target 10: {'cleared' if o['target_cleared'] else 'not cleared'}) |
| Peak funding (import GST paid at entry) | USD {o['peak_funding_usd']:,.0f} on day {o['peak_day']} |
| Funding cost | USD {o['funding_cost_usd']:,.0f} |
| **Maximum FOB** that still meets the target | USD {o['max_fob_usd_per_loaded_mt']:.2f} per loaded MT |
| **Maximum freight** that still meets the target | USD {o['max_freight_usd_per_loaded_mt']:.2f} per loaded MT |
| **Minimum sale price** that still meets the target | USD {o['min_sale_usd_per_delivered_mt']:.2f} per delivered MT |
| Required commercial spread (what this cost stack, loss, financing and the target demand between the Singapore purchase price and the Sydney reference price, ex duty and GST) | {o['required_commercial_spread_cpl']:.2f} A cents per litre |

The three boundaries are solved by the engine and each is checked by substituting it back into the transaction (residuals of a few millionths of a dollar per loaded MT).

## 4. Decision-boundary chart
![Illustrative decision boundary](fig_synthetic_decision_boundary.png)

## 5. Coherent stress cases (no probabilities)
| Case | Contribution, USD per loaded MT | Change vs base | Target cleared |
|---|---|---|---|
{sh}

## 6. What to take from it
- The cargo clears the USD 10 target with some room, and the three boundaries show how much room there is on each axis.
- {worst}
- GST timing changes how much cash is tied up (peak funding), not what the cargo is worth.
- None of this says a real cargo would clear. A real deal needs an executable FOB price, freight, an offtake price, advice from a customs broker and the firm's own limits.

## 7. Dashboard
![Workbench screenshot (illustrative inputs)](dashboard_synthetic_example.png)
"""


def main():
    update = '--update-docs' in sys.argv
    out = DOCS if update else OUT
    out.mkdir(parents=True, exist_ok=True)
    r, data = build()
    js = json.dumps(data, indent=1, sort_keys=True, default=str) + '\n'
    committed = DOCS / 'synthetic_cargo_example.json'
    same = committed.exists() and json.loads(committed.read_text()) == json.loads(js)
    (out / 'synthetic_cargo_example.json').write_text(js)
    chart(r, data, out)
    (out / 'synthetic_cargo_example.md').write_text(markdown(data))
    print('synthetic example written to', out.relative_to(ROOT), '; max FOB', data['outputs']['max_fob_usd_per_loaded_mt'], 'contribution', data['outputs']['financing_adjusted_contribution_usd_per_loaded_mt'])
    print('identical to committed docs/examples JSON:' , 'YES' if same else 'NO (run with --update-docs to refresh)')


if __name__ == '__main__':
    main()
