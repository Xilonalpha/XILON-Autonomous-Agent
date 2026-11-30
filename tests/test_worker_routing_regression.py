import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.worker import route

class WorkerRoutingRegression(unittest.TestCase):
    def test_natural_conversation_reaches_ai(self):
        store = Store(":memory:")
        with patch("xilon.ai.generate", return_value={"action":"conversation","message":"Salut!"}) as generate:
            self.assertEqual(route("Salut! Explică-mi ce poți face.", store), {"message":"Salut!"})
            generate.assert_called_once()

    def test_pipeline_inspection_uses_correct_module(self):
        store = Store(":memory:")
        with patch("xilon.worker.inspect", return_value={"state":"waiting_ci"}) as inspect:
            self.assertEqual(route("/pipeline-status example", store), {"state":"waiting_ci"})
            inspect.assert_called_once_with(store, "example")
