import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.ai import AIUnavailable
from xilon import retry_controller as retry

class RetryBudgetBehavior(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
        self.addCleanup(self.store.db.close)
        retry.initialize(self.store)
        with self.store.db:
            self.store.db.execute("INSERT INTO pipelines VALUES(?,?,?,?,?)",("test","owner/repo","build.yml","ci_failed","{}"))
        retry.enable(self.store,"test")

    def test_ai_budget_exhaustion(self):
        with patch.object(retry,"step",side_effect=AIUnavailable("offline")) as step:
            for i in range(8):
                with self.store.db:
                    self.store.db.execute("UPDATE retry_control SET due=0 WHERE id='test'")
                retry.tick_retries(self.store)
            row=self.store.db.execute("SELECT * FROM retry_control WHERE id='test'").fetchone()
            self.assertEqual(row["ai_failures"],8)
            self.assertEqual(row["attempts"],0)
            self.assertEqual(row["state"],"ai_limit_reached")
            retry.tick_retries(self.store)
            self.assertEqual(step.call_count,8)

    def test_ambiguous_failure_quarantined(self):
        with patch.object(retry,"step",side_effect=RuntimeError("uncertain")):
            retry.tick_retries(self.store)
        row=self.store.db.execute("SELECT state FROM retry_control WHERE id='test'").fetchone()
        self.assertEqual(row[0],"manual_reconciliation")
