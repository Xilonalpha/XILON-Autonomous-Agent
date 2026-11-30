import unittest
from xilon.sdk_audit import inspect_text

class SdkAuditTests(unittest.TestCase):
    def test_literal_declarations(self):
        r=inspect_text("app/build.gradle.kts",'compileSdk = 36\n targetSdk(35)\n minSdkVersion 23\n implementation("com.android.billingclient:billing-ktx:8.0.0")')
        self.assertEqual([x["value"] for x in r["findings"]],[36,35,23,"8.0.0"])
    def test_no_inferred_versions(self):
        self.assertEqual(inspect_text("build.gradle.kts","// targetSdk = 35\n targetSdk = libs.versions.target.get()")["findings"],[])
