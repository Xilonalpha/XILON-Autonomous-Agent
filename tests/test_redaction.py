import unittest
from unittest.mock import patch
from xilon.redaction import redact

class RedactionTests(unittest.TestCase):
    def test_bearer(self):
        self.assertNotIn("abc123xyz",redact("Authorization: Bearer abc123xyz"))
    def test_environment(self):
        with patch.dict("os.environ",{"TEST_API_KEY":"secret-value-123"}):
            self.assertNotIn("secret-value-123",redact("error secret-value-123"))
    def test_private_key(self):
        self.assertNotIn("private-data",redact("-----BEGIN PRIVATE KEY-----\nprivate-data\n-----END PRIVATE KEY-----"))
