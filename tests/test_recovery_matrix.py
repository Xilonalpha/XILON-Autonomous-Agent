import unittest
from xilon.core import Store
from xilon.recovery import RULES,recover,report

class RecoveryMatrixTests(unittest.TestCase):
    def test_all_interrupted_states_are_quarantined_idempotently(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        special={"social_posts":"campaign TEXT,platform TEXT","release_handoffs":"remediation TEXT,plan TEXT","lifecycle_campaigns":"release_id TEXT,campaign TEXT"}
        for table,states in RULES.items():
            columns=special.get(table,"id TEXT")
            store.db.execute("CREATE TABLE "+table+" ("+columns+",state TEXT)")
            n=2 if table in special else 1
            for i,state in enumerate((*states,"completed")):
                store.db.execute("INSERT INTO "+table+" VALUES ("+",".join("?" for _ in range(n+1))+")",tuple([str(i)]*n+[state]))
        store.db.commit()
        self.assertEqual(recover(store),{table:len(states) for table,states in RULES.items()})
        self.assertEqual(recover(store),{})
        result=report(store)
        for table,states in RULES.items():
            self.assertEqual(len(result[table]),len(states))
            self.assertTrue(all(row["state"]=="reconciliation_required" for row in result[table]))
            self.assertEqual(store.db.execute("SELECT count(*) FROM "+table+" WHERE state='completed'").fetchone()[0],1)
