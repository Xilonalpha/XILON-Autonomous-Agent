import unittest
from xilon.signature import normalize

class SignatureTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize(":".join(["AB"]*32)),"ab"*32)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            normalize("unknown")
