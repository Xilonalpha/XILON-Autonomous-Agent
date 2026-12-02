import unittest
from unittest.mock import patch
from xilon import remediation_router as router

class RouterTests(unittest.TestCase):
    def setUp(self):
        self.record={"id":"incident","packages":["app"],"evidence_partial":False,"assessment":{"scope":"application"}}
        self.project=lambda package:"owner/repo"

    def test_partial_evidence_blocked(self):
        self.record["evidence_partial"]=True
        with patch.object(router,"records",return_value=[self.record]):
            with self.assertRaises(ValueError):
                router.diagnose(None,"incident","app",self.project)

    def test_sdk_requires_confirmation(self):
        with patch.object(router,"records",return_value=[self.record]), patch.object(router,"remediation_plan",return_value={"tasks":[{"category":"sdk"}]}), patch.object(router,"notice_plan",return_value={"head":"abc","kind":"targetSdk","new":"36"}):
            result=router.launch(None,"incident","app",self.project)
            self.assertEqual(result["state"],"confirmation_required")
            self.assertFalse(result["release_authorized"])

    def test_stale_confirmation_blocked(self):
        decision={"executor":"gradle","proposal":{"head":"abc","kind":"targetSdk","new":"36"}}
        with patch.object(router,"diagnose",return_value=decision):
            with self.assertRaises(ValueError):
                router.launch(None,"incident","app",self.project,{"head":"old","kind":"targetSdk","version":"36"})

    def test_policy_routes_existing_executor(self):
        with patch.object(router,"diagnose",return_value={"executor":"policy","state":"ready_for_owner_start"}), patch.object(router,"launch_candidate",return_value={"state":"queued"}) as launch:
            self.assertEqual(router.launch(None,"incident","app",self.project)["state"],"queued")
            launch.assert_called_once_with(None,"incident","app",self.project)

if __name__=="__main__":
    unittest.main()
