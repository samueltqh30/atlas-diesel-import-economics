"""Independent re-derivation (not importing src engines) of: duty gearing, the 2023->2025
threshold decomposition, and the GST funding totals. Reads outputs only for TGP/duty/FX
inputs and recomputes the algebra from the stated formula."""
import csv, json, statistics as st
from collections import defaultdict

rows = [r for r in csv.DictReader(open('data/processed/d2_fob_thresholds.csv')) if r['scenario'] == 'base']
L, loss, fr, ins, port, oth, fixed = 35000.0, 0.0015, 20.0, 1.5, 4.0, 3.0, 50000.0
term, disc, tgt, r, d = 12.0, 8.0, 10.0, 0.06, 30
D = L * (1 - loss)
by = defaultdict(list)
for x in rows:
    P = float(x['sydney_tgp_usd_per_delivered_mt_ex_gst_reference']); du = float(x['duty_usd_per_delivered_mt_assumed'])
    num = D * (P - disc) - D * du - (L * (fr + ins + oth) + D * (port + term) + fixed) - tgt * L
    fob = num / (L * (1 + r * d / 365))
    assert abs(fob - float(x['max_fob_usd_per_loaded_mt_scenario'])) < 0.01, (x['week_ending_friday'], fob)
    by[x['week_ending_friday'][:4]].append((P, du, fob, num))
res = {}
for y, v in by.items():
    P, du, fob, num = (st.mean(c) for c in zip(*v))
    res[y] = dict(P=P, duty=du, fob=fob, share=du / P, eps_simple=1 / (1 - du / P), eps_full=D * P / num)
for y in sorted(res): print(y, {k: round(v, 3) for k, v in res[y].items()})
a, b = res['2023'], res['2025']
k = D / (L * (1 + r * d / 365))
dP, ddu, dfob = b['P'] - a['P'], b['duty'] - a['duty'], b['fob'] - a['fob']
print('TGP chg %.1f%%  fob chg %.1f%%' % (100 * dP / a['P'], 100 * dfob / a['fob']))
print('fob change USD/MT', round(dfob, 1), '= TGP part', round(k * dP, 1), '+ duty part', round(-k * ddu, 1), 'check', round(k * dP - k * ddu, 1))
print('duty USD/MT 2023 %.1f 2025 %.1f ; A$/L 0.480->0.511 but AUD/USD fell' % (a['duty'], b['duty']))
print('ratio of % moves', round((dfob / a['fob']) / (dP / a['P']), 2))
g = json.load(open('data/processed/gst_scenarios.json'))
s = g['scenarios']
print('peak S0/S1', s['S0_excl_all_gst (legacy headline)']['peak_funding_usd'], s['S1_import_gst_at_entry_full_tax_ledger']['peak_funding_usd'])
