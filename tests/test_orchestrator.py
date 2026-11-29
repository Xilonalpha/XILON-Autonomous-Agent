import unittest
from unittest.mock import patch
from xilon.orchestrator import readiness

class OrchestratorTests(unittest.TestCase):
    @patch("xilon.orchestrator.provider_status",return_value={})
    @patch.dict("os.environ",{},clear=True)
    def test_missing(self,mock):
        result=readiness()
        self.assertFalse(result["services"]["github"]["configured"])
        self.assertFalse(result["production_release_enabled"])
