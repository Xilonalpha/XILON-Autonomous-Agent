import unittest
from unittest.mock import patch
from xilon.commercial import observe

class MediaAnalyticsTests(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_ANALYTICS_ENABLED":"instagram","XILON_SOCIAL_NO_COST_CONFIRMED":"instagram","XILON_META_API_VERSION":"v23.0","XILON_INSTAGRAM_TOKEN":"test"},clear=True)
    @patch("xilon.commercial.fetch",return_value={"id":"123","like_count":0,"comments_count":2})
    def test_instagram(self,fetch):
        self.assertEqual(observe("instagram","123"),{"like_count":0,"comments_count":2})
