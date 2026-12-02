import unittest
from xilon.review_monitor import observation_health

class ObservationHealthTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(observation_health({},10000),"not_observed")
    def test_stale(self):
        self.assertEqual(observation_health({"observed_at":1},10000),"stale")
    def test_failed(self):
        self.assertEqual(observation_health({"observed_at":9999,"observation_error":"Timeout"},10000),"observation_failed")
    def test_recent(self):
        self.assertEqual(observation_health({"observed_at":9999},10000),"recent")
