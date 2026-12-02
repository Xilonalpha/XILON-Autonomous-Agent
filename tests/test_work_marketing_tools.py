import unittest
from unittest.mock import patch
from xilon.work_tools import account_dispatch
from xilon.work_plan import validate

class MarketingTools(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_WORK_ACCOUNT_TOOLS":"1"})
    @patch("xilon.work_marketing.draft",return_value={"published":False})
    def test_draft(self,draft):
        args={"package":"example.app","language":"ro","platform":"facebook"}
        plan=[{"id":"a","tool":"marketing_draft","args":args,"depends_on":[]}]
        self.assertEqual(validate(plan),plan)
        self.assertFalse(account_dispatch("marketing_draft",args,object(),None,None,None)["published"])
        draft.assert_called_once_with("example.app","ro","facebook",None)
    def test_extra_arguments_rejected(self):
        with self.assertRaises(ValueError):
            validate([{"id":"a","tool":"campaign_status","args":{"id":"a"*32,"publish":"yes"},"depends_on":[]}])
