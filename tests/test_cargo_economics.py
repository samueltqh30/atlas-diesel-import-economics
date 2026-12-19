import unittest
from decimal import Decimal as D
from src.cargo_economics import CargoInputs, evaluate


class CargoEconomicsTests(unittest.TestCase):
    def base(self, **kw):
        values = dict(loaded_mt=D('100'), fob_usd_per_loaded_mt=D('100'),
                      sale_usd_per_delivered_mt=D('120'),
                      freight_usd_per_loaded_mt=D('10'))
        values.update(kw)
        return CargoInputs(**values)

    def test_no_loss(self):
        r = evaluate(self.base())
        self.assertEqual(r['contribution_usd'], D('1000'))
        self.assertEqual(r['break_even_sale_usd_per_delivered_mt'], D('110'))

    def test_loss_and_port_basis(self):
        r = evaluate(self.base(loss_fraction=D('.01'), port_usd_per_delivered_mt=D('2')))
        self.assertEqual(r['delivered_mt'], D('99'))
        self.assertEqual(r['port_cost_usd'], D('198'))
        self.assertEqual(r['contribution_usd'], D('682'))

    def test_finance(self):
        r = evaluate(self.base(annual_interest_fraction=D('.365'), financed_days=10))
        self.assertEqual(r['financing_cost_usd'], D('100'))

    def test_break_even(self):
        c = self.base(loss_fraction=D('.02'), fixed_voyage_usd=D('75'))
        r = evaluate(c)
        breakeven_case = self.base(loss_fraction=D('.02'), fixed_voyage_usd=D('75'),
                                   sale_usd_per_delivered_mt=r['break_even_sale_usd_per_delivered_mt'])
        self.assertEqual(evaluate(breakeven_case)['contribution_usd'], D('0'))

    def test_negative_contribution(self):
        self.assertLess(evaluate(self.base(sale_usd_per_delivered_mt=D('90')))['contribution_usd'], 0)

    def test_invalid(self):
        for kw in [dict(loaded_mt=D('0')), dict(loss_fraction=D('1')),
                   dict(freight_usd_per_loaded_mt=D('-1')),
                   dict(annual_interest_fraction=D('NaN')),
                   dict(financed_days=2.5)]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.base(**kw)


if __name__ == '__main__':
    unittest.main()
