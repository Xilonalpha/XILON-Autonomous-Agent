import unittest
from unittest.mock import patch
from xilon.vision import analyze

class VisionTests(unittest.TestCase):
    @patch.dict("os.environ",{},clear=True)
    def test_disabled(self):
        with self.assertRaises(ValueError):
            analyze(None,"incident",0)
