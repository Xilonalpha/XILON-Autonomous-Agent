import unittest
from unittest.mock import patch
from xilon.compliance import classify_notice
from xilon.play import package_allowed

class ComplianceTest(unittest.TestCase):
    def test_currency(self):
        result = classify_notice("Subscriptions policy", "Currency differences")
        self.assertEqual(result["matches"][0]["category"], "subscription_currency")
        self.assertFalse(result["verified"])

    def test_unknown(self):
        self.assertEqual(classify_notice("hello", "world")["matches"], [])

    @patch.dict("os.environ", {"XILON_PACKAGES":"com.example.app"})
    def test_package(self):
        self.assertEqual(package_allowed("com.example.app"), "com.example.app")
        with self.assertRaises(ValueError):
            package_allowed("com.other.app")
