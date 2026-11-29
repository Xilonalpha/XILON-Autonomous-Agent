import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.release_handoff import validate_draft

class HandoffTests(unittest.TestCase):
    @patch("xilon.release_handoff.inspect",return_value={"state":"validated"})
    @patch("xilon.release_handoff.execute",return_value={"state":"validated"})
    @patch("xilon.release_handoff.prepare_release",return_value={"publication_plan":{"id":"plan"}})
    def test_no_submission(self,prepare,execute,inspect):
        store=Store(":memory:")
        validate_draft(store,"flow","internal")
        execute.assert_called_once_with(store,"plan",submit=False)
        with self.assertRaises(ValueError):
            validate_draft(store,"flow","internal")
        self.assertEqual(prepare.call_count,1)
