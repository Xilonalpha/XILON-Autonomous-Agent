import json
import sqlite3
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from xilon.work_campaign import init
from xilon.work_campaign_executor import tick

@patch.dict("os.environ",{"XILON_WORK_AUTO_PUBLISH":"1","XILON_WORK_AUTO_PUBLISH_PACKAGES":"example.app","XILON_WORK_AUTO_PUBLISH_PLATFORMS":"facebook"})
class CampaignExecutorTests(unittest.TestCase):
    def setUp(self):
        self.store=SimpleNamespace(db=sqlite3.connect(":memory:"))
        self.addCleanup(self.store.db.close)
        init(self.store)
    def insert(self,state="ready",age=10,package="example.app"):
        with self.store.db:
            self.store.db.execute("INSERT INTO work_campaigns VALUES(?,?,?,?)",("a",json.dumps({"package":package,"platform":"facebook"}),time.time()-age,state))
    @patch("xilon.work_campaign_executor.publish")
    def test_pending_never_publishes(self,publish):
        self.insert("pending_approval")
        self.assertEqual(tick(self.store),[])
        publish.assert_not_called()
    @patch("xilon.work_campaign_executor.publish")
    def test_scope(self,publish):
        self.insert(package="other.app")
        self.assertEqual(tick(self.store),[])
        publish.assert_not_called()
    @patch("xilon.work_campaign_executor.publish")
    def test_expired(self,publish):
        self.insert(age=90000)
        self.assertEqual(tick(self.store)[0]["state"],"expired")
        publish.assert_not_called()
    @patch("xilon.work_campaign_executor.publish",side_effect=RuntimeError())
    def test_uncertain_not_replayed(self,publish):
        self.insert()
        self.assertEqual(tick(self.store)[0]["state"],"reconciliation_required")
        self.assertEqual(tick(self.store),[])
        publish.assert_called_once()
