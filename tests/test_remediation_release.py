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

    @patch("xilon.remediation_release.prepare")
    @patch("xilon.remediation_release.check")
    @patch("xilon.remediation_release.status")
    def test_validation_binding(self,status,check,prepare):
        sha="a"*64
        flow={"state":"validated","artifact":{"filename":"a.aab","sha256":sha},"package":"com.example","pipeline":"one"}
        status.return_value=flow
        check.return_value={"pipeline":"one","sha256":sha}
        with self.assertRaises(ValueError):
            prepare_release(None,"id","internal")
        flow["validation"]={"sha256":"b"*64,"pipeline":"one","signature_verified":True,"state":"temporary_edit_validated","version_code":1}
        with self.assertRaises(ValueError):
            prepare_release(None,"id","internal")
        prepare.assert_not_called()
        flow["validation"]["sha256"]=sha
        prepare.return_value={"id":"plan","sha256":sha,"package":"com.example","track":"internal"}
        self.assertFalse(prepare_release(None,"id","internal")["publication_authorized"])
        prepare.assert_called_once_with(None,"com.example","a.aab","internal")
