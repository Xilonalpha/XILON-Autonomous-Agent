import unittest
from xilon.core import Store
from xilon.remediation_flow import init,status,save

class FlowTests(unittest.TestCase):
    def test_missing(self):
        store=Store(":memory:")
        with self.assertRaises(ValueError):
            status(store,"missing")
    def test_persistence(self):
        store=Store(":memory:")
        init(store)
        store.db.execute("INSERT INTO remediation_flows VALUES('a','{}','queued',0)")
        save(store,"a",{"package":"example"},"validated")
        self.assertEqual(status(store,"a")["state"],"validated")
        self.assertFalse(status(store,"a")["publication_authorized"])
