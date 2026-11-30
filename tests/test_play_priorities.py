import unittest
from unittest.mock import patch
from xilon.play_priorities import report

class PlayPriorityTests(unittest.TestCase):
    def test_account_first_and_no_release(self):
        records=[{"id":"app","assessment":{"scope":"application","version_codes":[9]}},{"id":"account","assessment":{"scope":"account"}}]
        def plan(store,key):
            return {"packages":["com.example.app"] if key=="app" else [],"tasks":[{"category":"privacy","checks":["audit"]}]}
        with patch("xilon.play_priorities.records",return_value=records), patch("xilon.play_priorities.remediation_plan",side_effect=plan), patch("xilon.play_priorities.candidates",return_value={"candidates":[{"incident":"app","package":"com.example.app","state":"blocked","reason":"target_not_configured"}]}):
            result=report(None,None)
        self.assertEqual(result["play_priorities"][0]["state"],"owner_console_review")
        self.assertEqual(result["play_priorities"][1]["blocker"],"target_not_configured")
        self.assertFalse(result["publication_authorized"])
        self.assertFalse(result["console_verified"])
