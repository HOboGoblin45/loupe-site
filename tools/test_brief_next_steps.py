"""The suggestions in a brand brief follow the price table and never overreach."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_brand_briefs as bb   # noqa: E402


def row(median, lo, hi, p25=100, p75=200, category="tops", pieces=12):
    return {"category": category, "pieces": pieces, "median": median, "median_lo": lo,
            "median_hi": hi, "peer_p25": p25, "peer_p75": p75}


class NextSteps(unittest.TestCase):
    def one(self, *a, **k):
        return bb.next_steps([row(*a, **k)])[0]

    def test_low_price_points_at_the_bottom_of_the_middle_half(self):
        s = self.one(80, 70, 90)
        self.assertEqual((s["side"], s["target"], s["firm"]), ("low", 100, True))

    def test_high_price_points_at_the_top_of_the_middle_half(self):
        s = self.one(260, 230, 300)
        self.assertEqual((s["side"], s["target"], s["firm"]), ("high", 200, True))

    def test_middle_price_gets_no_target(self):
        s = self.one(150, 90, 260)
        self.assertEqual((s["side"], s["target"]), ("middle", None))
        self.assertIn("Nothing here suggests a change", bb.next_steps_html([row(150, 90, 260)]))

    def test_a_price_already_on_the_edge_is_not_told_to_move_to_it(self):
        self.assertEqual(self.one(100, 90, 110)["side"], "middle")
        self.assertEqual(self.one(200, 190, 210)["side"], "middle")

    def test_a_wide_or_missing_interval_is_called_a_lead(self):
        for lo, hi in ((70, 130), (None, None)):
            self.assertFalse(self.one(80, lo, hi)["firm"])
            self.assertIn("a lead, not a verdict", bb.next_steps_html([row(80, lo, hi)]))


if __name__ == "__main__":
    unittest.main()
