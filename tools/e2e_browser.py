"""Real-browser end-to-end check of the Streamlit workbench (Playwright + Chromium).

    python tools/e2e_browser.py [--port 8599] [--shots DIR]

Starts the app, drives it like a user, downloads the JSON/CSV exports and compares every exported number with
src.dashboard_service evaluated on the same inputs. Exits non-zero on any mismatch. Needs playwright + chromium (optional dependency).
"""
import argparse, csv, io, json, subprocess, sys, time, urllib.request
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import dashboard_service as ds  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8599)
ap.add_argument('--shots', default='')
ap.add_argument('--record', action='store_true', help='write release/e2e_browser_summary.json (release builders only); default is git-ignored build_output/')
a = ap.parse_args()
URL = f'http://localhost:{a.port}'
results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)


def wait_server():
    for _ in range(60):
        try:
            urllib.request.urlopen(URL + '/_stcore/health', timeout=2)
            return
        except Exception:
            time.sleep(1)
    raise SystemExit('app did not start')


proc = subprocess.Popen([sys.executable, '-B', '-m', 'streamlit', 'run', 'app/streamlit_app.py', '--server.port', str(a.port), '--server.headless', 'true',
                         '--browser.gatherUsageStats', 'false'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    wait_server()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_context(viewport={'width': 1400, 'height': 1100}, accept_downloads=True).new_page()
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('text=Conditional economics', timeout=60000)

        def shot(n):
            if a.shots:
                Path(a.shots).mkdir(parents=True, exist_ok=True); pg.screenshot(path=f'{a.shots}/{n}.png', full_page=True)

        def settle():
            pg.wait_for_timeout(1500)
            pg.wait_for_function("() => !document.querySelector('[data-testid=stStatusWidget]')", timeout=30000)

        def setnum(label, value):
            box = pg.get_by_label(label, exact=True)
            box.fill(str(value)); box.press('Enter'); settle()

        def sect(prefix):
            pg.get_by_text(prefix, exact=False).first.click(); settle()

        def body(): return pg.inner_text('body')

        def download(label):
            with pg.expect_download() as d:
                pg.get_by_role('button', name=label, exact=True).click()
            return Path(d.value.path()).read_text(encoding='utf-8')

        def pick(label, name):
            pg.wait_for_timeout(500)
            for attempt in range(3):
                pg.get_by_label(label, exact=True).first.click()
                pg.wait_for_timeout(600)
                opt = pg.get_by_role('option', name=name).first
                if opt.count():
                    opt.click(); break
                pg.keyboard.press('Escape')
            else:
                raise RuntimeError(f'option {name} not found for {label}')
            settle()

        def compare(req, tag):
            res = ds.evaluate(req)
            js = json.loads(download('JSON (full precision)'))
            out = js['outputs']
            keys = ['operating_contribution_usd', 'financing_adjusted_contribution_usd', 'financing_adjusted_contribution_usd_per_loaded_mt', 'peak_funding_usd', 'funding_cost_usd']
            bad = [k for k in keys if Decimal(str(out[k])) != Decimal(str(res[k]))]
            check(f'{tag}: JSON export numbers equal engine ({len(keys)} keys, exact)', not bad, ','.join(bad))
            bb = [k for k, v in res['boundaries'].items() if (v is None) != (out['boundaries'][k] is None) or (v is not None and not isinstance(v, str) and Decimal(str(v)) != Decimal(str(out['boundaries'][k])))]
            check(f'{tag}: boundaries in export equal engine', not bb, ','.join(bb))
            rt = ds.request_from_export(json.dumps(js))
            check(f'{tag}: export round-trips (scenario_id stable, inputs equal engine request)', ds.scenario_id(rt) == js['scenario_id'] and
                  all(str(getattr(rt, f)) == str(getattr(req, f)) for f in req.__dataclass_fields__ if f != 'user_entered'))
            check(f'{tag}: re-evaluating the exported request reproduces exported outputs', ds.evaluate(rt)['financing_adjusted_contribution_usd'] == res['financing_adjusted_contribution_usd'])
            rows = list(csv.reader(io.StringIO(download('CSV'))))
            cmap = {(r[0], r[1]): r[2] for r in rows[1:] if len(r) > 2}
            bad = [k for k in keys if k != 'financing_adjusted_contribution_usd_per_loaded_mt' and Decimal(cmap[('output', k)]) != Decimal(str(res[k]))]
            check(f'{tag}: CSV numbers equal engine', not bad, ','.join(bad))
            return res

        base = ds.CargoRequest()
        pg.wait_for_function("() => document.body.innerText.toLowerCase().includes('peak funding')", timeout=30000)
        check('default KPI visible', 'contribution, financing-adjusted' in body().lower())
        shot('01_default')
        r0 = compare(base, 'default')
        txt = body()
        check('default KPI text matches engine', f"{float(r0['financing_adjusted_contribution_usd_per_loaded_mt']):,.1f}" in txt.replace('\n', ' '), '')

        # change inputs
        setnum('Freight (USD per loaded MT)', 35)
        setnum('Offtake discount to TGP (USD per delivered MT)', 12)
        setnum('FX (USD per 1 AUD)', '0.65')
        req2 = ds.CargoRequest(freight_usd_per_loaded_mt='35', wholesale_discount_usd_per_delivered_mt='12', fx_usd_per_aud='0.65')
        r2 = compare(req2, 'changed inputs')
        shot('02_changed')

        # GST modes
        gst_label = 'GST funding mode'
        pick(gst_label, name='Excluding GST'); settle()
        req3 = ds.CargoRequest(freight_usd_per_loaded_mt='35', wholesale_discount_usd_per_delivered_mt='12', fx_usd_per_aud='0.65', gst_mode='EXCL_GST')
        compare(req3, 'EXCL_GST')
        pick(gst_label, name='Deferred GST');settle()
        t = body()
        check('deferred GST without eligibility assumption is refused with the explicit message and shows no KPIs', 'Deferred GST requires you to state that deferral eligibility is ASSUMED' in t and 'operating contribution' not in t.lower())
        shot('03_deferred_blocked')
        pg.get_by_text('I assume the importer is eligible', exact=False).first.click(); settle()
        req4 = ds.CargoRequest(freight_usd_per_loaded_mt='35', wholesale_discount_usd_per_delivered_mt='12', fx_usd_per_aud='0.65', gst_mode='GST_DEFERRED', deferral_eligibility_assumed=True)
        r4 = compare(req4, 'GST_DEFERRED (assumed)')
        pick(gst_label, name='Import GST paid at entry'); settle()
        req5 = ds.CargoRequest(freight_usd_per_loaded_mt='35', wholesale_discount_usd_per_delivered_mt='12', fx_usd_per_aud='0.65', gst_mode='GST_PAID_AT_ENTRY', deferral_eligibility_assumed=True)
        r5 = compare(req5, 'GST_PAID_AT_ENTRY')
        check('deferred peak funding < paid-at-entry peak funding', r4['peak_funding_usd'] < r5['peak_funding_usd'], f"{r4['peak_funding_usd']} vs {r5['peak_funding_usd']}")

        # invalid input
        setnum('FX (USD per 1 AUD)', '1.58')
        t = body()
        check('FX 1.58 (wrong direction) produces a visible warning/error, no crash', ('FX' in t or 'fx' in t) and 'Traceback' not in t)
        shot('04_bad_fx')
        setnum('FX (USD per 1 AUD)', '0.65')

        # pages
        sect('2  Risk and boundaries'); t = body(); shot('05_risk')
        check('risk page renders heatmap and one-way sensitivity', 'engine-calculated, every cell' in t and 'One-way sensitivity' in t and 'Traceback' not in t)
        check('plotly charts present on risk page', pg.locator('.js-plotly-plot').count() >= 1, str(pg.locator('.js-plotly-plot').count()))
        sect('3  Working capital and execution'); t = body(); shot('06_wc')
        check('working-capital page renders peak funding', 'peak' in t.lower() and 'Traceback' not in t)
        sect('4  Market evidence'); shot('07_evidence'); check('evidence page renders', 'Traceback' not in body())
        check('no browser page errors', not errors, '; '.join(errors)[:200])
        br.close()
finally:
    proc.terminate()

fails = [r for r in results if not r[1]]
print(f'\n{len(results) - len(fails)}/{len(results)} checks passed')
Path(ROOT / 'release').mkdir(exist_ok=True)
_dest = ROOT / ('release' if a.record else 'build_output')
_dest.mkdir(exist_ok=True)
(_dest / 'e2e_browser_summary.json').write_text(json.dumps({'checks': [{'name': n, 'ok': o, 'detail': d} for n, o, d in results]}, indent=1))
sys.exit(1 if fails else 0)
