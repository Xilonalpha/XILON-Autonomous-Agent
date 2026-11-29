import unittest
from xilon.core import Store

class CoreTest(unittest.TestCase):
    def test_dedup_and_claim(self):
        s = Store(":memory:")
        a = s.enqueue("status", "1")
        self.assertEqual(a, s.enqueue("status", "1"))
        self.assertEqual(s.claim()["id"], a)
        self.assertIsNone(s.claim())
        s.finish(a, {"ok": True})
        self.assertEqual(s.status()[0]["state"], "done")

    def test_recovery(self):
        s = Store(":memory:")
        s.enqueue("status")
        s.claim()
        s.recover()
        self.assertEqual(s.status()[0]["state"], "interrupted")
