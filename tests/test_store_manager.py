import unittest
from xilon.store_manager import validate_fields,fingerprint

class StoreManagerTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_fields({"title":"Example"}),{"title":"Example"})
    def test_unknown(self):
        with self.assertRaises(ValueError):
            validate_fields({"price":"1"})
    def test_limit(self):
        with self.assertRaises(ValueError):
            validate_fields({"title":"x"*31})
    def test_fingerprint(self):
        self.assertEqual(fingerprint({"a":1,"b":2}),fingerprint({"b":2,"a":1}))
