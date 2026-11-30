import sqlite3
import unittest
from types import SimpleNamespace
from xilon.work_queue import enqueue, tick, recover
from xilon.work_tasks import status

class WorkQueueTests(unittest.TestCase):
    def setUp(self):
        self.store=SimpleNamespace(db=sqlite3.connect(":memory:"))
        self.addCleanup(self.store.db.close)
        self.events=[]
    def deliver(self,key,result):
        self.events.append((key,result))
    def test_completion_and_delivery(self):
        key=enqueue(self.store,"audit")["task_id"]
        def runner(goal,history,checkpoint):
            checkpoint([{"action":"inspect"}])
            return {"state":"model_finished","verified":False}
        tick(self.store,runner,self.deliver)
        self.assertEqual(status(self.store,key)["history"],[{"action":"inspect"}])
        tick(self.store,runner,self.deliver)
        tick(self.store,runner,self.deliver)
        self.assertEqual(len(self.events),1)
        self.assertEqual(self.events[0][0],key)
    def test_retry_limit(self):
        key=enqueue(self.store,"audit")["task_id"]
        for _ in range(3):
            with self.store.db:
                self.store.db.execute("UPDATE work_queue SET due=0")
            tick(self.store,lambda *a:{"state":"step_limit"},self.deliver)
        self.assertEqual(status(self.store,key)["state"],"step_limit")
        self.assertEqual(self.store.db.execute("SELECT attempts FROM work_queue").fetchone()[0],3)
    def test_recovery_requires_review(self):
        key=enqueue(self.store,"audit")["task_id"]
        with self.store.db:
            self.store.db.execute("UPDATE work_tasks SET state='running'")
        recover(self.store)
        self.assertEqual(status(self.store,key)["state"],"interrupted")
        tick(self.store,lambda *a:self.fail("unexpected replay"),self.deliver)
        self.assertEqual(self.events[0][1]["reason"],"worker_restart_requires_review")
    def test_invalid_goal(self):
        with self.assertRaises(ValueError):
            enqueue(self.store," ")
