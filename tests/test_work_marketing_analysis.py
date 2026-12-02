import unittest
from unittest.mock import patch
from xilon.work_marketing_analysis import analyze

class AnalysisTests(unittest.TestCase):
    @patch("xilon.work_marketing_analysis.history")
    def test_missing(self,history):
        history.return_value={"package":"example.app","samples":[],"last_error":None}
        self.assertEqual(analyze(None,"a")["state"],"insufficient_observations")
    @patch("xilon.work_marketing_analysis.history")
    def test_delta(self,history):
        history.return_value={"package":"example.app","last_error":None,"samples":[
            {"remote_id":"1","platform":"x","observed_at":20,"metrics":{"likes":4}},
            {"remote_id":"1","platform":"x","observed_at":10,"metrics":{"likes":2,"shares":3}}]}
        result=analyze(None,"a")
        self.assertEqual(result["trends"]["likes"]["delta"],2)
        self.assertNotIn("shares",result["trends"])
        self.assertFalse(result["install_attribution_verified"])
