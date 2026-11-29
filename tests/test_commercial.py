import unittest
from unittest.mock import patch
from xilon.commercial import counts,observe

class CommercialTests(unittest.TestCase):
    def test_missing_not_zero(self):
        self.assertEqual(counts({"likes":0,"views":None,"shares":True},("likes","views","shares")),{"likes":0})
    @patch.dict("os.environ",{},clear=True)
    def test_disabled(self):
        with self.assertRaises(ValueError):
            observe("x","123")
