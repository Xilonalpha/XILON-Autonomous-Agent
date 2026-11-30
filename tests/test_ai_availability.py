import os
import tempfile
import time
import unittest
from unittest.mock import patch, Mock
from xilon.ai import availability, reserve, cooldown, generate, AIUnavailable

class AIAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env=patch.dict(os.environ,{"XILON_DB":self.tmp.name+"/db","XILON_GROQ_DAILY_TOKENS":"10000","XILON_GROQ_DAILY_REQUESTS":"100","XILON_GROQ_RPM":"1","XILON_FREE_PROVIDERS":"groq","XILON_PROVIDER_ORDER":"groq","GROQ_API_KEY":"test"})
        self.env.start()
        self.addCleanup(self.env.stop)
    def test_minute_limit(self):
        now=int(time.time())
        self.assertEqual(availability("groq",100,now),"ready")
        reserve("groq",100,now)
        self.assertEqual(availability("groq",100,now),"minute_requests")
    def test_token_limit(self):
        self.assertEqual(availability("groq",10001,int(time.time())),"daily_tokens")
    def test_cooldown(self):
        cooldown("groq",60,"http_429")
        self.assertEqual(availability("groq",100,int(time.time())),"cooldown")
    def test_safe_error(self):
        r=Mock(status_code=400)
        r.json.return_value={"error":{"code":"json_validate_failed","message":"private source"}}
        with patch("xilon.ai.requests.post",return_value=r):
            with self.assertRaisesRegex(AIUnavailable,"groq:http_400:json_validate_failed"):
                generate("test")
