import base64
import unittest
from xilon.mail_evidence import extract
from xilon.compliance import classify_notice
from xilon.account_guard import account_report, remediation_plan
from xilon.core import Store
import json
from datetime import date

class PlayEvidenceTests(unittest.TestCase):
    def test_multipart(self):
        data = base64.urlsafe_b64encode(b"Currency differences").decode()
        result = extract({"parts":[{"mimeType":"text/plain","body":{"data":data}},
            {"mimeType":"image/png","filename":"evidence.png","body":{"attachmentId":"abc","size":12}}]})
        self.assertEqual(result["body"],"Currency differences")
        self.assertEqual(len(result["attachments"]),1)
    def test_html(self):
        data = base64.urlsafe_b64encode(b"<p>Policy</p><script>hidden</script>").decode()
        self.assertNotIn("hidden",extract({"mimeType":"text/html","body":{"data":data}})["body"])
    def test_account(self):
        result = classify_notice("Dichiara il tuo stato di commerciante","entro il 1 febbraio 2027")
        self.assertEqual(result["scope"],"account")
        self.assertEqual(result["deadline_candidates"],["2027-02-01"])
        self.assertFalse(result["release_authorized"])
    def test_currency(self):
        result = classify_notice("Policy","Violation of Subscriptions policy. Currency differences. Version code 9")
        self.assertEqual(result["version_codes"],[9])
        self.assertEqual(len(result["matches"]),1)
