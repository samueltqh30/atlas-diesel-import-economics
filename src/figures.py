"""Publication figures. Every plotted number is read from validated output files in
data/processed (rebuilt by src.rebuild_all); nothing is typed in here.

    python -m src.figures      ->  docs/figures/*.png and *.pdf
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

P = Path('data/processed')
OUT = Path('docs/figures')
BLUE, ORANGE, GREY, RED = '#1f5fa8', '#d9822b', '#8a8f98', '#b3342f'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.alpha': .25, 'figure.dpi': 110})


def _save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ('png', 'pdf'):
        fig.savefig(OUT / f'{name}.{ext}', bbox_inches='tight', dpi=200)
    plt.close(fig)


def fig_schematic():
    fig, ax = plt.subplots(figsize=(7.4, 2.7)); ax.axis('off'); ax.set_xlim(0, 100); ax.set_ylim(0, 40)
    def box(x, w, txt, col='#eef2f7', y=18, h=14):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=col, ec='#556', lw=.8)); ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', fontsize=7.2)
    box(1, 19, 'Singapore\nGasoil 10 ppm\nFOB price\n(benchmark + premium)'); box(24, 17, 'Freight +\ninsurance\n(loaded MT)')
    box(45, 17, 'Discharge Sydney\nloss; terminal;\nwharfage; port'); box(66, 14, 'Customs duty\n(A$/L, fixed)\nGST 10%'); box(84, 15, 'Sale at TGP\nless discount\n(delivered MT)')
    for x in (20, 41, 62, 80): ax.annotate('', xy=(x + 3.8, 25), xytext=(x, 25), arrowprops=dict(arrowstyle='->', color='#556'))
    ax.annotate('', xy=(99, 12), xytext=(1, 12), arrowprops=dict(arrowstyle='<->', color=BLUE))
    ax.text(50, 6.2, 'Observed benchmark spread: Sydney TGP (ex-GST, ex-duty) minus ACCC Gasoil 10 ppm. Bundles every item above plus margin and basis.', ha='center', fontsize=7, color=BLUE)
    ax.text(50, 36, 'Required commercial spread = costs + loss + financing + target contribution (transaction-specific, from the validated bridge)', ha='center', fontsize=7, color=ORANGE)
    _save(fig, 'fig0_transaction_schematic')


def fig_spread():
    d = json.loads(Path(P / 'observed_vs_required_spread.json').read_text())
    q = sorted(d['quarterly'], key=lambda r: r['quarter'])
    ns = {s['id']: s for s in json.loads(Path(P / 'named_scenarios.json').read_text())['scenarios']}
    x = list(range(len(q))); lab = [r['quarter'] for r in q]
    o0 = [r['observed']['lag_0d']['spread_cpl'] for r in q]
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    for lag, st_ in (('lag_7d', ':'), ('lag_11d', '--')):
        ax.plot(x, [r['observed'][lag]['spread_cpl'] for r in q], color=BLUE, lw=.8, ls=st_, alpha=.6,
                label=f'Sensitivity: Sydney window shifted {lag[4:-1]} days')
    ax.plot(x, o0, color=BLUE, lw=1.8)
    direct = [r['gasoil_obs_type'] == 'direct' for r in q]
    ax.scatter([i for i in x if direct[i]], [o0[i] for i in x if direct[i]], color=BLUE, zorder=3, label='Observed spread, same quarter (ACCC value read directly)')
    ax.scatter([i for i in x if not direct[i]], [o0[i] for i in x if not direct[i]], facecolor='white', edgecolor=BLUE, lw=1.4, zorder=3, label='Observed spread, same quarter (ACCC value derived)')
    for sid, col, lab_ in (('S_full_cost', RED, 'Required: full-cost stress'), ('S_freight_port', ORANGE, 'Required: tight freight + port delay'), ('S_base', GREY, 'Required: base stack')):
        qq_ = sorted(ns[sid]['quarters'], key=lambda z: z['quarter'])
        y = [qq['required_cpl'] for qq in qq_]
        qs = [qq['quarter'] for qq in qq_]
        ax.plot([lab.index(t) for t in qs], y, color=col, lw=1.6, label=lab_)
    ax.set_xticks(x); ax.set_xticklabels(lab, rotation=45, ha='right')
    ax.set_ylabel('A cents per litre (ex-GST, ex-duty)'); ax.set_ylim(0, 24)
    ax.set_title('Observed Sydney TGP minus ACCC Gasoil 10 ppm vs. spread required by named cost stacks', fontsize=9.5, loc='left')
    ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.27), ncol=2, frameon=False)
    _save(fig, 'fig1_observed_vs_required_spread')


def fig_tornado():
    t = json.loads(Path(P / 'required_spread_tornado.json').read_text())
    cfg = {i['id']: i for i in json.loads(Path('config/assumptions.json').read_text())['cost_stack']}
    items = sorted(t['items'], key=lambda i: i['swing_cpl'])
    b = t['base_required_cpl']
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    for k, it in enumerate(items):
        c = cfg.get(it['item'].replace(' ', '_'), {})
        col = RED if it['evidence_level'] == 'E' else BLUE
        ax.plot([it['required_cpl_at_low'], it['required_cpl_at_high']], [k, k], color=col, lw=5, alpha=.45, solid_capstyle='butt')
        ax.plot([b], [k], 'o', color='k', ms=3.5)
        ax.text(max(it['required_cpl_at_high'], b) + .12, k, f"{it['low']:g} / {it['base']:g} / {it['high']:g}  {c.get('unit', '')}", va='center', fontsize=7)
    ax.set_yticks(range(len(items))); ax.set_yticklabels([f"{i['item'].replace('_', ' ')} [{i['evidence_level']}]" for i in items], fontsize=8)
    ax.set_xlim(6.5, 16.5); ax.set_xlabel(f'Required spread, A cpl (dot = base {b:.1f}); bar = item at its low and high bound, all others at base')
    ax.set_title('One-at-a-time ranges for 2025Q3. Bounds are scenario ranges, not confidence intervals.\nLabels: low / base / high. [D] industry-supported hypothesis, [E] unsupported placeholder', fontsize=9, loc='left')
    _save(fig, 'fig2_required_spread_range_by_item')


def fig_funding():
    g = json.loads(Path(P / 'gst_scenarios.json').read_text())['scenarios']
    k0, k1, k2 = list(g)
    s0, s1 = g[k0]['cumulative_cash_by_category_at_peak_usd'], g[k1]['cumulative_cash_by_category_at_peak_usd']
    cats = [('product', 'Product (illustrative FOB)', BLUE), ('freight_insurance', 'Freight + insurance', GREY),
            ('duty', 'Customs duty (cost)', RED), ('port_other_fixed', 'Port, other, fixed', '#6fa8a0'), ('import_gst_paid', 'Import GST (recoverable)', ORANGE)]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.4, 3.2), gridspec_kw={'width_ratios': [2.3, 1]})
    for row, (name, d) in enumerate([('Deferred GST', s0), ('GST paid at entry', s1)]):
        left = 0
        for key, label, col in cats:
            v = -float(d.get(key, 0)) / 1e6
            if v:
                ax.barh(row, v, left=left, color=col, label=label)
                if v > 2: ax.text(left + v / 2, row, f'{v:.1f}', ha='center', va='center', color='white', fontsize=8)
                left += v
        ax.text(left + .4, row, f'{left:.1f}', va='center', fontsize=8)
    ax.set_yticks([0, 1]); ax.set_yticklabels(['Deferred GST', 'GST paid at entry'])
    ax.set_xlabel('Peak funding, USD million (cash, not cost)'); ax.set_xlim(0, 50); ax.grid(axis='y', alpha=0)
    h, l = ax.get_legend_handles_labels(); seen = dict(zip(l, h))
    ax.legend(seen.values(), seen.keys(), fontsize=6.5, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.24), ncol=2)
    c0, c1 = float(g[k0]['funding_cost_usd']) / 1e3, float(g[k1]['funding_cost_usd']) / 1e3
    bx.bar(['Deferred', 'At entry'], [c0, c1], color=[BLUE, ORANGE]); bx.set_ylim(0, 300)
    for i, v in enumerate((c0, c1)): bx.text(i, v + 6, f'{v:.0f}', ha='center', fontsize=8)
    bx.set_ylabel('Financing cost, USD thousand'); bx.set_title('Economic cost (6%, hypothetical timing)', fontsize=7.5)
    gst_m = -float(s1.get('import_gst_paid', 0)) / 1e6
    fig.suptitle(f'GST changes liquidity by \\${gst_m:.1f}m but financing cost by about \\${c1 - c0:.1f}k (45-day credit case); duty is the large non-recoverable item', fontsize=8.5, x=0.01, ha='left')
    _save(fig, 'fig3_peak_funding')


def fig_indexation():
    e = json.loads(Path(P / 'duty_indexation_exposure.json').read_text())['indexation_steps']
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.bar([s['effective_date'] for s in e], [s['extra_duty_per_35kt_cargo_usd'] / 1e3 for s in e], color='white', edgecolor=GREY, hatch='///')
    for i, s in enumerate(e):
        ax.text(i, s['extra_duty_per_35kt_cargo_usd'] / 1e3 + 8, f"+{s['step_cpl']:.1f} cpl", ha='center', fontsize=8)
    ax.set_ylabel('USD thousand per 35 kt cargo')
    ax.set_title('CONDITIONAL SCENARIO, not an observed opportunity: extra duty if the entry-date rate applies\nafter a price fixed up to 7 days earlier (entry timing, s 132 and dutiable quantity unverified)', fontsize=8.5, loc='left')
    plt.setp(ax.get_xticklabels(), rotation=30, ha='right')
    _save(fig, 'fig4_duty_indexation_exposure')


def main():
    for f in (fig_schematic, fig_spread, fig_tornado, fig_funding, fig_indexation):
        f()
    print('figures written to', OUT)


if __name__ == '__main__':
    main()
