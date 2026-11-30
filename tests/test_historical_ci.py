import unittest
from unittest.mock import Mock
from xilon.historical_ci import unchanged_sources

class HistoricalCITests(unittest.TestCase):
    def test_comparison(self):
        dev=Mock()
        dev.read.side_effect=[{"sha":"a"},{"sha":"c"},RuntimeError()]
        candidates=[{"path":p,"blob_sha":"a","state":"exists_at_failed_commit"} for p in ("a.kt","b.kt","c.kt")]
        self.assertEqual([x["state"] for x in unchanged_sources(dev,candidates,"head")],["unchanged","changed","unverified"])
        self.assertEqual(dev.read.call_count,3)
    def test_unverified_not_read(self):
        dev=Mock()
        self.assertEqual(unchanged_sources(dev,[{"state":"unverified"}],"head"),[])
        dev.read.assert_not_called()
