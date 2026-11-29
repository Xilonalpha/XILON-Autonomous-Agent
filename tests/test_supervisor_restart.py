import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from xilon.core import Store
from xilon.supervisor import run,health

class SupervisorRestartTests(unittest.TestCase):
    def test_backoff_survives_restart_and_other_engine_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=str(Path(tmp)/"worker.sqlite")
            first=Store(path)
            try:
                with patch("xilon.supervisor.time.time",return_value=100):
                    self.assertFalse(run(first,"failed",Mock(side_effect=RuntimeError("private"))))
            finally:
                first.db.close()
            second=Store(path)
            try:
                callback=Mock()
                with patch("xilon.supervisor.time.time",return_value=101):
                    self.assertFalse(run(second,"failed",callback))
                    callback.assert_not_called()
                    self.assertTrue(run(second,"healthy",callback))
                    rows={r["name"]:r for r in health(second)["engines"]}
                    self.assertEqual(rows["failed"]["state"],"backoff")
                    self.assertEqual(rows["failed"]["retry_in_seconds"],9)
                    self.assertEqual(rows["failed"]["last_error"],"RuntimeError")
                with patch("xilon.supervisor.time.time",return_value=110):
                    self.assertTrue(run(second,"failed",callback))
                    self.assertEqual(health(second)["engines"][0]["state"],"last_cycle_ok")
            finally:
                second.db.close()
