import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon import remediation_flow as flow

class RemediationReservation(unittest.TestCase):
    def test_duplicate_package_blocked_across_incidents(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        package="com.example.app"
        repo="owner/repo"
        with patch.dict("os.environ",{"XILON_WORKFLOWS":repo+":build.yml"}), patch.object(flow,"records",return_value=[{"id":i,"packages":[package],"evidence_partial":False,"assessment":{"scope":"application"}} for i in ("first","second")]), patch.object(flow,"remediation_plan",return_value={"packages":[package],"tasks":[{"destination":"source","category":"privacy"}]}):
            flow.start(store,"first",package,"build.yml","bundle",lambda _:repo)
            with self.assertRaises(ValueError):
                flow.start(store,"second",package,"build.yml","bundle",lambda _:repo)
        self.assertEqual(store.db.execute("SELECT count(*) FROM remediation_flows").fetchone()[0],1)
        self.assertFalse(store.db.in_transaction)
