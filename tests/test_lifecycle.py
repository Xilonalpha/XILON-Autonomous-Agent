import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.lifecycle import prepare_campaign

class LifecycleTests(unittest.TestCase):
    @patch("xilon.lifecycle.prepare")
    @patch("xilon.lifecycle.observe",return_value={"track":"production","remote_version_observed":True,"observed_statuses":["draft"]})
    def test_draft_blocked(self,observe,prepare):
        with self.assertRaises(ValueError):
            prepare_campaign(Store(":memory:"),"release","ro",["x"])
        prepare.assert_not_called()
    @patch("xilon.lifecycle.prepare",return_value={"id":"campaign","state":"draft"})
    @patch("xilon.lifecycle.observe",return_value={"track":"production","remote_version_observed":True,"observed_statuses":["completed"],"exact_version_release":True,"package":"com.example"})
    def test_completed(self,observe,prepare):
        store=Store(":memory:")
        result=prepare_campaign(store,"release","ro",["x"])
        self.assertFalse(result["publication_authorized"])
        with self.assertRaises(ValueError):
            prepare_campaign(store,"release","ro",["x"])
        self.assertEqual(prepare.call_count,1)

    def test_missing_or_ambiguous_evidence_blocked(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        evidence={"track":"production","remote_version_observed":True,"observed_statuses":["completed"],"package":"com.example"}
        with patch("xilon.lifecycle.prepare") as prepare:
            for extra in ({},{"exact_version_release":False}):
                with patch("xilon.lifecycle.observe",return_value={**evidence,**extra}):
                    with self.assertRaises(ValueError):
                        prepare_campaign(store,"release","ro",["x"])
            prepare.assert_not_called()
