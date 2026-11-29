import unittest
from xilon.marketing import validate_posts

class MarketingTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_posts({"x":"Example"},["x"]),{"x":"Example"})
    def test_long(self):
        with self.assertRaises(ValueError):
            validate_posts({"x":"a"*281},["x"])
    def test_extra(self):
        with self.assertRaises(ValueError):
            validate_posts({"x":"a","facebook":"b"},["x"])
