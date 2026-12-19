import json
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from src import dashboard_service as ds
from src.dashboard_service import CargoRequest, InputError, evaluate, contribution_per_mt
from src.diesel_duty import lookup

D = Decimal
BASE = CargoRequest()


def independent_operating(r: CargoRequest):
    """Re-derivation from first principles: shares no code with the engines."""
    loaded, loss, rho, fx = D(r.loaded_mt), D(r.loss_fraction), D(r.density_15_kg_per_litre), D(r.fx_usd_per_aud)
    delivered = loaded * (1 - loss)
    sale = D(r.tgp_aud_per_litre_ex_gst) * 1000 * fx / rho - D(r.wholesale_discount_usd_per_delivered_mt)
    litres = (delivered * 1000 / rho).quantize(D('1'), rounding=ROUND_HALF_UP)
    rate = lookup(r.customs_entry_date).rate_aud_per_litre
    duty = (litres * D(str(rate)) * fx).quantize(D('0.01'), rounding=ROUND_HALF_UP)
    fob = D(r.fob_benchmark_usd_per_mt) + D(r.fob_premium_usd_per_mt)
    cost = (loaded * (fob + D(r.freight_usd_per_loaded_mt) + D(r.insurance_usd_per_loaded_mt) + D(r.other_usd_per_loaded_mt))
            + delivered * (D(r.port_usd_per_delivered_mt) + D(r.terminal_usd_per_delivered_mt)) + D(r.fixed_voyage_usd) + duty)
    revenue = delivered * sale
    voti = loaded * fob + duty + loaded * (D(r.freight_usd_per_loaded_mt) + D(r.insurance_usd_per_loaded_mt))
    return {'contribution': revenue - cost, 'duty': duty, 'sale': sale, 'revenue': revenue, 'voti': voti}


