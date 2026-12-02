import sqlite3
import unittest
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from unittest.mock import patch
from xilon.work_campaign import prepare,status

class CampaignPrepareTests(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_WORK_CAMPAIGNS":"1"})
    @patch("xilon.work_campaign.package_allowed")
    @patch("xilon.work_marketing.draft",return_value={"state":"marketing_draft_unverified","published":False,"text":"Example"})
    def test_pending_only(self,draft,allowed):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        store=SimpleNamespace(db=db)
        when=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
        result=prepare(store,"example.app","ro","facebook",when,None)
        self.assertEqual(status(store,result["id"])["state"],"pending_approval")
        self.assertFalse(result["publication_authorized"])
    @patch.dict("os.environ",{"XILON_WORK_CAMPAIGNS":"0"})
    def test_disabled(self):
        with self.assertRaises(ValueError):
            prepare(None,"example.app","ro","facebook","invalid",None)
