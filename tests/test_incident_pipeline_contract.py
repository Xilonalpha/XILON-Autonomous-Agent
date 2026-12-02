import json
import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.account_guard import records
from xilon.remediation_queue import candidates, launch_candidate
from xilon import remediation_flow as flow

class IncidentPipelineContract(unittest.TestCase):
    def test_persisted_incident_to_queued_flow(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        records(store)
        package="com.example.app"
        repo="owner/repo"
        env={"XILON_WORKFLOWS":repo+":build.yml","XILON_REMEDIATION_TARGETS":json.dumps({package:{"workflow":"build.yml","artifact":"bundle"}})}
        for key,category,destination in (("test-app","privacy","privacy_audit"),("test-account","privacy","account_console")):
            record={"id":key,"packages":[package],"evidence_partial":False,"assessment":{"scope":"application" if key=="test-app" else "account","matches":[{"category":category,"destination":destination}]}}
            with store.db:
                store.db.execute("INSERT INTO play_incidents VALUES (?,?,?)",(key,json.dumps(record),1))
        with patch.dict("os.environ",env):
            result=candidates(store,lambda _:repo)
            by_id={item["incident"]:item for item in result["candidates"]}
            self.assertEqual(by_id["test-app"]["state"],"ready_for_owner_start")
            self.assertEqual(by_id["test-account"]["state"],"blocked")
            self.assertFalse(result["publication_authorized"])
            with self.assertRaises(ValueError):
                launch_candidate(store,"test-account",package,lambda _:repo)
            key=launch_candidate(store,"test-app",package,lambda _:repo)["id"]
            self.assertEqual(flow.status(store,key)["state"],"queued")
            self.assertFalse(flow.status(store,key)["publication_authorized"])
