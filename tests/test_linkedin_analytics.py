import unittest
from unittest.mock import patch
from xilon.commercial import observe

class LinkedInTests(unittest.TestCase):
    @patch.dict("os.environ",{"XILON_ANALYTICS_ENABLED":"linkedin","XILON_SOCIAL_NO_COST_CONFIRMED":"linkedin","XILON_LINKEDIN_VERSION":"202611","XILON_LINKEDIN_TOKEN":"test"},clear=True)
    @patch("xilon.commercial.fetch",return_value={"likesSummary":{"totalLikes":4}})
    def test_missing_comments(self,fetch):
        self.assertEqual(observe("linkedin","urn:li:share:123"),{"likes":4})
