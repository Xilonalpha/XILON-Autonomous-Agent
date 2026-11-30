import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.worker import route
from xilon.natural import resolve_diagnostic

class NaturalDiagnosticTests(unittest.TestCase):
    def test_exact_user_request_dispatches_real_diagnostic(self):
        with patch.dict("os.environ", {"XILON_REPOSITORIES":"Xilonalpha/Xilonalpha-XILON-JARVIS"}):
            with patch("xilon.worker.diagnostic_repair", return_value={"state":"batch_draft_unverified"}) as repair:
                result=route("Analizează erorile proiectului JARVIS, identifică fișierele responsabile și propune corecțiile necesare fără să modifici încă repository-ul.",Store(":memory:"))
                self.assertEqual(result["state"],"batch_draft_unverified")
                repair.assert_called_once_with("Xilonalpha/Xilonalpha-XILON-JARVIS")

    def test_unknown_project(self):
        with patch.dict("os.environ", {"XILON_REPOSITORIES":"owner/allowed"}):
            self.assertEqual(resolve_diagnostic("Analizează erorile proiectului unknown"),"")

    def test_negation_and_write_not_matched(self):
        self.assertIsNone(resolve_diagnostic("Nu analiza erorile proiectului JARVIS"))
        self.assertIsNone(resolve_diagnostic("Analizează erorile proiectului JARVIS și publică"))
