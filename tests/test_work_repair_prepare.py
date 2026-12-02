import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from xilon.work_repair import prepare

class RepairPrepareTests(unittest.TestCase):
    def setUp(self):
        self.store=SimpleNamespace(db=sqlite3.connect(":memory:"))
        self.addCleanup(self.store.db.close)
    @patch.dict("os.environ",{"XILON_WORK_REPAIR":"1"})
    @patch("xilon.remediation_router.diagnose",return_value={"executor":"policy","state":"ready_for_owner_start"})
    def test_duplicate_proposal(self,diagnose):
        first=prepare(self.store,"notice","example.app",None)
        second=prepare(self.store,"notice","example.app",None)
        self.assertEqual(first["id"],second["id"])
        self.assertFalse(first["publication_authorized"])
    @patch.dict("os.environ",{"XILON_WORK_REPAIR":"0"})
    def test_disabled(self):
        with self.assertRaises(ValueError):
            prepare(self.store,"notice","example.app",None)
