import unittest
from xilon.core import Store
from xilon.recovery import recover,report
from xilon.release_handoff import init as handoff_init
from xilon.lifecycle import init as lifecycle_init

class BridgeRecoveryTests(unittest.TestCase):
    def test_restart(self):
        store=Store(":memory:")
        handoff_init(store)
        lifecycle_init(store)
        with store.db:
            store.db.execute("INSERT INTO release_handoffs VALUES('flow','internal','plan','validating',0)")
            store.db.execute("INSERT INTO lifecycle_campaigns VALUES('release',NULL,'preparing',0)")
        self.assertEqual(recover(store),{"release_handoffs":1,"lifecycle_campaigns":1})
        self.assertEqual(recover(store),{})
        result=report(store)
        self.assertEqual(result["release_handoffs"][0]["plan"],"plan")
        self.assertEqual(result["lifecycle_campaigns"][0]["release_id"],"release")
