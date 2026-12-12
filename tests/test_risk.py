import unittest
from bharattrade.risk import size_position

class PositionSizingTests(unittest.TestCase):
    def test_limits_quantity_by_risk(self):
        plan = size_position(entry=100, stop=95, max_risk_inr=100, available_capital_inr=10000)
        self.assertEqual(plan.quantity, 20)
        self.assertEqual(plan.risk_amount, 100)

    def test_limits_quantity_by_capital(self):
        plan = size_position(entry=100, stop=90, max_risk_inr=1000, available_capital_inr=450)
        self.assertEqual(plan.quantity, 4)
        self.assertEqual(plan.capital_required, 400)

    def test_rejects_invalid_long_stop(self):
        with self.assertRaises(ValueError):
            size_position(entry=100, stop=105, max_risk_inr=100, available_capital_inr=10000)

if __name__ == "__main__":
    unittest.main()
