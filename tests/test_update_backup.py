import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from xilon.update_backup import snapshot

class UpdateBackupTests(unittest.TestCase):
    def test_existing_database(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            source=root/"live.sqlite"
            with closing(sqlite3.connect(source)) as db:
                db.execute("CREATE TABLE example(value INTEGER)")
                db.execute("INSERT INTO example VALUES(42)")
                db.commit()
            with patch.dict(os.environ,{"XILON_BACKUP_DIR":str(root/"backup")}):
                result=snapshot(source)
            self.assertTrue(result["integrity_ok"])
            with closing(sqlite3.connect(root/"backup"/result["filename"])) as db:
                self.assertEqual(db.execute("SELECT value FROM example").fetchone()[0],42)
    def test_missing_source_not_created(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/"missing.sqlite"
            with self.assertRaises(FileNotFoundError):
                snapshot(source)
            self.assertFalse(source.exists())
