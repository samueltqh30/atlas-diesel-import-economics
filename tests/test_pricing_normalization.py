import unittest
from decimal import Decimal
from src.pricing_normalization import ReferenceInputs, normalize_reference, check_basis

class PricingTests(unittest.TestCase):
    def base(self, **kw):
        args=dict(tgp_aud_cents_per_litre='220', density_kg_per_litre='0.8',
                  audusd_usd_per_aud='0.5', gst_fraction='0.1',
                  excise_aud_cents_per_litre='50', tgp_date='2025-06-01',
                  fx_date='2025-06-01', excise_effective_date='2025-06-01')
        args.update(kw)
        return ReferenceInputs(**args)
    def test_gst_and_fx(self):
        out=normalize_reference(self.base())
        self.assertEqual(out['tgp_aud_per_litre_ex_gst'],Decimal('2'))
        self.assertEqual(out['litres_per_mt_at_assumed_density'],Decimal('1250'))
        self.assertEqual(out['tgp_usd_per_mt_ex_gst'],Decimal('1250'))
    def test_excise_is_separate(self):
        out=normalize_reference(self.base())
        self.assertEqual(out['tgp_less_excise_aud_per_litre_illustrative'],Decimal('1.5'))
        self.assertEqual(out['tgp_aud_per_litre_ex_gst'],Decimal('2'))
    def test_invalid_density(self):
        with self.assertRaises(ValueError): self.base(density_kg_per_litre=0)
    def test_invalid_fx(self):
        with self.assertRaises(ValueError): self.base(audusd_usd_per_aud=-1)
    def test_invalid_date(self):
        with self.assertRaises(ValueError): self.base(tgp_date='2025-13-99')
    def test_cfr_double_count(self):
        with self.assertRaises(ValueError): check_basis('CFR',True,'CFR')
    def test_fob_separate_freight(self):
        self.assertEqual(check_basis('FOB',True,'CFR')['status'],'BASIS_REVIEW_REQUIRED')
    def test_invalid_gst(self):
        with self.assertRaises(ValueError): self.base(gst_fraction='1.1')

if __name__=='__main__': unittest.main()
