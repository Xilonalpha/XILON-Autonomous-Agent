import unittest
from unittest.mock import patch
from xilon.remediation_release import prepare_release

class RemediationReleaseTests(unittest.TestCase):
    @patch("xilon.remediation_release.status")
    def test_unvalidated(self,status):
        status.return_value={"state":"waiting_ci"}
        with self.assertRaises(ValueError):
            prepare_release(None,"id","internal")
    @patch("xilon.remediation_release.check")
    @patch("xilon.remediation_release.status")
    def test_wrong_pipeline(self,status,check):
        status.return_value={"state":"validated","artifact":{"filename":"a.aab"},"package":"com.example","pipeline":"one"}
        check.return_value={"pipeline":"two"}
        with self.assertRaises(ValueError):
            prepare_release(None,"id","internal")
