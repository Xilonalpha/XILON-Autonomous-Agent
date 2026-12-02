import json
import time
import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.publisher import init,ensure_available
from xilon.release_handoff import init as handoff_init,validate_draft

class ExpiredPublicationTests(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
        self.addCleanup(self.store.db.close)
        init(self.store)
    def test_expired_local_plan_does_not_block(self):
        payload=json.dumps({"package":"com.example","sha256":"a","created":time.time()-90000})
        with self.store.db:
            self.store.db.execute("INSERT INTO publication_plans VALUES(?,?,'validated')",("old",payload))
        ensure_available(self.store,"com.example","a")
        with self.store.db:
            self.store.db.execute("UPDATE publication_plans SET state='reconciliation_required'")
        with self.assertRaises(ValueError):
            ensure_available(self.store,"com.example","a")
    def test_cancelled_handoff_can_restart(self):
        handoff_init(self.store)
        with self.store.db:
            self.store.db.execute("INSERT INTO publication_plans VALUES('old','{}','cancelled')")
            self.store.db.execute("INSERT INTO release_handoffs VALUES('flow','internal','old','validated',0)")
        with patch("xilon.release_handoff.prepare_release",return_value={"publication_plan":{"id":"new"}}), patch("xilon.release_handoff.execute",return_value={"state":"validated"}), patch("xilon.release_handoff.inspect",return_value={"state":"validated"}), patch("xilon.release_handoff.status",return_value={"id":"new","state":"validated"}), patch("xilon.release_handoff.verify_link") as verify_link:
            validate_draft(self.store,"flow","internal")
            verify_link.assert_called_once_with(self.store,"flow",{"id":"new","state":"validated"},"internal")
        self.assertEqual(self.store.db.execute("SELECT plan FROM release_handoffs WHERE remediation='flow'").fetchone()[0],"new")
