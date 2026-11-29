import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from xilon.core import Store
from xilon.backup import create,integrity

class BackupTests(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            store=Store(":memory:")
            key=store.enqueue("test")
            with patch.dict(os.environ,{"XILON_BACKUP_DIR":directory}):
                result=create(store)
            path=Path(directory)/result["filename"]
            with closing(sqlite3.connect(path)) as db:
                self.assertTrue(integrity(db)["integrity_ok"])
                self.assertEqual(db.execute("SELECT id FROM jobs").fetchone()[0],key)
            self.assertEqual(path.stat().st_mode & 0o077,0)
            store.db.close()
