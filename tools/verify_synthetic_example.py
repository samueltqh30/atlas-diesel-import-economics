"""Independent re-derivation of the synthetic example from first principles (does NOT import src.*).

    python tools/verify_synthetic_example.py      # exits non-zero if any displayed figure disagrees with the arithmetic

Reads docs/examples/synthetic_cargo_example.json and config/diesel_duty_2023_2025.csv, then recomputes the cost stack,
duty, revenue, GST, the cash ledger (simple ACT/365 interest on negative balances), the three boundaries (by bisection)
and a sample of heat-map cells and stress cases, and compares them with the committed example.
"""
import csv
import json
import sys
from datetime import date
from decimal import Decimal as D
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
ex = json.loads((ROOT / 'docs/examples/synthetic_cargo_example.json').read_text())
IN = {i['field']: i['value'] for i in ex['inputs']}
base = {k: (int(v) if k.endswith('_day') else v) for k, v in IN.items()}
base.update(dict(fob_premium_usd_per_mt='0', density_15_kg_per_litre='0.835', product_payment_day=0, freight_payment_day=3, customs_payment_day=14,
                 sale_receipt_day=40, import_gst_credit_day=45, sales_gst_remit_day=60, wholesale_discount_usd_per_delivered_mt=IN['wholesale_discount_usd_per_delivered_mt']))


def duty_rate(entry):
    d = date.fromisoformat(entry)
    best = None
    for row in csv.DictReader(open(ROOT / 'config/diesel_duty_2023_2025.csv')):
        keys = list(row)
        eff = date.fromisoformat(row[next(k for k in keys if 'effective' in k.lower() and 'from' in k.lower())][:10])
        rate = D(row[next(k for k in keys if 'aud' in k.lower() and 'litre' in k.lower())])
        if eff <= d and (best is None or eff > best[0]):
            best = (eff, rate)
    return best[1]


def run(p):
    g = lambda k: D(str(p[k]))  # noqa: E731
    loaded = g('loaded_mt'); deliv = loaded * (1 - g('loss_fraction')); litres = deliv * 1000 / g('density_15_kg_per_litre')
    rate = duty_rate(p['customs_entry_date']); duty = rate * litres * g('fx_usd_per_aud')
    product = loaded * (g('fob_benchmark_usd_per_mt') + g('fob_premium_usd_per_mt')); freight = loaded * g('freight_usd_per_loaded_mt')
    ins = loaded * g('insurance_usd_per_loaded_mt'); port = deliv * (g('port_usd_per_delivered_mt') + g('terminal_usd_per_delivered_mt'))
    other = loaded * g('other_usd_per_loaded_mt'); fixed = g('fixed_voyage_usd')
    total = product + freight + ins + port + other + fixed + duty
    sale = g('tgp_aud_per_litre_ex_gst') * 1000 / g('density_15_kg_per_litre') * g('fx_usd_per_aud') - g('wholesale_discount_usd_per_delivered_mt')
    revenue = sale * deliv
    voti = product + freight + ins + duty                      # customs value + international freight/insurance + duty (GST Act s13-20)
    gst_in = voti / 10; gst_out = revenue / 10
    ev = [(p['product_payment_day'], -product), (p['freight_payment_day'], -(freight + ins)), (p['customs_payment_day'], -duty),
          (p['customs_payment_day'], -(port + other + fixed)), (p['customs_payment_day'], -gst_in), (p['sale_receipt_day'], revenue),
          (p['sale_receipt_day'], gst_out), (p['import_gst_credit_day'], gst_in), (p['sales_gst_remit_day'], -gst_out)]
    bal = D(0); peak = D(0); interest = D(0); prev = 0
    for day in sorted({d for d, _ in ev}):
        interest += max(-bal, D(0)) * g('funding_rate') * (day - prev) / 365
        bal += sum(a for d, a in ev if d == day); peak = max(peak, -bal); prev = day
    op = revenue - total
    return dict(duty=duty, total=total, revenue=revenue, op=op, fin=op - interest, peak=peak, interest=interest, sale=sale, deliv=deliv, loaded=loaded)


