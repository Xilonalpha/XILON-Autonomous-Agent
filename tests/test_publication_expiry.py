import unittest
from unittest.mock import patch
from xilon.publisher import require_fresh

class PublicationExpiryTests(unittest.TestCase):
    def test_expiry_boundary(self):
        with patch("xilon.publisher.time.time",return_value=86401):
            require_fresh({"created":1})
            with self.assertRaises(ValueError):
                require_fresh({"created":0})
