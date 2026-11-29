import unittest
import json
import time
from unittest.mock import patch
from xilon.core import Store
from xilon.media_publish import init,execute

class MediaApprovalTests(unittest.TestCase):
    def test_changed_caption_blocks_upload(self):
        store=Store(":memory:")
        init(store)
        payload={"description":"original","title":"App","created":time.time(),"sha256":"hash"}
        with store.db:
            store.db.execute("INSERT INTO media_uploads VALUES(?,?,?,?,'prepared')",("id","campaign","youtube",json.dumps(payload)))
        with patch.dict("os.environ",{"XILON_SOCIAL_ENABLED":"youtube","XILON_SOCIAL_NO_COST_CONFIRMED":"youtube"}), patch("xilon.media_publish.get",return_value={"state":"approved","posts":{"youtube":"changed"},"listing":{"title":"App"}}), patch("xilon.media_publish.youtube") as upload:
            with self.assertRaises(ValueError):
                execute(store,"id")
            upload.assert_not_called()
        self.assertEqual(store.db.execute("SELECT state FROM media_uploads").fetchone()[0],"prepared")
        store.db.close()
