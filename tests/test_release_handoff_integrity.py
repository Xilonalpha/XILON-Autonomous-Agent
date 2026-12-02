import unittest
from unittest.mock import patch
from xilon.release_handoff import verify_link

class HandoffIntegrityTests(unittest.TestCase):
    @patch("xilon.remediation_flow.status",return_value={"state":"validated","package":"example.app","artifact":{"sha256":"original"}})
    @patch("xilon.release_gate.check")
    def test_changed_hash(self,check,status):
        with self.assertRaises(ValueError):
            verify_link(None,"id",{"sha256":"different"},"internal")
        check.assert_not_called()
