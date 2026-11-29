import tempfile
import unittest
from pathlib import Path
from xilon.instance_lock import exclusive_worker

class InstanceLockTests(unittest.TestCase):
    def test_exclusive_and_released(self):
        with tempfile.TemporaryDirectory() as directory:
            path=str(Path(directory)/"agent.sqlite")
            with exclusive_worker(path):
                with self.assertRaises(RuntimeError):
                    with exclusive_worker(path):
                        self.fail("duplicate worker")
            with exclusive_worker(path):
                pass
