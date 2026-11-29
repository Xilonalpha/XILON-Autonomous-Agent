import unittest
import json
import time
from unittest.mock import patch
from xilon.core import Store
from xilon.media_publish import init
from xilon.instagram import publish
from xilon.retry_controller import initialize
from xilon.recovery import report

class CrossModuleAudit(unittest.TestCase):
    def test_instagram_approval_rechecked(self):
        store=Store(":memory:")
        init(store)
        payload={"created":time.time(),"description":"original","remote_id":"123"}
        with store.db:
            store.db.execute("INSERT INTO media_uploads VALUES(?,?,?,?,'container_created')",("id","campaign","instagram",json.dumps(payload)))
        with patch.dict("os.environ",{"XILON_SOCIAL_ENABLED":"instagram","XILON_SOCIAL_NO_COST_CONFIRMED":"instagram"}), patch("xilon.marketing.get",return_value={"state":"approved","posts":{"instagram":"changed"}}), patch("xilon.instagram.call") as remote:
            with self.assertRaises(ValueError):
                publish(store,"id")
            remote.assert_not_called()
        store.db.close()
    def test_retry_limits_visible(self):
        store=Store(":memory:")
        initialize(store)
        with store.db:
            store.db.execute("INSERT INTO retry_control(id,attempts,state,due,seen) VALUES('id',0,'ai_limit_reached',0,'[]')")
        self.assertEqual(report(store)["retry_control"][0]["state"],"ai_limit_reached")
        store.db.close()
