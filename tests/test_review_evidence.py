import unittest
import json
from unittest.mock import patch
from xilon.core import Store
from xilon import review_monitor as monitor

class ReviewEvidence(unittest.TestCase):
    def test_shared_release_not_exact(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        monitor.init(store)
        with store.db:
            store.db.execute("INSERT INTO publication_plans VALUES(?,?,?)",("id",json.dumps({"package":"com.example.app","track":"production","version_code":"42"}),"draft_submitted"))
        with patch.object(monitor,"inspect_tracks",return_value={"tracks":[{"track":"production","releases":[{"versionCodes":["42","43"],"status":"completed"}]}]}):
            result=monitor.observe(store,"id")
        self.assertTrue(result["remote_version_observed"])
        self.assertFalse(result["exact_version_release"])
        self.assertIsNone(result["review_approved"])
