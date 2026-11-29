import unittest
from xilon.core import Store
from xilon.supervisor import run,health

class SupervisorTests(unittest.TestCase):
    def test_failure_isolated_and_backoff(self):
        store=Store(":memory:")
        self.addCleanup(store.db.close)
        def broken():
            raise RuntimeError("secret")
        self.assertFalse(run(store,"broken",broken))
        self.assertTrue(run(store,"healthy",lambda: None))
        self.assertFalse(run(store,"broken",lambda: self.fail("backoff ignored")))
        rows={r["name"]:r for r in health(store)["engines"]}
        self.assertEqual(rows["broken"]["last_error"],"RuntimeError")
        self.assertEqual(rows["healthy"]["failures"],0)
