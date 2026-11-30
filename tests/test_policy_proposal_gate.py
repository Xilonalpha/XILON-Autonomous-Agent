import unittest
from unittest.mock import patch
from xilon.policy_proposal_gate import validate

class ProposalGateTests(unittest.TestCase):
    def check(self,before,after,categories):
        with patch("xilon.policy_proposal_gate.Developer") as dev:
            dev.return_value.read.return_value={"content":before}
            return validate({"repository":"a/b","head":"abc","changes":[{"path":"app/src/main/Billing.kt","content":after}]},categories)
    def test_new_price(self):
        self.assertEqual(self.check('val p = phase.formattedPrice','val p = "€9.99"',{"subscription_currency"})["state"],"manual_review_required")
    def test_new_cleartext(self):
        self.assertEqual(self.check('val x = 1','val url = "http://example.org"',{"privacy"})["state"],"manual_review_required")
    def test_not_policy_certification(self):
        r=self.check("val x = 1","val x = 2",{"privacy"})
        self.assertEqual(r["state"],"static_checks_passed")
        self.assertFalse(r["policy_verified"])
