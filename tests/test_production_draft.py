import unittest
from unittest.mock import patch
from xilon.publisher import track_allowed

class ProductionDraftTests(unittest.TestCase):
    @patch.dict("os.environ",{},clear=True)
    def test_default_denied(self):
        with self.assertRaises(ValueError):
            track_allowed("com.example.app","production")
    @patch.dict("os.environ",{"XILON_PRODUCTION_DRAFT_PACKAGES":"com.example.app"},clear=True)
    def test_allowlist(self):
        track_allowed("com.example.app","production")
        with self.assertRaises(ValueError):
            track_allowed("com.other.app","production")
