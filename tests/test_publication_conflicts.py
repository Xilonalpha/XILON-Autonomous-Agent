import json
import unittest
from xilon.core import Store
from xilon.publisher import init,ensure_available

class PublicationConflicts(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
        init(self.store)
    def tearDown(self):
        self.store.db.close()
    def insert(self,state):
        with self.store.db:
            self.store.db.execute("INSERT INTO publication_plans VALUES(?,?,?)",("old",json.dumps({"package":"com.example","sha256":"hash"}),state))
    def test_duplicate(self):
        self.insert("draft_submitted")
        with self.assertRaises(ValueError):
            ensure_available(self.store,"com.example","hash")
        ensure_available(self.store,"com.example","different")
    def test_uncertain(self):
        self.insert("reconciliation_required")
        with self.assertRaises(ValueError):
            ensure_available(self.store,"com.example","different")
        ensure_available(self.store,"com.other","hash")
    def test_self(self):
        self.insert("validated")
        ensure_available(self.store,"com.example","hash",exclude="old")
