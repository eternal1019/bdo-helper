"""Run with: python -m unittest -v"""

import unittest

from core import ITEMS, single_item_solutions, solve

PRICES = {item.key: item.default_price for item in ITEMS}


class SolveTest(unittest.TestCase):
    def test_known_counts_100_to_300(self):
        singles = single_item_solutions(100, 300, PRICES, owned={"dim": 999})
        self.assertEqual(singles["origin"].counts["origin"], 22)
        self.assertEqual(singles["refined"].counts["refined"], 10)
        self.assertEqual(singles["faint"].counts["faint"], 49)
        self.assertEqual(singles["dim"].counts["dim"], 129)
        self.assertIsNone(singles["resplendent"])  # needs 300+

    def test_resplendent_300_to_350(self):
        sol = solve(300, 350, PRICES)
        self.assertEqual(sol.counts, {"resplendent": 50})
        self.assertEqual(sol.final_stack, 350)

    def test_optimal_is_no_worse_than_single(self):
        sol = solve(200, 300, PRICES)
        self.assertGreaterEqual(sol.final_stack, 300)
        for single in single_item_solutions(200, 300, PRICES).values():
            if single:
                self.assertLessEqual(sol.cash_total, single.cash_total + 1e-9)

    def test_owned_free_items_are_used_first(self):
        sol = solve(200, 300, PRICES, owned={"dim": 200})
        self.assertEqual(sol.cash_total, 0.0)
        self.assertGreater(sol.counts.get("dim", 0), 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            solve(80, 300, PRICES)
        with self.assertRaises(ValueError):
            solve(200, 351, PRICES)
        with self.assertRaises(ValueError):
            solve(300, 300, PRICES)


if __name__ == "__main__":
    unittest.main()
