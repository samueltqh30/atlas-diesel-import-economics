import unittest
from src.customs_quantity import DutyQuantity, evaluate_duty_quantity

class QuantityTests(unittest.TestCase):
    def test_mass_conversion(self):
        r = evaluate_duty_quantity(DutyQuantity('discharged_mass_density','hypothetical',discharged_mt='34947.5',density_15_kg_per_litre='0.835'))
        self.assertEqual(r['estimated_whole_standard_litres'],'41853293')
        self.assertIsNone(r['customs_duty_aud_on_declared_volume'])
    def test_explicit_declared_duty(self):
        r = evaluate_duty_quantity(DutyQuantity('measured_standard_litres','shore gauge',measured_standard_litres='100.5',declared_dutiable_litres='101',duty_rate_aud_per_litre='0.508'))
        self.assertEqual(r['estimated_whole_standard_litres'],'101')
        self.assertEqual(r['customs_duty_aud_on_declared_volume'],'51.31')
    def test_reject_ambiguous(self):
        with self.assertRaises(ValueError):
            evaluate_duty_quantity(DutyQuantity('measured_standard_litres','test',measured_standard_litres='100',discharged_mt='1'))
    def test_reject_negative(self):
        with self.assertRaises(ValueError):
            evaluate_duty_quantity(DutyQuantity('measured_standard_litres','test',measured_standard_litres='-1'))
    def test_requires_source(self):
        with self.assertRaises(ValueError):
            evaluate_duty_quantity(DutyQuantity('measured_standard_litres','',measured_standard_litres='100'))

if __name__ == '__main__': unittest.main()
