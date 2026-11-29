import unittest
from unittest.mock import patch
from xilon.remediation_queue import candidates,launch_candidate

class QueueTests(unittest.TestCase):
    @patch("xilon.remediation_queue.records",return_value=[])
    def test_empty(self,records):
        self.assertEqual(candidates(None,None)["candidates"],[])
    @patch("xilon.remediation_queue.candidates",return_value={"candidates":[]})
    @patch("xilon.remediation_queue.start")
    def test_blocked(self,start,candidates):
        with self.assertRaises(ValueError):
            launch_candidate(None,"id","package",None)
        start.assert_not_called()
