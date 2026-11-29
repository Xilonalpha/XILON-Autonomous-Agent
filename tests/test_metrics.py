import unittest
from unittest.mock import patch
from xilon.metrics import summary

class MetricsTests(unittest.TestCase):
    @patch("xilon.metrics.status",return_value={"posts":[{"state":"published"},{"state":"reconciliation_required"}]})
    @patch("xilon.metrics.get",return_value={"posts":{"x":"a","reddit":"b"}})
    def test_unknown_metrics(self,get,status):
        result=summary(None,"id")
        self.assertEqual(result["confirmed_publications"],1)
        self.assertIsNone(result["installs"])
