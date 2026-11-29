import unittest
from unittest.mock import patch
from xilon.core import Store
from xilon.evidence_links import save,correlate

class EvidenceTests(unittest.TestCase):
    @patch("xilon.evidence_links.Developer")
    def test_literal_match(self,dev):
        s=Store(":memory:")
        save(s,{"incident":"i","sha256":"hash","observations_unverified":{"visible_text":["Premium plan"]}})
        dev.return_value.read.return_value={"path":"app/src/Billing.kt","sha":"blob","content":"val title = \"Premium plan\""}
        source={"repository":"owner/repo","head":"head","partial":False,"candidates":[{"path":"app/src/Billing.kt","blob_sha":"blob"}]}
        result=correlate(s,"i","pkg",lambda *_:source)
        self.assertEqual(result["matches"][0]["line"],1)
        self.assertFalse(result["policy_verified"])
