import unittest
import json
from unittest.mock import patch
from xilon.core import Store
from xilon.publisher import init
from xilon.play_reconcile import confirm_draft

class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
        self.addCleanup(self.store.db.close)
        init(self.store)
        with self.store.db:
            self.store.db.execute("INSERT INTO publication_plans VALUES(?,?,?)",("p",json.dumps({"package":"com.example","track":"internal","version_code":"42"}),"reconciliation_required"))

    @patch("xilon.play_reconcile.inspect_tracks")
    def test_exact_draft(self,inspect):
        inspect.return_value={"tracks":[{"track":"internal","releases":[{"status":"draft","versionCodes":["42"]}]}]}
        self.assertEqual(confirm_draft(self.store,"p")["state"],"draft_submitted")

    @patch("xilon.play_reconcile.inspect_tracks")
    def test_absent_version(self,inspect):
        inspect.return_value={"tracks":[]}
        with self.assertRaises(ValueError):
            confirm_draft(self.store,"p")
        self.assertEqual(self.store.db.execute("SELECT state FROM publication_plans").fetchone()[0],"reconciliation_required")

    @patch("xilon.play_reconcile.inspect_tracks")
    def test_duplicate_track(self,inspect):
        track={"track":"internal","releases":[{"status":"draft","versionCodes":["42"]}]}
        inspect.return_value={"tracks":[track,track]}
        with self.assertRaises(ValueError):
            confirm_draft(self.store,"p")
        self.assertEqual(self.store.db.execute("SELECT state FROM publication_plans").fetchone()[0],"reconciliation_required")

    @patch("xilon.play_reconcile.inspect_tracks")
    def test_shared_version(self,inspect):
        inspect.return_value={"tracks":[{"track":"internal","releases":[{"status":"draft","versionCodes":["42","43"]}]}]}
        with self.assertRaises(ValueError):
            confirm_draft(self.store,"p")
