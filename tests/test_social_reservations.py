import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.scheduler import init
from xilon.social import publish

class SocialReservations(unittest.TestCase):
    def test_manual_cannot_override_schedule(self):
        store=Store(":memory:")
        init(store)
        with store.db:
            store.db.execute("INSERT INTO social_schedule VALUES('s','c','x',0,'scheduled','{}')")
        with patch.dict("os.environ",{"XILON_SOCIAL_ENABLED":"x","XILON_SOCIAL_NO_COST_CONFIRMED":"x"}), patch("xilon.social.get",return_value={"state":"approved","posts":{"x":"test"}}), patch("xilon.social.send") as send:
            with self.assertRaises(ValueError):
                publish(store,"c","x")
            send.assert_not_called()
            with store.db:
                store.db.execute("UPDATE social_schedule SET state='executing'")
            send.return_value={"remote_id":"123"}
            self.assertEqual(publish(store,"c","x",schedule_id="s")["state"],"published")
            with self.assertRaises(ValueError):
                publish(store,"c","x",schedule_id="s")
            self.assertEqual(send.call_count,1)
        store.db.close()
