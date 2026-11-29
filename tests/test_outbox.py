import unittest
from xilon.core import Store
from xilon.outbox import enqueue, flush

class OutboxTest(unittest.TestCase):
    def test_retry(self):
        store=Store(":memory:")
        enqueue(store,"a",{"text":"hello"})
        enqueue(store,"a",{"text":"duplicate"})
        def fail(**kw):
            raise OSError()
        flush(store,fail,now=100)
        received=[]
        flush(store,lambda **kw: received.append(kw),now=101)
        self.assertEqual(received,[])
        flush(store,lambda **kw: received.append(kw),now=131)
        flush(store,lambda **kw: received.append(kw),now=200)
        self.assertEqual(received,[{"text":"hello"}])
        store.db.close()
