import unittest
from unittest.mock import patch
from xilon.instagram import configuration

class InstagramTests(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_INSTAGRAM_ACCOUNT":"123","XILON_META_API_VERSION":"v23.0","XILON_MEDIA_PUBLIC_ORIGIN":"http://example.com"},clear=True)
    def test_insecure_origin(self):
        with self.assertRaises(ValueError):
            configuration()