class KnownAnswers(unittest.TestCase):
    def test_01_base_matches_independent_derivation(self):
        e, ind = evaluate(BASE), independent_operating(BASE)
        self.assertLess(abs(e['operating_contribution_usd'] - ind['contribution']), D('0.5'))
        self.assertEqual(e['duty']['duty_usd'], ind['duty'])
        self.assertLess(abs(e['sale_usd_per_delivered_mt_derived'] - ind['sale']), D('0.0001'))

    def test_02_high_freight_exact_delta(self):
        d = evaluate(BASE)['operating_contribution_usd'] - evaluate(replace(BASE, freight_usd_per_loaded_mt='60'))['operating_contribution_usd']
        self.assertEqual(d, D(40) * D(35000))

    def test_03_lower_offtake_exact_delta(self):
        r2 = replace(BASE, wholesale_discount_usd_per_delivered_mt='25')
        d = evaluate(BASE)['operating_contribution_usd'] - evaluate(r2)['operating_contribution_usd']
        self.assertLess(abs(d - D(17) * D(35000) * D('0.9985')), D('0.0001'))

    def test_04_fx_shock_matches_independent(self):
        r2 = replace(BASE, fx_usd_per_aud='0.567')
        e, ind = evaluate(r2), independent_operating(r2)
        self.assertLess(abs(e['operating_contribution_usd'] - ind['contribution']), D('0.5'))
        self.assertLess(e['operating_contribution_usd'], evaluate(BASE)['operating_contribution_usd'])

    def test_05_duty_date_boundary(self):
        before = lookup('2025-02-02')
        after = lookup('2025-02-03')
        self.assertNotEqual(before.rate_aud_per_litre, after.rate_aud_per_litre)
        a = evaluate(replace(BASE, customs_entry_date='2025-02-02'))
        b = evaluate(replace(BASE, customs_entry_date='2025-02-03'))
        self.assertEqual(a['duty']['rate_aud_per_litre'], D(str(before.rate_aud_per_litre)))
        self.assertEqual(b['duty']['rate_aud_per_litre'], D(str(after.rate_aud_per_litre)))
        self.assertEqual(b['duty']['duty_usd'], independent_operating(replace(BASE, customs_entry_date='2025-02-03'))['duty'])

    def test_06_paid_vs_deferred_gst(self):
        e = evaluate(BASE)
        paid, defd, excl = (e['gst_modes'][m] for m in ('GST_PAID_AT_ENTRY', 'GST_DEFERRED', 'EXCL_GST'))
        ind = independent_operating(BASE)
        self.assertLess(abs(e['gst_components_usd']['voti'] - ind['voti']), D('0.01'))
        self.assertLess(abs(e['gst_components_usd']['import_gst'] - ind['voti'] / 10), D('0.01'))
        diff = paid['peak_funding_usd'] - defd['peak_funding_usd']
        self.assertGreater(diff, 0)
        self.assertLessEqual(diff, e['gst_components_usd']['import_gst'] + D('0.01'))
        self.assertLess(defd['funding_cost_usd'], paid['funding_cost_usd'])
        for m in (paid, defd, excl):   # closing cash reconciles to operating contribution in every mode
            self.assertLess(abs(m['closing_cash_usd'] - e['operating_contribution_usd']), D('0.000001'))

    def test_07_payment_delay_raises_funding_cost(self):
        slow = evaluate(replace(BASE, sale_receipt_day=70, sales_gst_remit_day=90, import_gst_credit_day=75))
        base = evaluate(BASE)
        self.assertGreater(slow['funding_cost_usd'], base['funding_cost_usd'])
        self.assertLess(slow['financing_adjusted_contribution_usd'], base['financing_adjusted_contribution_usd'])
        self.assertEqual(slow['operating_contribution_usd'], base['operating_contribution_usd'])

    def test_08_break_even_fob(self):
        r = replace(BASE, required_contribution_usd_per_loaded_mt='0')
        e = evaluate(r)
        fob = e['boundaries']['max_fob_usd_per_loaded_mt']
        self.assertLess(abs(contribution_per_mt(r, fob_benchmark_usd_per_mt=fob)), D('0.0001'))
        self.assertLess(contribution_per_mt(r, fob_benchmark_usd_per_mt=fob + 1), 0)

    def test_09_break_even_freight(self):
        r = replace(BASE, required_contribution_usd_per_loaded_mt='10')
        fr = evaluate(r)['boundaries']['max_freight_usd_per_loaded_mt']
        self.assertLess(abs(contribution_per_mt(r, freight_usd_per_loaded_mt=fr) - 10), D('0.0001'))
        self.assertLess(contribution_per_mt(r, freight_usd_per_loaded_mt=fr + 1), 10)

    def test_10_min_sale(self):
        r = replace(BASE, required_contribution_usd_per_loaded_mt='10')
        s = evaluate(r)['boundaries']['min_sale_usd_per_delivered_mt']
        at = replace(r, sale_mode='USD_PER_DELIVERED_MT', sale_usd_per_delivered_mt=str(s))
        self.assertLess(abs(evaluate(at)['financing_adjusted_contribution_usd_per_loaded_mt'] - 10), D('0.0001'))
        below = replace(r, sale_mode='USD_PER_DELIVERED_MT', sale_usd_per_delivered_mt=str(s - 1))
        self.assertFalse(evaluate(below)['target_cleared'])

    def test_11_substitution_residuals_small_for_every_mode(self):
        for mode in ('EXCL_GST', 'GST_PAID_AT_ENTRY'):
            e = evaluate(replace(BASE, gst_mode=mode))
            for k, c in e['boundary_substitution_checks'].items():
                self.assertLess(abs(c['residual_per_loaded_mt']), D('0.0001'), (mode, k))
        e = evaluate(replace(BASE, gst_mode='GST_DEFERRED', deferral_eligibility_assumed=True))
        for c in e['boundary_substitution_checks'].values():
            self.assertLess(abs(c['residual_per_loaded_mt']), D('0.0001'))

    def test_12_required_spread_consistent_with_max_fob(self):
        e = evaluate(BASE)
        fx, rho = D(BASE.fx_usd_per_aud), D(BASE.density_15_kg_per_litre)
        tgp_ex_duty = D('160') - D('50.8')
        fob_cpl = e['boundaries']['max_fob_usd_per_loaded_mt'] / (1000 / rho * fx) * 100
        self.assertLess(abs(e['boundaries']['required_commercial_spread_cpl'] - (tgp_ex_duty - fob_cpl)), D('0.0001'))

    def test_13_heatmap_cell_equals_engine_and_contour(self):
        g = ds.heatmap(BASE, [700, 750], [20, 40])
        self.assertAlmostEqual(g[1][0], float(contribution_per_mt(BASE, fob_benchmark_usd_per_mt=700, freight_usd_per_loaded_mt=40)), 9)
        e = evaluate(BASE)
        at = contribution_per_mt(BASE, fob_benchmark_usd_per_mt=e['boundaries']['max_fob_usd_per_loaded_mt'])
        self.assertLess(abs(at - 10), D('0.0001'))


class InvalidInputs(unittest.TestCase):
    def bad(self, **kw):
        with self.assertRaises(InputError) as cm:
            evaluate(replace(BASE, **kw))
        return str(cm.exception)

    def test_inverted_fx_is_explained(self):
        self.assertIn('reciprocal', self.bad(fx_usd_per_aud='1.58'))

    def test_nonpositive_fx(self):
        self.bad(fx_usd_per_aud='0')

    def test_density_out_of_range(self):
        self.bad(density_15_kg_per_litre='0.5')

    def test_loss_out_of_range(self):
        self.bad(loss_fraction='0.2')

    def test_missing_sale_source(self):
        self.assertIn('Missing source', self.bad(sale_mode='USD_PER_DELIVERED_MT', sale_usd_per_delivered_mt=''))
        self.assertIn('Missing source', self.bad(tgp_aud_per_litre_ex_gst=''))

    def test_wrong_pricing_basis(self):
        self.assertIn('FOB', self.bad(fob_basis='CFR'))

    def test_duty_date_out_of_schedule(self):
        self.assertIn('outside the verified duty schedule', self.bad(customs_entry_date='2031-01-01'))
        self.bad(customs_entry_date='not-a-date')

    def test_deferred_needs_explicit_assumption(self):
        self.assertIn('ASSUMED', self.bad(gst_mode='GST_DEFERRED'))

    def test_contradictory_timing(self):
        self.bad(sale_receipt_day=-1)
        self.bad(import_gst_credit_day=5)
        self.bad(sales_gst_remit_day=10)

    def test_nan_and_text(self):
        self.bad(freight_usd_per_loaded_mt='nan')
        self.bad(loaded_mt='abc')

    def test_discount_exceeding_tgp(self):
        self.bad(wholesale_discount_usd_per_delivered_mt='5000')

    def test_unreachable_target_gives_none_not_negative_price(self):
        e = evaluate(replace(BASE, required_contribution_usd_per_loaded_mt='5000'))
        self.assertIsNone(e['boundaries']['max_fob_usd_per_loaded_mt'])
        self.assertTrue(any('NO_FEASIBLE' in w for w in e['warnings']))
        self.assertFalse(e['target_cleared'])


