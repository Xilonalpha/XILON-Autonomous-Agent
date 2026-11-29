import unittest
import time
import json
from unittest.mock import patch
from xilon.core import Store
from xilon.remediation_flow import init,tick,status

class RemediationIntegration(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
        init(self.store)
        self.payload={"created":time.time(),"package":"com.example","pipeline":"pipeline","artifact_name":"bundle"}
        with self.store.db:
            self.store.db.execute("INSERT INTO remediation_flows VALUES(?,?,'waiting_ci',0)",("flow",json.dumps(self.payload)))
    def tearDown(self):
        self.store.db.close()
    @patch("xilon.remediation_flow.validate")
    @patch("xilon.remediation_flow.download",return_value={"filename":"bundle.aab","sha256":"hash"})
    @patch("xilon.remediation_flow.inventory",return_value={"artifacts":[{"id":1,"name":"bundle","expired":False}],"partial":False})
    @patch("xilon.remediation_flow.inspect",return_value={"state":"ci_passed"})
    def test_validation_gate(self,inspect,inventory,download,validate):
        tick(self.store,None)
        self.assertEqual(status(self.store,"flow")["state"],"artifact_ready")
        validate.assert_not_called()
        validate.return_value={"state":"temporary_edit_validated","signature_verified":True,"pipeline":"pipeline","sha256":"hash","version_code":1}
        tick(self.store,None)
        self.assertEqual(status(self.store,"flow")["state"],"validated")
        self.assertFalse(status(self.store,"flow")["publication_authorized"])
    @patch("xilon.remediation_flow.inspect",return_value={"state":"reconciliation_required"})
    def test_uncertain_pipeline(self,inspect):
        tick(self.store,None)
        self.assertEqual(status(self.store,"flow")["state"],"reconciliation_required")
    @patch("xilon.remediation_flow.validate",return_value={"state":"temporary_edit_validated"})
    def test_incomplete_evidence(self,validate):
        self.payload["artifact"]={"filename":"bundle.aab","sha256":"hash"}
        with self.store.db:
            self.store.db.execute("UPDATE remediation_flows SET state='artifact_ready',payload=?",(json.dumps(self.payload),))
        tick(self.store,None)
        self.assertEqual(status(self.store,"flow")["state"],"reconciliation_required")
