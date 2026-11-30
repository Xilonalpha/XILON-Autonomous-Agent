import os
import tempfile
import unittest
from unittest.mock import patch, Mock
from xilon.ai import reserve, settle, provider_status, error_reason

class AIAccountingTests(unittest.TestCase):
    def test_actual_usage_replaces_reservation(self):
        import time
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"XILON_DB":d+"/db","XILON_GROQ_DAILY_TOKENS":"50000","XILON_GROQ_DAILY_REQUESTS":"100","XILON_GROQ_RPM":"5"}):
            now=int(time.time())
            receipt=reserve("groq",2000,now,receipt=True)
            self.assertTrue(receipt)
            self.assertTrue(settle("groq",receipt,now,2000,{"total_tokens":272}))
            row=next(p for p in provider_status()["providers"] if p["provider"]=="groq")
            self.assertEqual(row["reserved_tokens_24h"],272)
            self.assertEqual(row["requests_24h"],1)
            self.assertFalse(settle("groq",receipt,now,2000,{"total_tokens":1}))
    def test_missing_usage(self):
        self.assertFalse(settle("groq",1,1,100,None))
        self.assertFalse(settle("groq",1,1,100,{"total_tokens":True}))
    def test_error_allowlist(self):
        r=Mock(status_code=400)
        r.json.return_value={"error":{"code":"json_validate_failed","message":"secret"}}
        self.assertEqual(error_reason(r),"http_400:json_validate_failed")
        r.json.return_value={"error":{"code":"private data"}}
        self.assertEqual(error_reason(r),"http_400")
