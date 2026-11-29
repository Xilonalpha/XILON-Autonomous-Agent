import unittest
from unittest.mock import patch
from xilon.ai import eligible

class ProviderExpansionTests(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_FREE_PROVIDERS":"openrouter","XILON_PROVIDER_ORDER":"openrouter","OPENROUTER_API_KEY":"test","XILON_OPENROUTER_ENABLED":"1","XILON_OPENROUTER_MODEL":"example/paid"},clear=True)
    def test_paid_blocked(self):
        self.assertEqual(list(eligible()),[])
    @patch.dict("os.environ",{"XILON_FREE_PROVIDERS":"openrouter","XILON_PROVIDER_ORDER":"openrouter","OPENROUTER_API_KEY":"test","XILON_OPENROUTER_ENABLED":"1","XILON_OPENROUTER_MODEL":"example/model:free"},clear=True)
    def test_explicit_free(self):
        self.assertEqual(list(eligible()),["openrouter"])
