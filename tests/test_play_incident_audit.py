import unittest
from unittest.mock import patch
from xilon.play_incident_audit import collect

class IncidentAuditTests(unittest.TestCase):
    def test_snapshot_and_failure_isolation(self):
        plan={"packages":["com.example"],"tasks":[{"category":"privacy"},{"category":"subscription_currency"},{"category":"sdk"}]}
        source={"repository":"a/b","head":"abc","candidates":[]}
        with patch("xilon.play_incident_audit.remediation_plan",return_value=plan), patch("xilon.play_incident_audit.billing",return_value={"head":"other"}), patch("xilon.play_incident_audit.privacy",side_effect=RuntimeError):
            result=collect(None,"id","com.example",lambda *_:source)
        self.assertEqual(result["audits"]["billing"]["state"],"snapshot_changed")
        self.assertEqual(result["audits"]["privacy"]["state"],"failed")
        self.assertEqual(result["manual_categories"],["sdk"])
        self.assertTrue(result["partial"])
        self.assertFalse(result["publication_authorized"])
    def test_package_mismatch(self):
        with patch("xilon.play_incident_audit.remediation_plan",return_value={"packages":[]}):
            with self.assertRaises(ValueError):
                collect(None,"id","com.example",None)
