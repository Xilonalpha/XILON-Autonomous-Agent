import unittest
from xilon.billing_source_audit import inspect_text

class BillingSourceTests(unittest.TestCase):
    def test_price_and_offer(self):
        r=inspect_text("Billing.kt",'val price = phase.formattedPrice\nval currency = phase.priceCurrencyCode\nbuilder.setOfferToken(token)\nval fallback = "€9.99"')
        self.assertEqual([x["signal"] for x in r["findings"]],["localized_price","currency_code","offer_token","literal_price"])
        self.assertEqual(r["findings"][-1]["line"],4)
    def test_no_invented_evidence(self):
        self.assertEqual(inspect_text("Other.kt","val x = 1")["findings"],[])
