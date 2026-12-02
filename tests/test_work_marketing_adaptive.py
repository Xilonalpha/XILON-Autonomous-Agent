import unittest
from unittest.mock import patch
from xilon.work_marketing_adaptive import propose

class AdaptiveTests(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_WORK_MARKETING":"1"})
    @patch("xilon.work_marketing_adaptive.generate")
    @patch("xilon.work_marketing_adaptive.analyze",return_value={"state":"insufficient_observations"})
    @patch("xilon.work_marketing_adaptive.status",return_value={"package":"example.app"})
    def test_no_evidence_no_generation(self,status,analyze,generate):
        result=propose(None,"a","ro",lambda p:p)
        self.assertFalse(result["published"])
        generate.assert_not_called()
