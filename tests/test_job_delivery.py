import unittest
from xilon.core import Store
from xilon.job_delivery import reconcile

class DeliveryTests(unittest.TestCase):
    def test_recovery_and_deduplication(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        key=store.enqueue("status","123")
        store.claim()
        store.finish(key,{"ok":True})
        calls=[]
        def queue(store,owner,key,result):
            calls.append((key,result))
        reconcile(store,1,queue)
        reconcile(store,1,queue)
        self.assertEqual(calls,[("job:"+key,{"ok":True})])
    def test_interrupted_not_replayed(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        key=store.enqueue("/apply test","124")
        store.claim()
        store.recover()
        calls=[]
        reconcile(store,1,lambda s,o,k,r:calls.append(r))
        self.assertEqual(calls[0]["state"],"interrupted")
        self.assertIsNone(store.claim())
