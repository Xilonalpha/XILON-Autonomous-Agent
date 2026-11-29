import unittest
from xilon.core import Store
from xilon.recovery import recover,report

class RecoveryTests(unittest.TestCase):
    def test_no_replay(self):
        s=Store(":memory:")
        s.db.execute("CREATE TABLE publication_plans(id TEXT,state TEXT)")
        s.db.executemany("INSERT INTO publication_plans VALUES(?,?)",[("a","executing"),("b","validated")])
        self.assertEqual(recover(s),{"publication_plans":1})
        self.assertEqual(recover(s),{})
        self.assertEqual(report(s)["publication_plans"],[{"id":"a","state":"reconciliation_required"}])
        self.assertEqual(s.db.execute("SELECT state FROM publication_plans WHERE id='b'").fetchone()[0],"validated")
