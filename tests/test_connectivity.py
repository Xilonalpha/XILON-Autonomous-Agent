import unittest
from unittest.mock import patch,Mock
from xilon.connectivity import probe

class Connectivity(unittest.TestCase):
    def test_read_only_and_no_secret_output(self):
        with patch.dict("os.environ",{"TELEGRAM_BOT_TOKEN":"123:secret","XILON_GITHUB_TOKEN":"secret","XILON_GMAIL_CREDENTIALS":""},clear=True), patch("xilon.connectivity.requests.get") as get:
            get.side_effect=[Mock(status_code=200,json=lambda:{"ok":True}),Mock(status_code=403)]
            result=probe()
        self.assertEqual(result["services"]["telegram"]["state"],"read_verified")
        self.assertEqual(result["services"]["github"]["state"],"failed")
        self.assertEqual(result["services"]["gmail"]["state"],"not_configured")
        self.assertNotIn("secret",str(result))
        self.assertFalse(result["publication_performed"])
