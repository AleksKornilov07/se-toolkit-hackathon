import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from services.price_checker import parse_amazon_price, parse_bestbuy_price, parse_generic_price


class PriceTests(unittest.TestCase):
    def test_amazon_keeps_cents(self):
        html = '<span class="a-price"><span class="a-offscreen">$1,299.99</span></span>'
        self.assertEqual(parse_amazon_price(html), Decimal('1299.99'))

    def test_amazon_split_whole_and_fraction(self):
        html = '<span class="a-price"><span class="a-price-whole">129.</span><span class="a-price-fraction">95</span></span>'
        self.assertEqual(parse_amazon_price(html), Decimal('129.95'))

    def test_machine_readable_meta(self):
        self.assertEqual(parse_generic_price('<meta itemprop="price" content="12.99">'), Decimal('12.99'))

    def test_machine_readable_data_attribute(self):
        self.assertEqual(parse_generic_price('<div data-price="149.95">Buy</div>'), Decimal('149.95'))

    def test_european_and_grouped_prices(self):
        for value in ['€1.299,95', '1 299,95 €', '$1,299.95', '1\u202f299,95 ₽']:
            with self.subTest(value=value):
                self.assertEqual(parse_generic_price(f'<span class="price">{value}</span>'), Decimal('1299.95'))

    def test_bestbuy_format(self):
        self.assertEqual(parse_bestbuy_price('<span class="priceView-hero-price">$1,299.95</span>'), Decimal('1299.95'))

    def test_malformed_prices_fail_without_exception(self):
        for parser in [parse_amazon_price, parse_bestbuy_price, parse_generic_price]:
            for value in ['unavailable', 'NaN', 'Infinity', '-12.99', '0', '$10 - $20', 'Save 20%']:
                with self.subTest(parser=parser.__name__, value=value):
                    html = f'<span class="a-price-whole priceView-hero-price price">{value}</span>'
                    self.assertIsNone(parser(html))


if __name__ == '__main__':
    unittest.main()
