import os
import unittest
from unittest.mock import patch
from xilon.preflight import inspect

class RuntimePreflight(unittest.TestCase):
    def test_missing_database_and_invalid_owner(self):
        with patch.dict(os.environ,{"XILON_DB":"relative.sqlite","TELEGRAM_CHAT_ID":"invalid","TELEGRAM_BOT_TOKEN":"secret-test-token"}):
            result=inspect()
        self.assertFalse(result["database_ready"])
        self.assertFalse(result["telegram"]["owner_id_valid"])
        self.assertTrue(result["telegram"]["token_present"])
        self.assertNotIn("secret-test-token",str(result))
        self.assertFalse(result["external_connections_verified"])