class GovernanceAndExport(unittest.TestCase):
    def test_default_is_not_the_legacy_745_placeholder(self):
        e = evaluate(BASE)
        self.assertNotEqual(e['sale_usd_per_delivered_mt_derived'], D(745))
        self.assertNotEqual(BASE.sale_usd_per_delivered_mt, '745')
        self.assertTrue(all(s != 'HISTORICAL_OBSERVATION' for s in e['input_status'].values()))

    def test_user_quote_never_becomes_verified(self):
        r = replace(BASE, fob_benchmark_usd_per_mt='712.5', user_entered=('fob_benchmark_usd_per_mt',))
        st = evaluate(r)['input_status']
        self.assertEqual(st['fob_benchmark_usd_per_mt'], 'USER_ENTERED_UNVERIFIED')
        self.assertEqual(evaluate(r)['classification'], 'HYPOTHETICAL_CONDITIONAL_SCREENING_NOT_EXECUTABLE')
        self.assertTrue(any('NOT_EXECUTABLE' in w for w in evaluate(r)['warnings']))
        st2 = evaluate(replace(BASE, duty_rate_aud_per_litre_override='0.4'))['input_status']
        self.assertEqual(st2['duty_rate'], 'USER_ENTERED_UNVERIFIED')

    def test_json_round_trip_and_values_match_engine(self):
        r = replace(BASE, freight_usd_per_loaded_mt='35.5', gst_mode='GST_DEFERRED', deferral_eligibility_assumed=True)
        e = evaluate(r)
        text = ds.export_json(r, e, timestamp=datetime(2026, 12, 15, tzinfo=timezone.utc))
        doc = json.loads(text)
        self.assertEqual(doc['scenario_id'], ds.scenario_id(r))
        self.assertEqual(doc['versions'], {'portfolio_release': ds._release(), 'model_version': '0.3.0'})
        r2 = ds.request_from_export(text)
        self.assertEqual(r2, r)
        e2 = evaluate(r2)
        for k in ('financing_adjusted_contribution_usd', 'peak_funding_usd', 'funding_cost_usd'):
            self.assertEqual(str(e2[k]), doc['outputs'][k])   # full precision preserved as strings
            self.assertEqual(e2[k], e[k])
        self.assertEqual(doc['outputs']['boundaries']['max_fob_usd_per_loaded_mt'], str(e['boundaries']['max_fob_usd_per_loaded_mt']))
        for key in ('units_and_conventions', 'input_evidence_status', 'warnings', 'timestamp_utc'):
            self.assertIn(key, doc)

    def test_csv_contains_inputs_outputs_warnings(self):
        text = ds.export_csv(BASE)
        for token in ('scenario_id', 'fx_usd_per_aud', 'peak_funding_usd', 'NOT_EXECUTABLE', 'portfolio_release'):
            self.assertIn(token, text)

    def test_scenario_id_is_deterministic_and_input_sensitive(self):
        self.assertEqual(ds.scenario_id(BASE), ds.scenario_id(CargoRequest()))
        self.assertNotEqual(ds.scenario_id(BASE), ds.scenario_id(replace(BASE, freight_usd_per_loaded_mt='21')))

    def test_named_shocks_all_run_and_label_no_probability(self):
        rows = ds.run_named_shocks(BASE)
        self.assertEqual(len(rows), 6)
        txt = json.dumps(json.loads((ds.ROOT / 'config/dashboard_scenarios.json').read_text()))
        self.assertIn('no probability', txt)
        self.assertLess(next(r for r in rows if r['id'] == 'fx_down_10')['delta_vs_base_per_mt'], 0)

    def test_tornado_sorted_by_swing(self):
        rows = ds.tornado(BASE, [('freight_usd_per_loaded_mt', 15, 60, 'Freight'), ('insurance_usd_per_loaded_mt', 0.75, 3, 'Insurance')])
        self.assertEqual(rows[0]['label'], 'Freight')

    def test_engine_refactors_unchanged(self):
        from src.pricing_reconciliation import tgp_to_usd_per_mt
        self.assertEqual(tgp_to_usd_per_mt('1.6', '0.63', '0.835') , D('1.6') * 1000 * D('0.63') / D('0.835'))


if __name__ == '__main__':
    unittest.main()
