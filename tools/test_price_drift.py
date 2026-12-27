"""Slow exchange-rate drift is not a markdown. Run: python3 tools/test_price_drift.py"""
import unittest

from build_loupe_index import run_verdict, without_drift


def run(*prices):
    return without_drift([(f"d{i}", p) for i, p in enumerate(prices)])


class DriftTest(unittest.TestCase):
    def test_slow_slide_is_not_a_markdown(self):
        prices = [100 * 0.996 ** i for i in range(30)]      # down 11% in all
        self.assertEqual(run_verdict([(i, p) for i, p in enumerate(prices)]), "cut")
        self.assertIsNone(run_verdict(run(*prices)))

    def test_slow_climb_is_not_a_rise(self):
        self.assertIsNone(run_verdict(run(*[100 * 1.004 ** i for i in range(30)])))

    def test_real_markdown_survives_with_its_true_depth(self):
        seg = run(100, 99.5, 99, 69.3, 69, 68.7)            # 30% cut among drift
        self.assertEqual(run_verdict(seg), "cut")
        self.assertAlmostEqual(1 - seg[-1][1] / seg[0][1], 0.30, places=6)

    def test_drift_upward_does_not_hide_a_markdown(self):
        up = [100 * 1.01 ** i for i in range(12)]
        self.assertEqual(run_verdict(run(*up, up[-1] * 0.9, up[-1] * 0.9)), "cut")

    def test_sale_that_ended_is_flat(self):
        self.assertEqual(run_verdict(run(100, 80, 80, 100)), "flat")

    def test_last_price_and_steady_prices_are_untouched(self):
        self.assertEqual(run(100, 99, 98.5)[-1][1], 98.5)
        self.assertEqual([p for _, p in run(50, 50, 40, 40)], [50, 50, 40, 40])

    def test_single_reading(self):
        self.assertIsNone(run_verdict(run(100)))


if __name__ == "__main__":
    unittest.main()
