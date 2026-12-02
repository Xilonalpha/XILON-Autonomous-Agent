import unittest
from unittest.mock import patch
from xilon.work_release_readiness import inspect

class ReadinessTests(unittest.TestCase):
    @patch("xilon.work_release_readiness.status",return_value={"package":"example.app","state":"waiting_ci"})
    @patch("xilon.work_release_readiness.check")
    def test_waiting(self,check,status):
        self.assertFalse(inspect(None,"a",lambda p:p)["ready_for_draft"])
        check.assert_not_called()
    @patch("xilon.work_release_readiness.status",return_value={"package":"example.app","state":"validated","pipeline":"p","artifact":{"filename":"a.aab","sha256":"a"},"validation":{"sha256":"b"}})
    def test_mismatch(self,status):
        self.assertEqual(inspect(None,"a",lambda p:p)["blockers"],["validation_evidence_incompatible"])
