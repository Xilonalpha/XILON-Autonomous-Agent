import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.retry_controller import initialize,tick_retries
from xilon.ai import AIUnavailable

class RetryBudgetTests(unittest.TestCase):
    def test_migration(self):
        store=Store(":memory:")
        store.db.execute("CREATE TABLE retry_control(id TEXT PRIMARY KEY,attempts INTEGER,state TEXT,due REAL,seen TEXT)")
        store.db.execute("INSERT INTO retry_control VALUES('test',0,'enabled',0,'[]')")
        initialize(store)
        initialize(store)
        self.assertEqual(store.db.execute("SELECT ai_failures FROM retry_control").fetchone()[0],0)
        store.db.close()
