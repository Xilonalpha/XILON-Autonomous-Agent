import unittest
from xilon.policy_evidence_rank import rank

class PolicyRankTests(unittest.TestCase):
    def test_rank_and_ignore_unverified(self):
        a="app/src/main/Billing.kt"
        b="app/src/main/Other.kt"
        report={"audits":{"billing":{"state":"collected","evidence":{"billing_findings":[{"path":a,"blob_sha":"a","findings":[{"signal":"literal_price"}]},{"path":"app/src/main/Fake.kt","findings":[{"signal":"literal_price"}]}]}},"privacy":{"state":"snapshot_changed"}},"source_candidates":[{"path":b,"blob_sha":"b"}]}
        paths,details=rank(report)
        self.assertEqual(paths,[a,b])
        self.assertEqual(details[0]["signals"],["billing:literal_price"])
    def test_no_unverified_fallback(self):
        self.assertEqual(rank({"audits":{},"source_candidates":[{"path":"app/src/main/A.kt"}]}),([],[]))
