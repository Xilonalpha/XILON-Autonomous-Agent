import unittest
from unittest.mock import patch
from xilon.preflight import inspect

class PreflightTests(unittest.TestCase):
    def test_invalid_json_and_no_secret_output(self):
        with patch.dict("os.environ",{"XILON_PLAY_CREDENTIALS":"secret-invalid"},clear=True):
            result=inspect()
        self.assertEqual(result["json_configuration"]["XILON_PLAY_CREDENTIALS"],"invalid_json")
        self.assertNotIn("secret-invalid",str(result))
        self.assertFalse(result["external_connections_verified"])
