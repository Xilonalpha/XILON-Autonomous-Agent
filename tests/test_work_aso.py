import unittest
from xilon.work_aso import lint

class ASOTests(unittest.TestCase):
    def test_lengths(self):
        self.assertEqual(lint({"shortDescription":"a"*81})[0]["reason"],"length")
    def test_promotional_title(self):
        self.assertTrue(lint({"title":"Best App"}))
    def test_unknown_field(self):
        self.assertEqual(lint({"unknown":"text"})[0]["reason"],"invalid_field")
    def test_plain_copy(self):
        self.assertEqual(lint({"shortDescription":"Explore your saved observations."}),[])
