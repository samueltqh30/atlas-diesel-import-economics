"""Independent reconstruction of ATLAS valuation for selected Fridays.

Deliberately imports NOTHING from the ATLAS repo. Inputs are read from the
raw source files; duty rates are keyed by me from the ABF customs notices
(ACN 2022/41, 2023/03, 2023/33, 2024/02, 2024/29, 2025/02, 2025/19).
Uses floats + bisection (no closed form reuse) for the cash-ledger solves.
"""
import datetime as dt
import sys
import pandas as pd

from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[2]) + '/'  # needs the private tree (data/raw)

# ---- duty table keyed from ABF notices (rate A$/L, effective date) ----
DUTY = [(dt.date(2022, 9, 29), 0.460), (dt.date(2023, 2, 1), 0.477),
        (dt.date(2023, 8, 1), 0.488), (dt.date(2024, 2, 5), 0.496),
        (dt.date(2024, 8, 5), 0.506), (dt.date(2025, 2, 3), 0.508),
        (dt.date(2025, 8, 4), 0.516)]


def duty_on(day):
    rate = None
    for eff, r in DUTY:
        if day >= eff:
            rate = r
    return rate


# ---- raw data ----
aip = pd.read_excel(ROOT + 'data/raw/AIP_TGP_Data_11-Dec-2026.xlsx', sheet_name='Diesel TGP')
aip.columns = ['date', 'Sydney', 'Melbourne', 'Brisbane', 'Adelaide', 'Perth', 'Darwin', 'Hobart', 'National']
aip['date'] = pd.to_datetime(aip['date']).dt.date
fx = pd.read_csv(ROOT + 'data/raw/audusd_daily.csv', parse_dates=['date'])
fx['date'] = fx['date'].dt.date
sofr = pd.read_csv(ROOT + 'data/raw/sofr_nyfed_daily_original.csv')
sofr['d'] = pd.to_datetime(sofr['Effective Date'], format='%m/%d/%Y').dt.date


def week_mean_tgp(friday):
    mon = friday - dt.timedelta(days=4)
    sub = aip[(aip.date >= mon) & (aip.date <= friday)]
    return sub.Sydney.mean(), len(sub)


def fx_on_or_before(day):
    sub = fx[fx.date <= day].sort_values('date')
    r = sub.iloc[-1]
    return float(r.audusd_usd_per_aud), r.date


def sofr_before(day):
    sub = sofr[sofr.d < day].sort_values('d')
    r = sub.iloc[-1]
    return float(r['Rate (%)']), r.d


# ---- scenario (ATLAS defaults, restated by me from config/bridge_scenarios.json base) ----
P = dict(L=35000.0, loss=0.0015, freight=20.0, ins=1.5, port=4.0, other=3.0,
         fixed=50000.0, terminal=12.0, disc=8.0, target_pm=10.0, r=0.06, days=30,
         rho=0.835)


def bridge(friday, **ov):
    p = {**P, **ov}
    c, n = week_mean_tgp(friday)
    f, fxd = fx_on_or_before(friday)
    d = duty_on(friday)
    ex = c / 100.0 / 1.10                     # A$/L ex GST
    tgp_usd_mt = ex * 1000 / p['rho'] * f
    duty_usd_mt = d * 1000 / p['rho'] * f
    sale = tgp_usd_mt - p['disc']
    deliv = p['L'] * (1 - p['loss'])
    duty_tot = deliv * duty_usd_mt

    def contribution(fob):
        prod = p['L'] * fob
        cost = (prod + p['L'] * (p['freight'] + p['ins'] + p['other'])
                + deliv * (p['port'] + p['terminal']) + p['fixed']
                + prod * p['r'] * p['days'] / 365 + duty_tot)
        return deliv * sale - cost

    target = p['L'] * p['target_pm']
    lo, hi = 0.0, 5000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if contribution(mid) >= target:
            lo = mid
        else:
            hi = mid
    return dict(friday=friday, tgp_cents_incl_gst=c, n_obs=n, fx=f, fx_date=fxd, duty=d,
                tgp_ex_gst=ex, tgp_usd_mt=tgp_usd_mt, duty_usd_mt=duty_usd_mt,
                sale_usd_mt=sale, duty_total_usd=duty_tot, max_fob=lo)


def ledger_interest(events, rate):
    """events: list of (day, amount). Interest on negative balance only, ACT/365, simple."""
    tot = {}
    for d, a in events:
        tot[d] = tot.get(d, 0.0) + a
    days = sorted(tot)
    bal = 0.0; peak = 0.0; interest = 0.0; prev = days[0]
    for d in days:
        interest += max(-bal, 0.0) * rate * (d - prev) / 365
        bal += tot[d]; peak = max(peak, -bal); prev = d
    return interest, peak, bal


def ledger_decision(friday, entry_rate=None, fx_override=None, **ov):
    """Full cash-ledger decision boundaries (ATLAS E3.5 semantics, restated by me)."""
    p = {**dict(P, funding=0.06, pay_prod=0, pay_fr=3, pay_cus=14, rec=40), **ov}
    c, n = week_mean_tgp(friday)
    f, _ = fx_on_or_before(friday)
    if fx_override:
        f = fx_override
    d = entry_rate if entry_rate is not None else duty_on(friday)
    ex = c / 100.0 / 1.10
    tgp_usd_mt = ex * 1000 / p['rho'] * f
    deliv = p['L'] * (1 - p['loss'])
    litres = round(deliv * 1000 / p['rho'])            # whole litres
    duty_usd = round(litres * d * f, 2)

    def net(fob, freight, sale):
        ev = [(p['pay_prod'], -p['L'] * fob),
              (p['pay_fr'], -p['L'] * (freight + p['ins'])),
              (p['pay_cus'], -duty_usd),
              (p['pay_cus'], -(deliv * (p['port'] + p['terminal']) + p['L'] * p['other'] + p['fixed'])),
              (p['rec'], deliv * sale)]
        i, pk, bal = ledger_interest(ev, p['funding'])
        return bal - i, pk, i

    sale0 = tgp_usd_mt - p['disc']
    target = p['target_pm'] * p['L']

    def solve(var):
        lo, hi = 0.0, 6000.0
        for _ in range(200):
            mid = (lo + hi) / 2
            args = dict(fob=700.0, freight=20.0, sale=sale0)
            args[var] = mid
            v = net(**args)[0]
            ok = v >= target
            if var == 'sale':
                if ok: hi = mid
                else: lo = mid
            else:
                if ok: lo = mid
                else: hi = mid
        return lo if var != 'sale' else hi

    return dict(friday=friday, sale_usd_mt=sale0, duty_usd=duty_usd, litres=litres,
                max_fob=solve('fob'), max_freight=solve('freight'),
                min_sale_at_700_20=solve('sale'))


if __name__ == '__main__':
    fridays = [dt.date(2023, 6, 2), dt.date(2024, 8, 9), dt.date(2025, 2, 7)]
    for fr in fridays:
        b = bridge(fr)
        print('\n=== FOB-only bridge', fr, '===')
        for k, v in b.items():
            print(f'  {k:22s} {v}')
        s, sd = sofr_before(fr)
        print(f'  SOFR (strictly-before Friday): {s}% effective {sd}')
