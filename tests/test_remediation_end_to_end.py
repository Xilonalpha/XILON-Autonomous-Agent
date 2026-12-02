import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon import remediation_flow as flow

class RemediationEndToEnd(unittest.TestCase):
    def test_queued_to_validated_without_publication(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        package="com.example.app"
        repo="owner/repo"
        with patch.dict("os.environ",{"XILON_WORKFLOWS":repo+":build.yml"}), patch.object(flow,"records",return_value=[{"id":i,"packages":[package],"evidence_partial":False,"assessment":{"scope":"application"}} for i in ("incident",)]), patch.object(flow,"remediation_plan",return_value={"packages":[package],"tasks":[{"destination":"source","category":"privacy"}]}):
            key=flow.start(store,"incident",package,"build.yml","bundle",lambda _:repo)["id"]
        with patch.object(flow,"draft",return_value={"repository":repo}), patch.object(flow,"launch") as launch, patch.object(flow,"enable"):
            flow.tick(store,None)
            pipeline=flow.status(store,key)["pipeline"]
            launch.assert_called_once_with(store,pipeline,"build.yml")
        self.assertEqual(flow.status(store,key)["state"],"waiting_ci")
        with store.db:
            store.db.execute("UPDATE remediation_flows SET due=0 WHERE id=?",(key,))
        artifact={"filename":"bundle.aab","sha256":"a"*64}
        with patch.object(flow,"inspect",return_value={"state":"ci_passed"}), patch.object(flow,"inventory",return_value={"artifacts":[{"name":"bundle","expired":False,"id":1}],"partial":False}), patch.object(flow,"download",return_value=artifact):
            flow.tick(store,None)
        self.assertEqual(flow.status(store,key)["state"],"artifact_ready")
        evidence={"state":"temporary_edit_validated","signature_verified":True,"pipeline":pipeline,"sha256":artifact["sha256"],"version_code":1}
        with patch.object(flow,"validate",return_value=evidence) as validate:
            events=flow.tick(store,None)
            validate.assert_called_once_with(store,package,"bundle.aab")
        self.assertEqual(flow.status(store,key)["state"],"validated")
        self.assertFalse(events[0]["publication_authorized"])
        self.assertFalse(flow.status(store,key)["publication_authorized"])
