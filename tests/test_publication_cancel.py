import unittest
from xilon.core import Store
from xilon.publisher import init,cancel

class PublicationCancel(unittest.TestCase):
    def test_only_local_plans_cancelled(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        init(store)
        for state in ("prepared","validated","validation_failed","executing","reconciliation_required","draft_submitted"):
            with store.db:
                store.db.execute("INSERT INTO publication_plans VALUES(?,?,?)",(state,"{}",state))
            if state in ("prepared","validated","validation_failed"):
                self.assertFalse(cancel(store,state)["remote_write"])
            else:
                with self.assertRaises(ValueError):
                    cancel(store,state)
            actual=store.db.execute("SELECT state FROM publication_plans WHERE id=?",(state,)).fetchone()[0]
            self.assertEqual(actual,"cancelled" if state in ("prepared","validated","validation_failed") else state)
