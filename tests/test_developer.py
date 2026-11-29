import unittest
from unittest.mock import patch
from xilon.developer import Developer

class DeveloperTest(unittest.TestCase):
    @patch.dict("os.environ", {"XILON_REPOSITORIES":"owner/app","XILON_GITHUB_TOKEN":"test"})
    def test_allowlist(self):
        with self.assertRaises(ValueError):
            Developer("owner/other")
        d=Developer("owner/app")
        for path in ("../secret", ".env", "app/key.jks"):
            with self.assertRaises(ValueError):
                d.read(path)
        with self.assertRaises(ValueError):
            d.failed_jobs("1")
