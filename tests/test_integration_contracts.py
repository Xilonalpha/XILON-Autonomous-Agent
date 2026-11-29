"""Offline integration checks for deterministic routes and persistent state."""
import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.natural import resolve_command
from xilon.coordination import execute_steps
from xilon.worker import route

class IntegrationContracts(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
    def tearDown(self):
        self.store.db.close()
    def test_database_route(self):
        self.assertTrue(route("/database-check",self.store)["integrity_ok"])
    def test_security_route(self):
        self.assertIn("findings",route("verifica securitatea",self.store))
    def test_compound_local_routes(self):
        result=route("verifica securitatea si verifica integritatea bazei",self.store)
        self.assertFalse(result["partial"])
        self.assertEqual(len(result["steps"]),2)
        self.assertTrue(result["steps"][1]["result"]["integrity_ok"])
    def test_unknown_clause_no_execution(self):
        with patch("xilon.coordination.resolve_steps",return_value=[]):
            def forbidden(*args):
                self.fail("unexpected dispatch")
            result=execute_steps("test",self.store,forbidden)
            self.assertIn("message",result)
    def test_reconciliation_route(self):
        self.assertIsInstance(route("/reconciliation",self.store),dict)
