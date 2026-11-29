import unittest
from xilon.core import Store
from xilon.media_publish import media_file,execute

class MediaPublishTests(unittest.TestCase):
    def test_invalid_path(self):
        with self.assertRaises(ValueError):
            media_file("../bad")
    def test_missing_upload(self):
        with self.assertRaises(ValueError):
            execute(Store(":memory:"),"missing")
