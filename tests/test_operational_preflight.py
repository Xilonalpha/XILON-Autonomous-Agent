import unittest
from unittest.mock import patch
from xilon.preflight import inspect

class OperationalPreflight(unittest.TestCase):
    def test_invalid_token_and_relative_directory(self):
        with patch.dict("os.environ",{"TELEGRAM_BOT_TOKEN":"invalid","XILON_MEDIA_DIR":".","XILON_YOUTUBE_ANALYTICS_CREDENTIALS":"not-json"},clear=True):
            result=inspect()
        self.assertFalse(result["telegram"]["token_format_valid"])
        self.assertFalse(result["directories_writable"]["XILON_MEDIA_DIR"])
        self.assertEqual(result["json_configuration"]["XILON_YOUTUBE_ANALYTICS_CREDENTIALS"],"invalid_json")
