"""Regression tests for wording normalization and revision-aware slots."""
import unittest

from search import load_catalogue
from shop_ahead import Agent, _parse_budget, parse_filters


class NullTools:
    def search(self, query="", filters=None, k=10):
        return []


class NormalizerTests(unittest.TestCase):
    def setUp(self):
        brands = {p["brand"] for p in load_catalogue()}
        self.brand_aliases = {brand: (brand,) for brand in brands}

    def test_budget_numeric_english_and_hinglish(self):
        self.assertEqual(_parse_budget("under 2k"), 2000)
        self.assertEqual(_parse_budget("under two thousand"), 2000)
        self.assertEqual(_parse_budget("under dhai hazaar"), 2500)
        self.assertEqual(_parse_budget("2500 rupees tak"), 2500)

    def test_hindi_english_colours(self):
        self.assertEqual(parse_filters("red laal shoes", self.brand_aliases)["colour"], "red")
        self.assertEqual(parse_filters("safed sneakers", self.brand_aliases)["colour"], "white")
        self.assertEqual(parse_filters("kaali trackpants", self.brand_aliases)["colour"], "black")

    def test_later_colour_correction_wins(self):
        f = parse_filters("black, no, white running shoes", self.brand_aliases)
        self.assertEqual(f["colour"], "white")

    def test_late_size_brand_and_budget_changes_replace_old_slots(self):
        agent = Agent(NullTools())
        agent.start("slot-revisions")
        words = "black trackpants size M brand Pacevo under 2k actually size L brand Loomsy under three thousand".split()
        for word in words:
            observed = agent.observe(word)
        self.assertEqual(observed["filters"]["size"], "L")
        self.assertEqual(observed["filters"]["brand"], "Loomsy")
        self.assertEqual(observed["filters"]["max_price"], 3000)


if __name__ == "__main__":
    unittest.main()