def contrib(**ch):
    p = dict(base); p.update({k: str(v) for k, v in ch.items()})
    r = run(p); return r['fin'] / r['loaded']


def solve(f, lo, hi, tgt):
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(mid) - tgt) * (f(lo) - tgt) > 0: lo = mid
        else: hi = mid
    return (lo + hi) / 2


bad = []
def chk(name, mine, shown, tol):
    ok = abs(float(mine) - float(shown)) <= tol
    print(('OK   ' if ok else 'FAIL ') + f'{name}: independent {float(mine):.4f} vs shown {float(shown):.4f}')
    if not ok: bad.append(name)


o = ex['outputs']; r0 = run(base); tgt = D(base['required_contribution_usd_per_loaded_mt'])
chk('statutory duty rate AUD/L', duty_rate(base['customs_entry_date']), o['duty_rate_aud_per_litre'], 1e-9)
chk('duty USD', r0['duty'], o['duty_usd'], 1)
chk('total cost USD', r0['total'], o['total_cost_usd'], 1)
chk('revenue ex GST USD', r0['revenue'], o['revenue_ex_gst_usd'], 1)
chk('financing-adjusted contribution per loaded MT', r0['fin'] / r0['loaded'], o['financing_adjusted_contribution_usd_per_loaded_mt'], 0.01)
chk('operating contribution per loaded MT', r0['op'] / r0['loaded'], o['operating_contribution_usd_per_loaded_mt'], 0.01)
chk('peak funding USD', r0['peak'], o['peak_funding_usd'], 1)
chk('funding cost USD', r0['interest'], o['funding_cost_usd'], 1)
chk('max FOB', solve(lambda x: contrib(fob_benchmark_usd_per_mt=x), D(300), D(1500), tgt), o['max_fob_usd_per_loaded_mt'], 0.01)
chk('max freight', solve(lambda x: contrib(freight_usd_per_loaded_mt=x), D(0), D(300), tgt), o['max_freight_usd_per_loaded_mt'], 0.01)
# minimum sale price: sale price that gives the target (delivered-MT basis)
def with_sale(s):
    p = dict(base); p['wholesale_discount_usd_per_delivered_mt'] = str(D(base['tgp_aud_per_litre_ex_gst']) * 1000 / D('0.835') * D(base['fx_usd_per_aud']) - s)
    r = run(p); return r['fin'] / r['loaded']
chk('min sale price per delivered MT', solve(with_sale, D(500), D(2500), tgt), o['min_sale_usd_per_delivered_mt'], 0.01)
H = ex['heatmap']; grid = H['financing_adjusted_contribution_usd_per_loaded_mt']
for (i, j) in [(0, 0), (3, 7), (6, 10), (12, 16), (8, 4), (12, 0), (0, 16)]:
    chk(f'heat-map cell freight={H["freight_axis"][i]} FOB={H["fob_axis"][j]}', contrib(fob_benchmark_usd_per_mt=H['fob_axis'][j], freight_usd_per_loaded_mt=H['freight_axis'][i]), grid[i][j], 0.01)
aud = next(s for s in ex['named_shocks'] if s['label'].startswith('AUD'))
chk("stress 'AUD down 10%' contribution", contrib(fx_usd_per_aud=D(base['fx_usd_per_aud']) * D('0.9')), aud['contribution_per_mt'], 0.01)
chk('stress target cleared flag agrees with contribution (AUD)', int(contrib(fx_usd_per_aud=D(base['fx_usd_per_aud']) * D('0.9')) >= tgt), int(aud['target_cleared']), 0)
print('ALL AGREE' if not bad else 'DISAGREEMENTS: ' + ', '.join(bad))
sys.exit(1 if bad else 0)
