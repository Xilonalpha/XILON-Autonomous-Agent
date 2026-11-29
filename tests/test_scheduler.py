import unittest
from xilon.scheduler import parse_due

class ScheduleTests(unittest.TestCase):
    def test_timezone(self):
        self.assertEqual(parse_due("2027-01-01T01:00:00+01:00"),parse_due("2027-01-01T00:00:00Z"))
    def test_naive(self):
        with self.assertRaises(ValueError):
            parse_due("2027-01-01T00:00:00")
