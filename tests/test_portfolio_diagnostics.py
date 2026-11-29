import unittest
from unittest.mock import patch
from xilon.portfolio_diagnostics import audit
from xilon.natural import resolve_command,resolve_steps

class PortfolioDiagnosticsTests(unittest.TestCase):
    @patch("xilon.portfolio_diagnostics.github_failed_jobs",return_value={})
    @patch("xilon.portfolio_diagnostics.github_status",side_effect=RuntimeError)
    @patch("xilon.portfolio_diagnostics.projects",return_value=["owner/repo"])
    def test_partial(self,projects,status,failures):
        result=audit()
        self.assertTrue(result["partial"])
        self.assertFalse(result["writes_performed"])
    @patch("xilon.context.projects",return_value=["Owner/Repo"])
    def test_project_resolution(self,projects):
        self.assertEqual(resolve_command("Verifică proiectul Repo"),"/github Owner/Repo")
        self.assertIsNone(resolve_command("Verifică proiectul Unknown"))
    def test_conversation_fallback(self):
        self.assertIsNone(resolve_steps("salut si buna ziua"))
