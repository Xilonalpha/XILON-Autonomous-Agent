import unittest
from unittest.mock import patch
from xilon.campaign_insights import analyze

class InsightsTests(unittest.TestCase):
    @patch("xilon.campaign_insights.history")
    def test_comparable_only(self,history):
        history.return_value={"observations":[{"platform":"x","remote_id":"1","visibility":"public","observed":20,"metrics":{"likes":5}},{"platform":"x","remote_id":"1","visibility":"public","observed":10,"metrics":{"likes":2}}]}
        result=analyze(None,"campaign")
        self.assertEqual(result["changes"][0]["delta"],{"likes":3})
        self.assertFalse(result["automatic_spending"])
