import unittest
from xilon.security_audit import audit

class SecurityAuditTests(unittest.TestCase):
    def test_invalid_config_redacted(self):
        result=audit({"XILON_PACKAGE_REPOSITORIES":"SECRET_INVALID","XILON_GROQ_RPM":"bad","GROQ_API_KEY":"SECRET_KEY"})
        self.assertFalse(result["local_checks_passed"])
        self.assertNotIn("SECRET",str(result))
    def test_unapproved_workflow(self):
        result=audit({"XILON_WORKFLOWS":"owner/repo:build.yml"})
        self.assertIn("invalid_workflow",[f["code"] for f in result["findings"]])
    def test_empty(self):
        self.assertTrue(audit({})["local_checks_passed"])
        self.assertFalse(audit({})["billing_verified"])
