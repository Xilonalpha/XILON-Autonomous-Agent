import json
import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon import remediation_flow as flow

class WaitingTests(unittest.TestCase):
    def test_pending_ci_does_not_require_retry_table(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        flow.init(store)
        with store.db:
            store.db.execute("INSERT INTO remediation_flows VALUES(?,?,?,?)",("test",json.dumps({"pipeline":"job"}),"waiting_ci",0))
        with patch.object(flow,"inspect",return_value={"state":"waiting_ci"}), patch.object(flow.time,"time",return_value=100):
            self.assertEqual(flow.tick(store,None),[])
        self.assertEqual(flow.status(store,"test")["state"],"waiting_ci")
        self.assertEqual(store.db.execute("SELECT due FROM remediation_flows WHERE id='test'").fetchone()[0],220)
