"""BUYWISE live search: text a product, ranked shop offers back."""

import io
import unittest
from unittest import mock

from aanvi import buywise_search as bs
from aanvi.agent import Aanvi
import server

DDG_HTML = """
<html><body>
<div class="result results_links">
 <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fcheapsticker.example%2Fbuds&amp;rut=x">Wireless Earbuds - CheapSticker</a>
 <a class="result__snippet" href="#">Great buds only 39,99 € + 12,99 € shipping. Order now.</a>
</div>
<div class="result results_links">
 <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fhonestprice.example%2Fbuds">Wireless Earbuds at HonestPrice</a>
 <a class="result__snippet" href="#">Now €47.50 with free shipping, 2 year warranty.</a>
</div>
<div class="result results_links">
 <a class="result__a" href="https://middlemart.example/buds">Earbuds - MiddleMart</a>
 <a class="result__snippet" href="#">Price: 44,00 EUR, delivery calculated at checkout.</a>
</div>
<div class="result results_links">
 <a class="result__a" href="https://blog.example/best-buds">Best earbuds roundup</a>
 <a class="result__snippet" href="#">Our favourite picks this year, no prices here.</a>
</div>
</body></html>
"""


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_opener(markup=DDG_HTML):
    def open_url(request, timeout=None):
        return FakeResponse(markup.encode())
    return open_url


class PriceParsingTests(unittest.TestCase):
    def test_eu_and_us_amounts(self):
        self.assertEqual(bs.parse_price("only 39,99 €"), (39.99, "EUR"))
        self.assertEqual(bs.parse_price("€1.234,56"), (1234.56, "EUR"))
        self.assertEqual(bs.parse_price("$1,234.56"), (1234.56, "USD"))
        self.assertEqual(bs.parse_price("Rs 1,999"), (1999.0, "INR"))
        self.assertEqual(bs.parse_price("no price"), (None, None))

    def test_shipping_stated_free_or_unknown(self):
        self.assertEqual(bs.parse_shipping("free shipping"), 0.0)
        self.assertEqual(bs.parse_shipping("Versandkostenfrei"), 0.0)
        self.assertEqual(bs.parse_shipping("+ 4,99 € shipping"), 4.99)
        self.assertEqual(bs.parse_shipping("shipping: €3.50"), 3.50)
        self.assertIsNone(bs.parse_shipping("great product"))


class SearchTests(unittest.TestCase):
    def test_ranked_by_delivered_total_with_urls(self):
        found = bs.search_product("wireless earbuds",
                                  opener=fake_opener())
        offers = found["offers"]
        # 47.50 free delivery beats 39.99 + 12.99 = 52.98;
        # 44.00 with unstated delivery sits between, flagged.
        self.assertEqual([o["name"] for o in offers],
                         ["middlemart.example",
                          "honestprice.example",
                          "cheapsticker.example"])
        self.assertEqual(offers[0]["total"], 44.00)
        self.assertFalse(offers[0]["shipping_known"])
        self.assertEqual(offers[1]["total"], 47.50)
        self.assertEqual(offers[1]["shipping"], 0.0)
        self.assertEqual(offers[2]["total"], 52.98)
        self.assertTrue(all(o["url"].startswith("https://")
                            for o in offers))
        self.assertEqual(offers[0]["saves_vs_worst"], 8.98)
        self.assertEqual([o["name"] for o in found["unpriced"]],
                         ["blog.example"])
        self.assertIn("check", found["note"].lower())

    def test_no_priced_offers_is_honest(self):
        markup = DDG_HTML.split("blog.example")[0].replace(
            "39,99 € + 12,99 € shipping", "great value").replace(
            "€47.50 with free shipping", "great value").replace(
            "44,00 EUR, delivery calculated at checkout", "great value")
        found = bs.search_product("earbuds", opener=fake_opener(markup))
        self.assertEqual(found["offers"], [])
        self.assertTrue(found["unpriced"])

    def test_bad_query(self):
        with self.assertRaises(ValueError):
            bs.search_product("x", opener=fake_opener())


class RoutingTests(unittest.TestCase):
    def test_aanvi_search_route_and_history(self):
        agent = Aanvi(":memory:")
        fake = {"query": "wireless earbuds",
                "offers": [{"name": "honestprice.example",
                            "title": "Buds", "url": "https://h.example/b",
                            "price": 47.5, "currency": "EUR",
                            "shipping": 0.0, "shipping_known": True,
                            "total": 47.5, "saves_vs_worst": 5.48}],
                "unpriced": [], "note": "check"}
        with mock.patch.object(bs, "search_product",
                               return_value=fake) as search:
            result = agent.command(
                "find best price for wireless earbuds")
        search.assert_called_once_with("wireless earbuds")
        self.assertEqual(result["module"], "buywise")
        self.assertIn("honestprice.example", result["reply"])
        self.assertIn("https://h.example/b", result["reply"])
        history = agent.history_for("buywise")
        self.assertTrue(history)
        self.assertEqual(history[0]["action"], "search")

    def test_compare_route_still_works(self):
        agent = Aanvi(":memory:")
        result = agent.command(
            "compare prices: Shop A 100 + 5 shipping, "
            "Shop B 90 + 20 shipping")
        self.assertEqual(result["ranked"][0]["name"], "Shop A")

    def test_server_search_action_and_history(self):
        agent = Aanvi(":memory:")
        fake = {"query": "earbuds", "offers": [], "unpriced": [],
                "note": "none"}
        with mock.patch("aanvi.buywise_search.search_product",
                        return_value=fake):
            result = server.handle_api(
                agent, "/api/buywise",
                {"action": "search", "query": "earbuds"})
        self.assertEqual(result["query"], "earbuds")
        history = agent.history_for("buywise")
        self.assertTrue(any(h["action"] == "search"
                            for h in history))


if __name__ == "__main__":
    unittest.main()
