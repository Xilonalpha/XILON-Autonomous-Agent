import json
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from xilon.work_social_metrics import monitor_init,tick,history

class MetricsMonitorTests(unittest.TestCase):
    def setUp(self):
        self.store=SimpleNamespace(db=sqlite3.connect(":memory:"))
        self.addCleanup(self.store.db.close)
        monitor_init(self.store)
        with self.store.db:
            self.store.db.execute("INSERT INTO work_campaigns VALUES(?,?,?,?)",("a",json.dumps({"package":"example.app","platform":"x"}),0,"published"))
    @patch.dict("os.environ",{"XILON_WORK_METRICS_MONITOR":"1"})
    @patch("xilon.work_social_metrics.collect",side_effect=RuntimeError())
    def test_error_backoff(self,collect):
        self.assertIsNone(tick(self.store)[0]["metrics"])
        self.assertEqual(tick(self.store),[])
        collect.assert_called_once()
    @patch("xilon.work_social_metrics.package_allowed")
    def test_missing_metric_not_zero(self,allowed):
        with self.store.db:
            for stamp,metrics in [(1,{"likes":2,"shares":4}),(2,{"likes":5})]:
                self.store.db.execute("INSERT INTO work_social_metrics VALUES(?,?,?)",("a",stamp,json.dumps({"remote_id":"1","metrics":metrics})))
        self.assertEqual(history(self.store,"a")["delta"],{"likes":3})
